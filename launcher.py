from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from local_host import AppServer


ROOT = Path(__file__).resolve().parent


def main():
    page = ROOT / "WatermarkTool.html"
    window_host = ROOT / "WindowHost.exe"
    if not page.is_file() or not window_host.is_file():
        raise FileNotFoundError("缺少水印助手运行文件。请完整解压 ZIP 后再运行。")
    if sys.argv[1:] == ["--verify"]:
        return subprocess.run([str(window_host), "--verify"]).returncode

    with TemporaryDirectory(prefix="WatermarkAssistant-", ignore_cleanup_errors=True) as profile:
        with AppServer(ROOT) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                result = subprocess.run([str(window_host), server.url, profile], cwd=ROOT)
                if result.returncode:
                    detail = Path(profile) / "startup-error.txt"
                    raise OSError(detail.read_text(encoding="utf-8") if detail.is_file()
                                  else f"窗口初始化失败，退出代码：{result.returncode}")
                return 0
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
