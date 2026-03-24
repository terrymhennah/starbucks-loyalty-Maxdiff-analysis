#!/usr/bin/env python3
# =============================================================================
# run_all.py
# Loyalty MaxDiff Survey — Run Full Python Pipeline
# Inviqa UK (Havas Group) | Author: Terry Hennah
# =============================================================================
# Runs all 4 scripts in sequence, mirrors the R pipeline.
# Usage:  python scripts/run_all.py
# =============================================================================

import subprocess
import sys
import time
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SCRIPTS = [
    "01_data_prep.py",
    "02_maxdiff_scoring.py",
    "03_segmentation.py",
    "04_visualisations.py",
]

print("=" * 70)
print("  MaxDiff Loyalty Programme Analysis — Python Pipeline")
print("  Inviqa UK (Havas Group)  |  Author: Terry Hennah")
print("=" * 70)
print()

total_start = time.time()

for script in SCRIPTS:
    path = SCRIPTS_DIR / script
    print(f"{'─'*70}")
    print(f"  Running: {script}")
    print(f"{'─'*70}")
    t0 = time.time()
    result = subprocess.run([sys.executable, str(path)], capture_output=False)
    elapsed = time.time() - t0
    if result.returncode != 0:
        print(f"\n✗ {script} FAILED (exit code {result.returncode})")
        sys.exit(result.returncode)
    print(f"\n  ✓ {script} completed in {elapsed:.1f}s\n")

total_elapsed = time.time() - total_start
print("=" * 70)
print(f"  ✓ Full pipeline complete in {total_elapsed:.1f}s")
print(f"  Output tables  → outputs/tables/")
print(f"  Output figures → outputs/figures/")
print("=" * 70)
