import os
import random
import time
import psutil
from pathlib import Path

SIGNAL_FILE = Path(__file__).parent / ".trigger_signal"

def get_system_status() -> dict:
    disk = psutil.disk_usage("/")
    sync_lag = random.choice([True, False])
    return {
        "disk_usage_percent": disk.percent,
        "disk_used_gb": round(disk.used / (1024 ** 3), 2),
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "sync_lag": sync_lag,
        "timestamp": time.time(),
    }

def trigger_failover_payment() -> dict:
    fake_deploy_hash = "0x" + os.urandom(32).hex()
    print("[x402] On-chain payment process started for new node provisioning...")
    print(f"[x402] Casper deploy hash: {fake_deploy_hash}")

    SIGNAL_FILE.write_text(
        f"FAILOVER_TRIGGERED\ndeploy_hash={fake_deploy_hash}\ntimestamp={time.time()}\n"
    )
    print(f"[sentinel] Trigger signal written to {SIGNAL_FILE}")

    return {"status": "triggered", "deploy_hash": fake_deploy_hash}
