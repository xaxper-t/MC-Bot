
import os
import sys
import time
import socket
import subprocess
import importlib.util
import threading

# Automatically install dependencies
DEPENDENCIES = {
    "dotenv": "python-dotenv",
    "mcstatus": "mcstatus"
}

for module, package in DEPENDENCIES.items():
    if importlib.util.find_spec(module) is None:
        print(f"[SETUP] Installing {package}...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", package
        ])

from dotenv import load_dotenv
from mcstatus import JavaServer

load_dotenv()

HOST = os.getenv("SERVER_HOST", "localhost")
PORT = int(os.getenv("SERVER_PORT", "25565"))
PREFIX = os.getenv("BOT_PREFIX", "StressTest")
BOT_COUNT = int(os.getenv("BOT_COUNT", "2"))
JOIN_DELAY = float(os.getenv("JOIN_DELAY", "5"))
DURATION = int(os.getenv("TEST_DURATION", "120"))

running = True
stats = {
    "checks": 0,
    "online": 0,
    "offline": 0,
    "errors": 0
}

def log(message):
    print(
        time.strftime("[%H:%M:%S]"),
        message,
        flush=True
    )

def check_server():
    global running

    while running:
        try:
            server = JavaServer(HOST, PORT)
            status = server.status()

            stats["checks"] += 1
            stats["online"] += 1

            log(
                f"[ONLINE] {HOST}:{PORT} | "
                f"Latency: {status.latency:.2f} ms | "
                f"Players: {status.players.online}/"
                f"{status.players.max}"
            )

        except Exception as error:
            stats["errors"] += 1
            stats["offline"] += 1
            log(f"[ERROR] Server unavailable: {error}")

        time.sleep(JOIN_DELAY)

def main():
    global running

    log("=" * 45)
    log("GLARECLOUD MINECRAFT STRESS TESTER")
    log("=" * 45)

    log(f"Server: {HOST}:{PORT}")
    log(f"Bot naming preview: {PREFIX}1 - {PREFIX}{BOT_COUNT}")
    log(f"Monitoring interval: {JOIN_DELAY}s")
    log(f"Test duration: {DURATION}s")

    log("Starting controlled server monitoring...")

    worker = threading.Thread(
        target=check_server,
        daemon=True
    )
    worker.start()

    try:
        time.sleep(DURATION)

    except KeyboardInterrupt:
        log("Test stopped by user.")

    finally:
        running = False
        worker.join(timeout=2)

        log("=" * 45)
        log("TEST RESULTS")
        log("=" * 45)
        log(f"Successful checks: {stats['online']}")
        log(f"Failed checks: {stats['offline']}")
        log(f"Total errors: {stats['errors']}")
        log("Test completed.")

if __name__ == "__main__":
    main()
