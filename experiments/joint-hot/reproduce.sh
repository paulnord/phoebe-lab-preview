#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
native_python="${PHOEBE_NATIVE_PYTHON:-/home/pnord/scratch/sz-her-native-pQYptUBk/.venv/bin/python}"
browser_python="${PHOEBE_BROWSER_PYTHON:-/home/pnord/scratch/phoebe-surrogate-results-20261118/browser-env/bin/python}"
export PHOEBE_CHROMIUM="${PHOEBE_CHROMIUM:-/home/pnord/phoebe-ordinary-training/runs/browser/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell}"
export JOINT_RESULTS="${JOINT_RESULTS:-$PWD/.qa/joint-hot-final}"
scripts=experiments/joint-hot
"$native_python" -B "$scripts/blind.py" seal
if [[ ! -f "$JOINT_RESULTS/fit-lock.json" ]]; then
    "$native_python" -Bu "$scripts/fit_joint.py"
fi
"$native_python" -B "$scripts/freeze_runtime.py"
"$native_python" -Bu "$scripts/blind.py" native --workers "${HOT_WORKERS:-20}"
"$native_python" -B "$scripts/evaluate.py" replay
"$native_python" -B "$scripts/evaluate.py" blind
node tests/hot_wide_preview.mjs
node tests/joint_hot_preview.mjs
"$native_python" -B "$scripts/check_parity.py"
"$browser_python" -B "$scripts/browser_replay.py" panels
"$browser_python" -B "$scripts/browser_replay.py" sliders
"$browser_python" -B tests/grouped_examples_browser.py
"$native_python" -B "$scripts/report.py"
"$native_python" -B "$scripts/package_results.py"
