import argparse
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

DEFAULT_CSV = "converted_output.csv"
DEFAULT_OUT = "tof_duty_plot.png"

# -----------------------------
# Plot style (readability)
# -----------------------------
LEGEND_FONTSIZE = 20
TICK_FONTSIZE   = 30
LABEL_FONTSIZE  = 35
TITLE_FONTSIZE  = 35


def find_column(df, candidates):
    for name in df.columns:
        low = name.lower()
        if any(low == c.lower() for c in candidates):
            return name
    # 部分一致（例: motor_duty, duty_cycle）
    for name in df.columns:
        low = name.lower()
        if any(c.lower() in low for c in candidates):
            return name
    return None


def load_data(csv_path):
    df = pd.read_csv(csv_path)
    # time
    time_col = find_column(df, ["time", "t", "sec"])
    # tof
    tof_col = find_column(df, ["tof", "distance", "height", "alt", "altitude"])
    # duty
    duty_col = find_column(df, ["duty", "duty_cycle", "motor_duty", "throttle_out", "thr_out", "pwm"])

    missing = []
    if time_col is None: missing.append("time")
    if tof_col is None: missing.append("TOF")
    if duty_col is None: missing.append("duty")
    if missing:
        raise KeyError(f"Required columns not found ({', '.join(missing)}). Found columns: {list(df.columns)}")

    t   = pd.to_numeric(df[time_col], errors="coerce").values
    tof = pd.to_numeric(df[tof_col],  errors="coerce").values
    duty = pd.to_numeric(df[duty_col], errors="coerce").values

    mask = np.isfinite(t) & np.isfinite(tof)
    if np.any(np.isfinite(duty)):
        mask = mask & np.isfinite(duty)

    return t[mask], tof[mask], duty[mask], time_col, tof_col, duty_col


def smooth_series(x, window: int):
    if window < 3:
        return x
    s = pd.Series(x)
    med = s.rolling(window=window, center=True, min_periods=max(1, window//3)).median()
    sm = med.rolling(window=window, center=True, min_periods=max(1, window//3)).mean()
    return sm.values


def plot(t, tof, duty, out_path, window=21, target=None, tol=None, show=True,
         time_label="Time [s]", tof_label="TOF", duty_label="Duty"):

    # Figureを2段サブプロットに分割（横長）
    # fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(20, 8), sharex=True)
    fig, ax1 = plt.subplots(1, 1, figsize=(14, 5))


    # tick文字
    ax1.tick_params(axis="both", labelsize=TICK_FONTSIZE)
    # ax2.tick_params(axis="both", labelsize=TICK_FONTSIZE)

    # --- TOF subplot ---
    ax1.plot(t, tof,color="k", label="curent [mm]")
    if window and window >= 3:
        sm = smooth_series(tof, window)
        # ax1.plot(t, sm, linestyle="--", label=f"TOF (smoothed, w={window})")
        ax1.axhline(1600,color="k" ,linestyle="--", label=f"target [mm]")
    if target is not None:
        ax1.axhline(target, linestyle=":", linewidth=1.5, label=f"Target = {target}")
        if tol is not None and tol > 0:
            ax1.fill_between(t, target - tol, target + tol, alpha=0.15, label=f"±{tol} band")

    ax1.set_ylabel("Altisude [mm]", fontsize=LABEL_FONTSIZE)
    ax1.grid(True)
    ax1.legend(loc="best", fontsize=LEGEND_FONTSIZE)

    # --- DUTY subplot ---
    # ax2.plot(t, duty, label="curent")
    # duty_mean = float(np.nanmean(duty)) if duty.size > 0 else np.nan
    # if np.isfinite(duty_mean):
    #     ax2.axhline(duty_mean, linestyle="--", label=f"avarage")
    #     print(f"[INFO] DUTY mean: {duty_mean:.6f}")  # コンソール出力

    # ax2.set_xlabel(time_label, fontsize=LABEL_FONTSIZE)
    # ax2.set_ylabel("Alt duty", fontsize=LABEL_FONTSIZE)
    # ax2.grid(True)
    # ax2.legend(loc="best", fontsize=LEGEND_FONTSIZE)
    ax1.set_xlabel("Time [s]", fontsize=LABEL_FONTSIZE)

    # --- 方法B：図全体タイトルを最下部へ（キャプション風） ---
    title_text = ""

    # 下にタイトルを置くスペースを確保しつつ、tight_layout
    fig.tight_layout(rect=[0, 0.06, 1, 1])
    fig.text(0.5, 0.015, title_text, ha="center", va="bottom", fontsize=TITLE_FONTSIZE)

    plt.savefig(out_path, dpi=300)
    print(f"[INFO] Saved figure -> {out_path}")
    if show:
        plt.show()


def main():
    p = argparse.ArgumentParser(description="Show TOF and DUTY in separate subplots from converted_output.csv")
    p.add_argument("--csv", default=DEFAULT_CSV, help="Path to converted_output.csv")
    p.add_argument("--out", default=DEFAULT_OUT, help="Output PNG path")
    p.add_argument("--window", type=int, default=21, help="Smoothing window for TOF (odd number recommended)")
    p.add_argument("--target", type=float, default=None, help="Optional target line for TOF")
    p.add_argument("--tol", type=float, default=None, help="Optional ± tolerance band for TOF")
    p.add_argument("--no-show", action="store_true", help="Do not pop up the window (save only)")
    args = p.parse_args()

    if not os.path.exists(args.csv):
        print(f"[ERROR] CSV not found: {args.csv}", file=sys.stderr)
        sys.exit(1)

    try:
        t, tof, duty, time_col, tof_col, duty_col = load_data(args.csv)
    except Exception as e:
        print(f"[ERROR] Failed to load data: {e}", file=sys.stderr)
        sys.exit(2)

    time_label = f"{time_col}"
    tof_label = f"{tof_col}"
    duty_label = f"{duty_col}"

    plot(t, tof, duty, args.out, window=args.window,
         target=args.target, tol=args.tol, show=(not args.no_show),
         time_label=time_label, tof_label=tof_label, duty_label=duty_label)


if __name__ == "__main__":
    main()
