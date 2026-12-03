"""Compatibility entrypoint; canonical helper also ships in standalone skills."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "skills/android-master/assets/evals/check_receipt.py"), run_name="__main__")
