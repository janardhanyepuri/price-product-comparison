"""Download the Kaggle P&L marketplace price file (public dataset)."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from price_comparison.engine import KAGGLE_DATASET_REF, KAGGLE_FILENAME

DATA_DIR = Path(os.environ.get("KAGGLE_DATA_DIR", Path(__file__).parent / "data" / "kaggle"))

def main():
    if not shutil.which("kaggle"):
        sys.exit("Kaggle CLI not found. Install with `pip install -r requirements.txt`.")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    expected = DATA_DIR / KAGGLE_FILENAME
    if expected.exists():
        print(f"Already downloaded: {expected}")
        return
    subprocess.run(["kaggle", "datasets", "download", "-d", KAGGLE_DATASET_REF, "-f", KAGGLE_FILENAME, "-p", str(DATA_DIR), "--unzip"], check=True)
    # Kaggle CLI URL-encodes spaces for this filename on some versions.
    encoded = DATA_DIR / "P%20%20L%20March%202021.csv"
    if encoded.exists():
        encoded.rename(expected)
    if not expected.exists():
        matches = list(DATA_DIR.glob("*March*2021*.csv"))
        if matches:
            matches[0].rename(expected)
    if not expected.exists():
        sys.exit(f"Download completed but expected CSV not found in {DATA_DIR}")
    print(f"Ready: {expected}")

if __name__ == "__main__":
    main()
