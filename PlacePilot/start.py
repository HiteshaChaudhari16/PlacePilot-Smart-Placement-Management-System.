"""Windows launcher. Run py start.py with optional --demo and/or --desktop."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import threading
import webbrowser
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parent


def browser(app):
    from waitress import create_server

    try:
        server = create_server(app, host="127.0.0.1", port=5000, threads=5)
    except OSError:
        server = create_server(app, host="127.0.0.1", port=0, threads=5)
    url = f"http://127.0.0.1:{server.effective_port}/"

    def ready():
        try:
            with build_opener(ProxyHandler({})).open(url, timeout=10) as r:
                if r.status == 200:
                    print("Open", url, "and keep this window open.", flush=True)
                    webbrowser.open(url)
        except Exception:
            print("Open the address manually in your browser:", url)

    threading.Thread(target=ready, daemon=True).start()
    try:
        server.run()
    finally:
        server.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--desktop", action="store_true")
    options = parser.parse_args()
    os.chdir(ROOT)
    env = ROOT / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if Path(sys.prefix).resolve() != env.resolve():
        if not python.is_file():
            print("Preparing Python environment...", flush=True)
            subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
        stamp = env / "installed.txt"
        requirements = (ROOT / "requirements.txt").read_bytes()
        if not stamp.exists() or stamp.read_bytes() != requirements:
            subprocess.run(
                [str(python), "-m", "pip", "install", "-r", "requirements.txt"], check=True
            )
            stamp.write_bytes(requirements)
        return subprocess.call([str(python), str(ROOT / "start.py"), *sys.argv[1:]])
    os.environ["PLACEPILOT_DEMO"] = "1" if options.demo else "0"
    if options.demo:
        # Never seed a remote or user-specified production deployment.
        os.environ["PLACEPILOT_MONGO_URI"] = "mongodb://127.0.0.1:27017"
    import database

    database.setup()
    if options.demo:
        from demo import PASSWORD

        print("Demo usernames: admin / student / company   Password:", PASSWORD, flush=True)
    if options.desktop:
        from main import PlacePilot

        PlacePilot().mainloop()
    else:
        from web import app

        browser(app)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as problem:
        print("Startup failed.", problem)
        sys.exit(1)
