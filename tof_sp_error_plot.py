#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Plot TOF vs SP and the altitude error over time.

Looks for columns containing:
  - time:  time, t, sec
  - tof:   tof, distance, height, alt, altitude
  - sp:    sp, target, alt_sp, altitude_sp, setpoint, set_point
  - error: err, error, alt_error, alt_err, error_mm

Usage:
  python3 tof_sp_error_plot.py --csv converted_output.csv --out sp_err_plot.png --window 21 --tol 150
"""
import argparse
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

DEFAULT_CSV = "converted_output.csv"
DEFAULT_OUT = "tof_sp_err_plot.png"

def find_column(df, candidates):
    # exact (case-insensitive)
    for name in df.columns:
        low = name.lower()
        if any(low == c.lower() for c in candidates):
            return name
    # partial
    for name in df.columns:
        low = name.lower()
        if any(c.lower() in low for c in candidates):
            return name
    return None

def load_columns(csv_path):
    df = pd.read_csv(csv_path)

    time_col = find_column(df, ["time", "t", "sec"])
    tof_col  = find_column(df, ["tof", "distance", "height", "alt", "altitude"])
    sp_col   = find_column(df, ["sp", "target", "alt_sp", "altitude_sp", "setpoint", "set_point"])
    err_col  = find_column(df, ["err", "error", "alt_error", "alt_err", "error_mm"])

    missing = []
    if time_col is None: missing.append("time")
    if tof_col  is None: missing.append("TOF")
    if sp_col   is None: missing.append("SP")
    if err_col  is None: missing.append("error")
    if missing:
        raise KeyError(f"Required columns not found ({', '.join(missing)}). Found columns: {list(df.columns)}")

    t   = pd.to_numeric(df[time_col], errors="coerce").values
    tof = pd.to_numeric(df[tof_col],  errors="coerce").values
    sp  = pd.to_numeric(df[sp_col],   errors="coerce").values
    err = pd.to_numeric(df[err_col],  errors="coerce").values

    mask = np.isfinite(t) & np.isfinite(tof) & np.isfinite(sp) & np.isfinite(err)
    return df.loc[mask], time_col, tof_col, sp_col, err_col

def smooth_series(x, window: int):
    if window < 3:
        return x
    s = pd.Series(x)
    med = s.rolling(window=window, center=True, min_periods=max(1, window//3)).median()
    sm = med.rolling(window=window, center=True, min_periods=max(1, window//3)).mean()
    return sm.values

def plot_sp_err(df, time_col, tof_col, sp_col, err_col, out_path,
                window=21, tol=None, show=True,
                time_label=None, tof_label=None, sp_label=None, err_label=None):
    t   = df[time_col].values
    tof = df[tof_col].values
    sp  = df[sp_col].values
    err = df[err_col].values

    if time_label is None: time_label = time_col
    if tof_label  is None: tof_label  = tof_col
    if sp_label   is None: sp_label   = sp_col
    if err_label  is None: err_label  = err_col

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

    # --- Top: TOF & SP ---
    ax1.plot(t, tof, label=f"{tof_label} (raw)")
    if window and window >= 3:
        sm = smooth_series(tof, window)
        ax1.plot(t, sm, linestyle="--", label=f"{tof_label} (smoothed, w={window})")
    ax1.plot(t, sp, linestyle=":", label=f"{sp_label}")

    if tol is not None and tol > 0:
        upper = sp + tol
        lower = sp - tol
        ax1.fill_between(t, lower, upper, alpha=0.15, label=f"±{tol} band")

    ax1.set_ylabel("Altitude [mm]")
    ax1.set_title("TOF vs SP and Altitude Error over Time")
    ax1.grid(True)
    ax1.legend(loc="best")

    # --- Bottom: Error ---
    ax2.plot(t, err, label=err_label)
    ax2.axhline(0.0, linestyle="--", linewidth=1.0, label="zero")
    ax2.set_xlabel(time_label)
    ax2.set_ylabel("Error [mm] (SP - TOF)")
    ax2.grid(True)
    ax2.legend(loc="best")

    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    print(f"[INFO] Saved figure -> {out_path}")
    if show:
        plt.show()

def main():
    p = argparse.ArgumentParser(description="Plot SP and Error from converted_output.csv")
    p.add_argument("--csv", default=DEFAULT_CSV, help="Path to converted_output.csv")
    p.add_argument("--out", default=DEFAULT_OUT, help="Output PNG path")
    p.add_argument("--window", type=int, default=21, help="Smoothing window for TOF (odd number recommended)")
    p.add_argument("--tol", type=float, default=150.0, help="± tolerance band [mm] around SP (e.g., 150 for ±15cm). Set 0 to disable.")
    p.add_argument("--no-show", action="store_true", help="Do not pop up the window (save only)")
    args = p.parse_args()

    if not os.path.exists(args.csv):
        print(f"[ERROR] CSV not found: {args.csv}", file=sys.stderr)
        sys.exit(1)

    df, time_col, tof_col, sp_col, err_col = load_columns(args.csv)
    plot_sp_err(df, time_col, tof_col, sp_col, err_col,
                args.out, window=args.window, tol=(None if args.tol==0 else args.tol),
                show=(not args.no_show))

if __name__ == "__main__":
    main()