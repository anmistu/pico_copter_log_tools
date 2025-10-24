#!/usr/bin/env python3
import argparse
import os
from typing import List, Tuple
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def find_time_column(df: pd.DataFrame) -> str | None:
    exact = ["time", "t", "sec", "seconds", "timestamp"]
    partial = ["time", "sec", "stamp"]
    for c in df.columns:
        low = c.lower()
        if any(low == e for e in (x.lower() for x in exact)):
            return c
    for c in df.columns:
        low = c.lower()
        if any(p in low for p in (x.lower() for x in partial)):
            return c
    return None

def find_duty_columns(df: pd.DataFrame, max_cols: int = 4) -> List[str]:
    cols = list(df.columns)
    low = {c: c.lower() for c in cols}
    selected: List[str] = []

    def append_if_exists(name_low: str):
        for orig in cols:
            if low[orig] == name_low and orig not in selected:
                selected.append(orig); return True
        return False

    patterns = [
        ["m1","m2","m3","m4"],
        ["motor1","motor2","motor3","motor4"],
        ["m1_out","m2_out","m3_out","m4_out"],
        ["duty1","duty2","duty3","duty4"],
        ["pwm1","pwm2","pwm3","pwm4"],
        ["d1","d2","d3","d4"],
    ]
    for names in patterns:
        for n in names:
            append_if_exists(n)
        if len(selected) >= max_cols:
            return selected[:max_cols]

    tokens = ["duty", "pwm", "thr_out", "throttle_out", "motor", "m1", "m2", "m3", "m4", "_out"]
    for orig in cols:
        if any(tok in low[orig] for tok in tokens):
            if orig not in selected:
                selected.append(orig)
        if len(selected) >= max_cols:
            break

    if not selected:
        for orig in cols:
            if "duty" in low[orig] or "pwm" in low[orig]:
                selected.append(orig); break

    return selected[:max_cols]

def coerce_numeric(series: pd.Series) -> np.ndarray:
    return pd.to_numeric(series, errors="coerce").astype(float).values

def load_data(csv_path: str) -> Tuple[np.ndarray, List[np.ndarray], str, List[str]]:
    df = pd.read_csv(csv_path)
    t_col = find_time_column(df)
    if t_col is None:
        t = np.arange(len(df), dtype=float); t_name = "index"
    else:
        t = coerce_numeric(df[t_col]); t_name = t_col

    duty_cols = find_duty_columns(df, 4)
    if not duty_cols:
        raise KeyError(f"No duty-like columns found. Columns: {list(df.columns)}")

    duties = [coerce_numeric(df[c]) for c in duty_cols]
    mask = np.isfinite(t)
    for d in duties:
        mask &= np.isfinite(d)
    t = t[mask]
    duties = [d[mask] for d in duties]
    return t, duties, t_name, duty_cols

def compute_mean(duties: List[np.ndarray]) -> np.ndarray:
    if not duties:
        return np.array([], dtype=float)
    stacked = np.vstack(duties)
    return np.nanmean(stacked, axis=0)

def plot(csv: str, out: str, show: bool = True):
    t, duties, t_name, labels = load_data(csv)
    plt.figure(figsize=(14,6))
    for y,name in zip(duties, labels):
        plt.plot(t, y, label=name)
    mean_series = compute_mean(duties)
    if mean_series.size:
        plt.plot(t, mean_series, linestyle="--", label="duty_mean")
    plt.title("Motor Duty (up to 4) + Mean")
    plt.xlabel(t_name)
    plt.ylabel("duty")
    plt.grid(True)
    plt.legend(loc="best")
    plt.tight_layout()
    plt.savefig(out, dpi=300)
    if show:
        plt.show()

def main():
    import argparse
    ap = argparse.ArgumentParser(description="Plot up to 4 motor duty series + their mean (5 lines total).")
    ap.add_argument("--csv", default="converted_output.csv", help="Input CSV path")
    ap.add_argument("--out", default="duty_plot.png", help="Output PNG path")
    ap.add_argument("--no-show", action="store_true", help="Save only, no window")
    args = ap.parse_args()
    if not os.path.exists(args.csv):
        raise FileNotFoundError(f"CSV not found: {args.csv}")
    plot(args.csv, args.out, show=(not args.no_show))

if __name__ == "__main__":
    main()
