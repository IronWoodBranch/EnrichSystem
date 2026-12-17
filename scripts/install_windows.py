"""Prepare Windows services without changing machine-wide security settings."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "feature/lifeagent-reading-list"
REMOTE = "https://github.com/IronWoodBranch/EnrichSystem.git"


def attach_git():
    """Attach metadata to an unmodified source ZIP without overwriting files."""
    if (ROOT / ".git").exists():
        return
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        subprocess.run(
            ["git", "clone", "--no-checkout", "--single-branch", "-b", BRANCH, REMOTE, tmp],
            env=dict(os.environ, GIT_TERMINAL_PROMPT="0"),
            check=True, timeout=120,
        )
        subprocess.run(["git", "read-tree", "HEAD"], cwd=tmp, check=True)
        # Compare the fetched tree to the extracted directory before attaching.
        subprocess.run(
            ["git", "--git-dir", str(Path(tmp) / ".git"), "--work-tree", str(ROOT),
             "diff", "--quiet", "HEAD", "--"], cwd=ROOT, check=True,
        )
        (Path(tmp) / ".git").rename(ROOT / ".git")


def wait_for_docker():
    def ready():
        result = subprocess.run(
            ["docker", "--context", "default", "info", "--format", "{{.OSType}}"],
            capture_output=True, timeout=10,
        )
        return result.stdout.strip() == b"linux"

    if ready():
        return
    candidates = [
        Path(os.environ["ProgramFiles"]) / "Docker/Docker/Docker Desktop.exe",
        Path(os.environ["LOCALAPPDATA"]) / "Programs/DockerDesktop/Docker Desktop.exe",
    ]
    for exe in candidates:
        if exe.is_file():
            os.startfile(str(exe))
            break
    print("等待 Docker Desktop 启动。请在桌面完成首次设置并使用 Linux 容器。", flush=True)
    for _ in range(60):
        time.sleep(3)
        if ready():
            return
    sys.exit("Docker 未就绪。请查看 Docker Desktop 的 WSL 或重启提示，完成后重新运行。")


def check_ollama():
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def models():
        try:
            with client.open("http://127.0.0.1:11434/api/tags", timeout=3) as response:
                return json.load(response)["models"]
        except OSError:
            return None

    installed = models()
    if installed is None:
        subprocess.Popen(["ollama.exe", "serve"], creationflags=subprocess.CREATE_NEW_CONSOLE)
        for _ in range(15):
            time.sleep(1)
            installed = models()
            if installed is not None:
                break
    if installed is None:
        print("本机 Ollama 未响应，仍可手动记录。")
    elif not installed:
        if input("没有模型，是否下载 qwen3:4b（数 GB）？[y/N] ").strip().lower() == "y":
            subprocess.run(["ollama.exe", "pull", "qwen3:4b"], check=True)
    elif not any(m["name"] == "qwen3:4b" for m in installed):
        print("如使用其他本地模型，请在生成的 .env 修改 LIFEAGENT_OLLAMA_MODEL 并重启。")
        subprocess.run(["ollama.exe", "list"])


def main():
    os.chdir(ROOT)
    for exe in ("git", "node", "uv", "docker", "ollama"):
        subprocess.run([exe + ".exe", "--version"], check=True)
    subprocess.run(["docker", "compose", "version"], check=True)
    try:
        attach_git()
    except (OSError, subprocess.SubprocessError):
        print("无法匹配远程版本，保留现有文件并继续运行。")
    wait_for_docker()
    check_ollama()


if __name__ == "__main__":
    if os.name != "nt":
        sys.exit("Run Install.cmd on Windows 11.")
    try:
        main()
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"安装未完成，请检查上面的提示并重试。{exc}")
