"""Install the locked model-free Earshot wheels inside this checkout only."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from earshot_bridge import RUNTIME, command


def main():
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12):
        raise SystemExit("Use CPython 3.12 for this lockfile.")
    if not RUNTIME.exists():
        RUNTIME.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUNTIME.parent) as stage:
            wheels = Path(stage)/"wheels"
            subprocess.run([sys.executable, "-m", "pip", "install", "--target", str(wheels),
                            "--only-binary=:all:", "--no-compile", "--no-cache-dir",
                            "--disable-pip-version-check", "-r", str(ROOT/"tools/earshot-requirements.txt")],
                           check=True)
            if RUNTIME.exists():
                raise SystemExit("A runtime appeared during installation. Preserved it.")
            os.rename(wheels, RUNTIME)
    subprocess.run(command("status"), check=True)


if __name__ == "__main__":
    main()
