import json
import os
import time
import requests
import logging
from enum import Enum
from pathlib import Path
from mcp_server import get_system_status, trigger_failover_payment

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("cspr-sentinel")

OLLAMA_URL   = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "phi3"
DISK_THRESHOLD   = 90.0
POLL_INTERVAL    = 10
MOCK_DISK_PERCENT = 93.0

FORCE_CRISIS_FILE = Path(__file__).parent / ".force_crisis"
SIGNAL_FILE       = Path(__file__).parent / ".trigger_signal"
TEXTFILE_DIR      = Path(__file__).parent / "textfile_collector"
MOCK_METRICS_FILE = TEXTFILE_DIR / "cspr_sentinel.prom"

SYSTEM_PROMPT = (
    "You are a strict JSON-only decision engine for an infrastructure monitoring system. "
    "You MUST respond with ONLY a valid JSON object — no explanation, no markdown, no extra text. "
    'When disk usage is critically high (above 90%), output exactly: '
    '{"action": "TRIGGER_FAILOVER", "reason": "Disk space is critically full"} '
    'Otherwise output exactly: {"action": "NO_ACTION", "reason": "System is healthy"}'
)


class FailoverState(Enum):
    IDLE     = "IDLE"      # Normal monitoring, Ollama eligible
    PENDING  = "PENDING"   # Failover triggered, waiting for gateway to complete
    MIGRATED = "MIGRATED"  # node-b is live; crisis resolved


def _crisis_mode_active() -> bool:
    if os.environ.get("MOCK_CRISIS", "").lower() == "true":
        return True
    return FORCE_CRISIS_FILE.exists()


def _write_textfile_metrics(disk_percent: float, state: FailoverState) -> None:
    """Push sentinel metrics into node-exporter textfile collector directory.

    node-exporter reads *.prom files here and exposes them as real metrics,
    so Grafana visualises the simulated crisis without touching the actual disk.
    """
    TEXTFILE_DIR.mkdir(exist_ok=True)
    state_int   = {"IDLE": 0, "PENDING": 1, "MIGRATED": 2}[state.value]
    crisis_flag = 1 if _crisis_mode_active() else 0
    MOCK_METRICS_FILE.write_text(
        f"# HELP cspr_sentinel_disk_usage_percent "
        f"Effective disk % monitored by CSPR-Sentinel (real or mock)\n"
        f"# TYPE cspr_sentinel_disk_usage_percent gauge\n"
        f'cspr_sentinel_disk_usage_percent{{node="cspr-node-a"}} {disk_percent:.1f}\n'
        f"# HELP cspr_sentinel_mock_crisis_active 1 when a simulated disk crisis is injected\n"
        f"# TYPE cspr_sentinel_mock_crisis_active gauge\n"
        f'cspr_sentinel_mock_crisis_active{{node="cspr-node-a"}} {crisis_flag}\n'
        f"# HELP cspr_sentinel_failover_state 0=IDLE 1=PENDING 2=MIGRATED\n"
        f"# TYPE cspr_sentinel_failover_state gauge\n"
        f'cspr_sentinel_failover_state{{node="cspr-node-a"}} {state_int}\n'
    )


def ask_ollama(disk_percent: float) -> dict | None:
    payload = {
        "model":  OLLAMA_MODEL,
        "prompt": (
            f"Current disk usage is {disk_percent:.1f}%. "
            "Decide whether to trigger a failover. Respond with JSON only."
        ),
        "system": SYSTEM_PROMPT,
        "stream": False,
        "format": "json",
    }
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=30)
        resp.raise_for_status()
        raw = resp.json().get("response", "").strip()
        log.info("[ollama] raw response: %s", raw)
        return json.loads(raw)
    except requests.exceptions.ConnectionError:
        log.warning("[ollama] Ollama not reachable — skipping AI decision")
        return None
    except (json.JSONDecodeError, KeyError) as exc:
        log.warning("[ollama] Failed to parse response: %s", exc)
        return None


def run() -> None:
    state = FailoverState.IDLE
    log.info(
        "CSPR-Sentinel daemon started  threshold=%.0f%%  interval=%ds  state=%s",
        DISK_THRESHOLD, POLL_INTERVAL, state.value,
    )

    while True:
        status = get_system_status()
        disk   = status["disk_usage_percent"]

        # --- Mock crisis override ---
        if _crisis_mode_active():
            disk = MOCK_DISK_PERCENT
            log.warning(
                "[MOCK CRISIS] real=%.1f%% → mocked=%.1f%%  state=%s",
                status["disk_usage_percent"], disk, state.value,
            )
        else:
            log.info(
                "disk=%.1f%%  sync_lag=%s  used=%.2fGB/%.2fGB  state=%s",
                disk, status["sync_lag"],
                status["disk_used_gb"], status["disk_total_gb"],
                state.value,
            )

        # Push to Grafana via textfile collector
        _write_textfile_metrics(disk, state)

        # --- State machine ---
        if state is FailoverState.IDLE:
            if disk > DISK_THRESHOLD:
                log.warning(
                    "[sentinel] Disk %.1f%% exceeds threshold — consulting Phi-3", disk
                )
                decision = ask_ollama(disk)
                if decision and decision.get("action") == "TRIGGER_FAILOVER":
                    log.warning(
                        "[sentinel] Phi-3 → TRIGGER_FAILOVER (%s)", decision.get("reason")
                    )
                    trigger_failover_payment()
                    state = FailoverState.PENDING
                    log.info("[sentinel] State → PENDING  (gateway will provision node-b)")
                elif decision:
                    log.info("[sentinel] Phi-3 → %s", decision.get("action"))
                else:
                    log.info("[sentinel] No valid Ollama response — will retry next cycle")
            else:
                log.info("[sentinel] System healthy — no action")

        elif state is FailoverState.PENDING:
            if not SIGNAL_FILE.exists():
                # Gateway consumed the signal → provisioning complete
                state = FailoverState.MIGRATED
                log.info("[sentinel] State → MIGRATED  (casper-node-b is live)")
                # Self-clean the force_crisis file so the mock cycle ends cleanly
                if FORCE_CRISIS_FILE.exists():
                    FORCE_CRISIS_FILE.unlink()
                    log.info("[sentinel] .force_crisis removed — mock crisis cleared")
                _write_textfile_metrics(disk, state)
            else:
                log.info(
                    "[sentinel] PENDING — waiting for gateway to finish provisioning node-b..."
                )

        elif state is FailoverState.MIGRATED:
            log.info(
                "[sentinel] MIGRATED — casper-node-b serving traffic. System stable. "
                "Restart daemon to reset."
            )

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run()
