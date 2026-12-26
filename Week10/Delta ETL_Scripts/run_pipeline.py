import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STAGES = [
    "bronze.py",
    "silver.py",
    "gold_customer_orders.py",
    "gold_product_sales.py",
]


def run_stage(script):
    print(f"\n=== Running {script} ===", flush=True)
    start = time.time()
    result = subprocess.run([sys.executable, str(ROOT / script)], cwd=ROOT)
    elapsed = time.time() - start

    if result.returncode != 0:
        print(f"FAILED: {script} (exit code {result.returncode})", flush=True)
        sys.exit(result.returncode)

    print(f"OK: {script} finished in {elapsed:.1f}s", flush=True)


def main():
    total_start = time.time()
    for script in STAGES:
        run_stage(script)
    print(f"\nPipeline complete in {time.time() - total_start:.1f}s")


if __name__ == "__main__":
    main()