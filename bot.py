
import os
import sys
import time
import shutil
import subprocess
import tempfile
from pathlib import Path

# ==========================================
# GLARECLOUD MINECRAFT STRESS TESTER
# Python + Mineflayer
# ==========================================

def load_env():
    env = Path(".env")
    if not env.exists():
        raise FileNotFoundError(".env file not found!")

    for line in env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

HOST = os.getenv("SERVER_HOST", "127.0.0.1")
PORT = int(os.getenv("SERVER_PORT", "25565"))
VERSION = os.getenv("MINECRAFT_VERSION", "1.21.4")
PREFIX = os.getenv("BOT_PREFIX", "StressTest")
COUNT = int(os.getenv("BOT_COUNT", "2"))
DELAY = max(5, float(os.getenv("JOIN_DELAY", "5")))
DURATION = int(os.getenv("TEST_DURATION", "120"))
RECONNECT = os.getenv("AUTO_RECONNECT", "false").lower() == "true"

# Conservative client limit
if COUNT < 1 or COUNT > 2:
    raise ValueError("This test version supports 1-2 clients only.")

if PORT < 1 or PORT > 65535:
    raise ValueError("Invalid server port.")

if DURATION < 1:
    raise ValueError("TEST_DURATION must be positive.")

if not shutil.which("node") or not shutil.which("npm"):
    print("Node.js and npm are required.")
    print("Ubuntu/Debian: sudo apt install nodejs npm")
    sys.exit(1)

WORKDIR = Path(tempfile.gettempdir()) / "minecraft-python-tester"
WORKDIR.mkdir(exist_ok=True)

JS_FILE = WORKDIR / "client.js"

JS_CODE = r"""
const mineflayer = require('mineflayer');

const host = process.env.SERVER_HOST;
const port = Number(process.env.SERVER_PORT);
const version = process.env.MINECRAFT_VERSION;
const prefix = process.env.BOT_PREFIX;
const count = Number(process.env.BOT_COUNT);
const delay = Number(process.env.JOIN_DELAY) * 1000;
const duration = Number(process.env.TEST_DURATION) * 1000;

let clients = [];
let stopping = false;

function log(name, message) {
    console.log(`[${new Date().toLocaleTimeString()}] [${name}] ${message}`);
}

function createBot(index) {
    if (stopping) return;

    const username = `${prefix}${index}`;

    const bot = mineflayer.createBot({
        host,
        port,
        username,
        version,
        auth: 'offline',
        hideErrors: false
    });

    clients.push(bot);

    bot.once('login', () => {
        log(username, 'Logged in successfully.');
    });

    bot.once('spawn', () => {
        log(username, 'Spawned in the Minecraft world.');
    });

    bot.on('kicked', (reason) => {
        log(username, `Kicked: ${JSON.stringify(reason)}`);
    });

    bot.on('error', (error) => {
        log(username, `Error: ${error.message}`);
    });

    bot.on('end', (reason) => {
        log(username, `Disconnected: ${reason || 'Connection ended'}`);
    });
}

async function main() {
    console.log('================================');
    console.log(' MINECRAFT PLAYER SESSION TEST ');
    console.log('================================');
    console.log(`Server: ${host}:${port}`);
    console.log(`Version: ${version}`);
    console.log(`Clients: ${count}`);
    console.log('================================');

    for (let i = 1; i <= count; i++) {
        if (stopping) break;

        createBot(i);

        if (i < count) {
            await new Promise(resolve => setTimeout(resolve, delay));
        }
    }

    setTimeout(() => {
        stopping = true;
        console.log('\nTest duration completed. Disconnecting clients...');

        for (const bot of clients) {
            try {
                bot.quit('Stress test completed');
            } catch (_) {}
        }

        setTimeout(() => process.exit(0), 2000);
    }, duration);
}

process.on('SIGINT', () => {
    stopping = true;

    for (const bot of clients) {
        try {
            bot.quit('Test stopped');
        } catch (_) {}
    }

    setTimeout(() => process.exit(0), 1000);
});

main().catch(error => {
    console.error(error);
    process.exit(1);
});
"""

def main():
    print("[SETUP] Preparing Mineflayer...")

    package_file = WORKDIR / "package.json"

    if not package_file.exists():
        subprocess.run(
            ["npm", "init", "-y"],
            cwd=WORKDIR,
            check=True
        )

    package_dir = WORKDIR / "node_modules" / "mineflayer"

    if not package_dir.exists():
        subprocess.run(
            ["npm", "install", "mineflayer"],
            cwd=WORKDIR,
            check=True
        )

    JS_FILE.write_text(JS_CODE)

    environment = os.environ.copy()

    environment.update({
        "SERVER_HOST": HOST,
        "SERVER_PORT": str(PORT),
        "MINECRAFT_VERSION": VERSION,
        "BOT_PREFIX": PREFIX,
        "BOT_COUNT": str(COUNT),
        "JOIN_DELAY": str(DELAY),
        "TEST_DURATION": str(DURATION),
        "AUTO_RECONNECT": str(RECONNECT).lower()
    })

    print("[START] Launching Minecraft clients...")

    process = subprocess.Popen(
        ["node", str(JS_FILE)],
        cwd=WORKDIR,
        env=environment
    )

    try:
        process.wait()
    except KeyboardInterrupt:
        process.terminate()
        process.wait()

    print("[STOP] Test finished.")


if __name__ == "__main__":
    main()
