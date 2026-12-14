"""Start the API (port 8000) and the Streamlit UI (port 8501) together. Stop with Ctrl+C."""
import subprocess
import sys
import time


def main() -> None:
    py = sys.executable
    api = subprocess.Popen([py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
    ui = subprocess.Popen([py, "-m", "streamlit", "run", "ui/streamlit_app.py", "--server.port", "8501"])
    procs = [api, ui]
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
