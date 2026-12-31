#!/usr/bin/env python3
"""Reproducible local benchmark comparing Blood 0.0.28 against Go, Node.js, and Python."""

import os
import statistics
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.environ.copy()
ENV["PATH"] = f"{os.path.expanduser('~/.blood/bin')}:{ENV.get('PATH', '')}"

TARGETS = [
    ("Blood 0.0.28 (blood check)", ["blood", "check"], ROOT),
    ("Blood 0.0.28 (blood lint)", ["blood", "lint"], ROOT),
    ("Blood 0.0.28 (blood test --engine vm)", ["blood", "test", "--engine", "vm"], ROOT),
    ("Go 1.23.2 (go test)", ["go", "test", "./calendar_bench_test.go"], os.path.join(ROOT, "bench")),
    ("Node.js v26.8.1 (node test)", ["node", "calendar_bench.mjs"], os.path.join(ROOT, "bench")),
    ("Python 3.14.4 (python3 test)", ["python3", "calendar_bench.py"], os.path.join(ROOT, "bench")),
]

RUNS = 5

def measure(cmd, cwd):
    # Warmup
    subprocess.run(cmd, cwd=cwd, env=ENV, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    samples_ms = []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        subprocess.run(cmd, cwd=cwd, env=ENV, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        samples_ms.append((time.perf_counter() - t0) * 1000.0)
    return {
        "median_ms": statistics.median(samples_ms),
        "min_ms": min(samples_ms),
        "max_ms": max(samples_ms),
    }

def main():
    print(f"{'Target':<40} {'Median (ms)':>12} {'Min (ms)':>10} {'Max (ms)':>10}")
    print("-" * 76)
    for label, cmd, cwd in TARGETS:
        res = measure(cmd, cwd)
        print(f"{label:<40} {res['median_ms']:>12.2f} {res['min_ms']:>10.2f} {res['max_ms']:>10.2f}")

if __name__ == "__main__":
    main()
