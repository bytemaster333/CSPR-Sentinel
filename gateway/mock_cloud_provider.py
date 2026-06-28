import os
import subprocess
import time
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("mock-cloud-gateway")

REPO_ROOT = Path(__file__).resolve().parent.parent
SIGNAL_FILE = REPO_ROOT / "daemon" / ".trigger_signal"
COMPOSE_FILE = REPO_ROOT / "docker-compose.yml"
POLL_INTERVAL = 3  # seconds between signal checks

def provision_failover_node() -> bool:
    log.info("[EVENT] x402 Payment Received on Casper Network! Processing provisioning...")

    log.info("[gateway] Simulating network confirmation — waiting 2s...")
    time.sleep(2)

    # casper-node-b uses the "failover" profile in docker-compose.yml
    cmd = [
        "docker", "compose",
        "-f", str(COMPOSE_FILE),
        "--profile", "failover",
        "up", "-d", "casper-node-b",
    ]
    log.info("[gateway] Running: %s", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        log.info("[gateway] docker compose stdout: %s", result.stdout.strip() or "(none)")
        return True
    else:
        log.error("[gateway] docker compose failed (exit %d): %s", result.returncode, result.stderr.strip())
        return False

def consume_signal():
    try:
        SIGNAL_FILE.unlink()
        log.info("[gateway] Trigger signal file removed.")
    except FileNotFoundError:
        pass

def run():
    log.info("Mock Cloud Gateway started — watching %s (poll every %ds)", SIGNAL_FILE, POLL_INTERVAL)
    while True:
        if SIGNAL_FILE.exists():
            log.info("[gateway] Signal file detected: %s", SIGNAL_FILE)
            try:
                content = SIGNAL_FILE.read_text().strip()
                log.info("[gateway] Signal contents:\n%s", content)
            except OSError:
                pass

            success = provision_failover_node()
            consume_signal()

            if success:
                log.info(
                    "[SUCCESS] Phi-3 Approved the Failover. "
                    "x402 Payment Verified. casper-node-b is now LIVE and serving traffic!"
                )
            else:
                log.error(
                    "[FAILURE] Provisioning command failed — "
                    "check Docker daemon and docker-compose.yml profile config."
                )
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    run()
