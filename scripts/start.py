"""Start the local app from a source checkout or an extracted GitHub ZIP."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, check=True)


def start(native_db):
    os.chdir(ROOT)
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        sys.exit("请先安装 Node.js LTS（推荐 24），重新打开终端再启动。")
    if not native_db and not shutil.which("docker"):
        sys.exit("请安装并启动 Docker Desktop，已有本机 PostgreSQL 可按 README 使用 --native-db。")

    run(sys.executable, "scripts/init_env.py")
    if not native_db:
        run("docker", "compose", "up", "-d", "--wait", "db")
    run("uv", "run", "--locked", "alembic", "upgrade", "head")
    if not Path("web/dist/index.html").is_file():
        run(npm, "--prefix", "web", "ci", "--no-audit", "--no-fund")
        run(npm, "--prefix", "web", "run", "build")

    if subprocess.call([sys.executable, "-m", "lifeagent.probe"]):
        print("模型验证失败。请检查 Ollama 和 .env，仍可手动记录。")
    address = "http://127.0.0.1:8008/"
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    server = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "lifeagent.main:app",
        "--host", "127.0.0.1", "--port", "8008", "--no-access-log",
    ])
    if os.name == "nt" and os.environ.get("LIFEAGENT_KEEP_AWAKE") == "1":
        import ctypes

        # Windows releases this thread's system-only request when the launcher exits.
        if not ctypes.windll.kernel32.SetThreadExecutionState(0x80000001):
            print("无法阻止自动睡眠，休眠时手机将无法访问。")
    try:
        for _ in range(60):
            if server.poll() is not None:
                sys.exit("启动失败，请检查端口 8008 或上方错误。")
            try:
                with client.open(address + "api/stats?day=2000-01-01", timeout=1):
                    pass
            except OSError:
                time.sleep(0.25)
                continue
            print("数据库与网站已就绪", address, flush=True)
            webbrowser.open(address)
            break
        else:
            sys.exit("未通过数据库读取检查，请检查迁移和连接。")
        sys.exit(server.wait())
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-db", action="store_true", help="Use existing PostgreSQL")
    try:
        start(parser.parse_args().native_db)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"{exc.cmd[0]} failed ({exc.returncode})")
    except KeyboardInterrupt:
        pass
