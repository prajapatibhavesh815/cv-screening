import os
import sys
import time
import subprocess
import signal
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PYTHON_EXE = sys.executable


def check_api_health(url="http://127.0.0.1:8002/health", timeout=1):
    try:
        r = requests.get(url, timeout=timeout)
        return r.status_code == 200
    except Exception:
        return False


def main():
    print("=" * 65)
    print("  AI-Based CV Screening & Email Automation System")
    print("=" * 65)

    # 1. Ensure sample data is generated
    sample_cvs = BASE_DIR / "data" / "sample_cvs"
    if not sample_cvs.exists() or len(list(sample_cvs.glob("*.*"))) == 0:
        print("[*] Generating sample CVs and Job Descriptions...")
        subprocess.run([PYTHON_EXE, "data/sample_generator.py"], cwd=BASE_DIR)

    # 2. Launch FastAPI Backend
    print("[*] Starting FastAPI Backend on http://127.0.0.1:8002...")
    backend_cmd = [
        PYTHON_EXE, "-m", "uvicorn",
        "app.main:app",
        "--host", "127.0.0.1",
        "--port", "8002",
    ]

    backend_proc = subprocess.Popen(
        backend_cmd,
        cwd=BASE_DIR,
    )

    # 3. Wait for backend to be healthy
    print("[*] Waiting for backend to become ready...")
    for _ in range(15):
        if check_api_health():
            print("[+] Backend API is online and healthy!")
            break
        time.sleep(1)
    else:
        print("[!] Backend took longer than expected to start, proceeding to frontend...")

    # 4. Launch Streamlit Frontend
    print("[*] Starting Streamlit Frontend on http://localhost:8501...")
    frontend_cmd = [
        PYTHON_EXE, "-m", "streamlit", "run",
        "frontend/app.py",
        "--server.port", "8501",
        "--server.headless", "false",
    ]

    frontend_proc = subprocess.Popen(
        frontend_cmd,
        cwd=BASE_DIR,
    )

    print("\n" + "=" * 65)
    print("  🚀 Application is running!")
    print("  - Streamlit UI: http://localhost:8501")
    print("  - FastAPI Docs: http://127.0.0.1:8002/docs")
    print("  Press Ctrl+C to terminate both servers.")
    print("=" * 65 + "\n")

    try:
        frontend_proc.wait()
    except KeyboardInterrupt:
        print("\n[*] Shutting down servers...")
    finally:
        try:
            frontend_proc.terminate()
        except Exception:
            pass
        try:
            backend_proc.terminate()
        except Exception:
            pass
        print("[+] Servers stopped gracefully.")


if __name__ == "__main__":
    main()
