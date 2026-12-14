"""Smoke test (gate 12, kit v3.1): avvia l'app con uvicorn, chiama /health, exit 0 solo con HTTP 200.
Usa le variabili d'ambiente gia' presenti (DATABASE_URL ecc.). Non modifica l'applicazione."""
import os, subprocess, sys, time, urllib.request

port = os.environ.get("SMOKE_PORT", "8765")
proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", port],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
try:
    deadline = time.time() + 40
    while time.time() < deadline:
        if proc.poll() is not None:
            print(proc.stdout.read().decode("utf-8", "replace")[-2000:])
            sys.exit("l'app si e' fermata prima di rispondere")
        try:
            with urllib.request.urlopen("http://127.0.0.1:%s/health" % port, timeout=2) as r:
                print("GET /health ->", r.status, r.read()[:200])
                sys.exit(0 if r.status == 200 else 1)
        except OSError:
            time.sleep(1)
    sys.exit("timeout: /health non ha risposto in 40 secondi")
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
