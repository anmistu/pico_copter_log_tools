#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
follow_target_pitch_complete.py

目的:
  PicoCopterのログCSV（converted_output.csv など）から、
  yaw(=dx) と pitch(=depth or dy) の追従評価に使えるグラフを作り、
  コマンド実行だけで PNG を自動保存します（デフォルト）。

ポイント:
  - rollは扱いません（yaw/pitch前提）
  - follow_fresh が無い場合でも follow_last_us または rx_hz から推定
  - 列名が揺れても動くように「列名自動検出」
  - 既定で PNG 保存（--out で保存名指定可）
  - 画面表示は不要なことが多いので既定は表示しません（--show で表示）

使い方:
  python3 follow_target_pitch_complete.py converted_output.csv
  python3 follow_target_pitch_complete.py converted_output.csv --out myplot.png
  python3 follow_target_pitch_complete.py converted_output.csv --skiprows 44 --target 2.0 --timeout 0.2
"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np
import pandas as pd

# 保存が主目的なので headless 環境でも動くように Agg を使う
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["lines.linewidth"] = 3.0   # ←プロット線（plot/axhline等）を太く
plt.rcParams["axes.linewidth"]  = 2.2   # （任意）枠線も少し太く

# -----------------------------
# Plot style (readability)
# -----------------------------
LEGEND_FONTSIZE = 38
TICK_FONTSIZE   = 38
LABEL_FONTSIZE  = 43
TITLE_FONTSIZE  = 43

# 青い背景（追従区間の塗り）を消す
ENABLE_SHADE = False


def title_bottom(ax, text: str, y: float = -0.24, fontsize: int = 16) -> None:
    """
    方法A：各サブプロットのタイトルを「下」に表示する
    """
    ax.text(
        0.5, y, text,
        transform=ax.transAxes,
        ha="center", va="top",
        fontsize=fontsize
    )


# -----------------------------
# Column auto-detection helpers
# -----------------------------
def _norm(s: str) -> str:
    return str(s).strip().lower().replace(" ", "").replace("-", "_")


def find_col(df: pd.DataFrame, candidates: Sequence[str], contains: bool = True) -> Optional[str]:
    cols = list(df.columns)
    norm_map = {_norm(c): c for c in cols}

    # exact
    for cand in candidates:
        key = _norm(cand)
        if key in norm_map:
            return norm_map[key]

    # substring
    if contains:
        norm_cols = [(_norm(c), c) for c in cols]
        for cand in candidates:
            ck = _norm(cand)
            for nk, orig in norm_cols:
                if ck in nk:
                    return orig
    return None


def require_col(df: pd.DataFrame, name: str, candidates: Sequence[str]) -> str:
    col = find_col(df, candidates, contains=True)
    if col is None:
        raise KeyError(
            f"必要な列 '{name}' が見つかりません。\n"
            f"  探した候補: {list(candidates)}\n"
            f"  CSVに存在する列: {list(df.columns)}"
        )
    return col


# -----------------------------
# Config / computed series
# -----------------------------
@dataclass
class Cols:
    time: str
    depth: Optional[str]
    depth_target: Optional[str]
    e_pos: Optional[str]
    dx_px: Optional[str]
    dy_px: Optional[str]
    ex_dx: Optional[str]
    ex_dy: Optional[str]
    follow_on: Optional[str]
    follow_fresh: Optional[str]
    follow_last_us: Optional[str]
    rx_hz: Optional[str]
    follow_pitch_cmd: Optional[str]   # [rad] 追従が加算したPitch角（もしログにあれば）


def detect_columns(df: pd.DataFrame) -> Cols:
    time_col = require_col(df, "time", ["time", "t", "log_time", "logtime", "sec", "seconds"])

    depth_col = find_col(df, ["follow_depth_m", "depth_m", "depth", "z_m", "z", "dist_m", "distance_m"])
    depth_target_col = find_col(df, ["depth_target", "follow_depth_target_m", "target_depth_m",
                                     "depth_ref_m", "dist_target_m", "distance_target_m",
                                     "follow_distance_m", "FOLLOW_DISTANCE_M"])
    e_pos_col = find_col(df, ["e_pos_follow", "depth_error_m", "e_pos", "e_depth", "dist_error_m", "distance_error_m"])

    dx_px_col = find_col(df, ["dx_px", "follow_dx", "follow_dx_px", "g_follow_dx", "dx"])
    dy_px_col = find_col(df, ["dy_px", "follow_dy", "follow_dy_px", "g_follow_dy", "dy"])

    ex_dx_col = find_col(df, ["ex_dx", "dx_norm", "dx_n", "follow_ex_dx"])
    ex_dy_col = find_col(df, ["ex_dy", "dy_norm", "dy_n", "follow_ex_dy"])

    follow_on_col = find_col(df, ["follow_on", "follow_enable", "follow_enabled", "g_follow_enabled", "follow"])
    follow_fresh_col = find_col(df, ["follow_fresh", "follow_data_fresh", "follow_valid", "follow_is_fresh", "fresh_follow"])
    follow_last_us_col = find_col(df, ["follow_last_us", "g_follow_last_us", "last_us", "last_rx_us"])
    rx_hz_col = find_col(df, ["rx_hz", "follow_rx_hz", "g_follow_rx_hz", "recv_hz", "receive_hz"])

    follow_pitch_cmd_col = find_col(df, ["follow_pitch_cmd", "pitch_cmd", "theta_add", "theta_cmd_add", "pitch_add"])

    return Cols(
        time=time_col,
        depth=depth_col,
        depth_target=depth_target_col,
        e_pos=e_pos_col,
        dx_px=dx_px_col,
        dy_px=dy_px_col,
        ex_dx=ex_dx_col,
        ex_dy=ex_dy_col,
        follow_on=follow_on_col,
        follow_fresh=follow_fresh_col,
        follow_last_us=follow_last_us_col,
        rx_hz=rx_hz_col,
        follow_pitch_cmd=follow_pitch_cmd_col,
    )


def compute_follow_on(df: pd.DataFrame, cols: Cols) -> np.ndarray:
    if cols.follow_on is None:
        return np.ones(len(df), dtype=bool)
    return (df[cols.follow_on].astype(float).values > 0.5)


def compute_follow_fresh(df: pd.DataFrame, cols: Cols, timeout_s: float, fresh_min_hz: float) -> np.ndarray:
    """
    優先順位:F
      1) follow_fresh 列
      2) follow_last_us の変化から timeout で推定
      3) rx_hz >= fresh_min_hz
      4) 何も無ければ False
    """
    if cols.follow_fresh is not None:
        return (df[cols.follow_fresh].astype(float).values > 0.5)

    t = df[cols.time].astype(float).values

    if cols.follow_last_us is not None:
        last_us = df[cols.follow_last_us].astype(np.float64).values
        update_event = np.zeros_like(last_us, dtype=bool)
        update_event[1:] = (np.diff(last_us) != 0)

        last_update_t = np.full_like(t, fill_value=np.nan, dtype=np.float64)
        last_update_t[update_event] = t[update_event]

        if np.any(update_event):
            for i in range(1, len(last_update_t)):
                if np.isnan(last_update_t[i]):
                    last_update_t[i] = last_update_t[i - 1]
            age = t - last_update_t
            return np.isfinite(age) & (age <= timeout_s)

        return np.zeros(len(df), dtype=bool)

    if cols.rx_hz is not None:
        rx = df[cols.rx_hz].astype(float).values
        return rx >= float(fresh_min_hz)

    return np.zeros(len(df), dtype=bool)


def compute_depth_target(df: pd.DataFrame, cols: Cols, target_m: float) -> np.ndarray:
    if cols.depth_target is not None:
        v = df[cols.depth_target].astype(float).values
        if np.any(~np.isfinite(v)):
            v = pd.Series(v).fillna(method="ffill").fillna(method="bfill").values
        return v
    return np.full(len(df), float(target_m), dtype=np.float64)


def compute_e_pos(depth_target: np.ndarray, depth_current: np.ndarray) -> np.ndarray:
    return depth_target - depth_current


def compute_ex_from_px(px: np.ndarray, full_scale_px: float = 320.0, deadband_px: float = 10.0) -> np.ndarray:
    x = px.astype(np.float64).copy()
    x[np.abs(x) < deadband_px] = 0.0
    x = x / float(full_scale_px)
    x = np.clip(x, -1.0, 1.0)
    return x


def _shade_mask(ax, t: np.ndarray, mask: np.ndarray) -> None:
    if not ENABLE_SHADE:
        return
    idx = np.where(mask)[0]
    if len(idx) == 0:
        return
    starts = [idx[0]]
    ends = []
    for i in range(1, len(idx)):
        if idx[i] != idx[i - 1] + 1:
            ends.append(idx[i - 1])
            starts.append(idx[i])
    ends.append(idx[-1])
    for s, e in zip(starts, ends):
        ax.axvspan(t[s], t[e], alpha=0.12)


def read_csv_robust(path: str, skiprows: int = 0) -> pd.DataFrame:
    df = pd.read_csv(path, comment="#", skiprows=skiprows)
    unnamed = [c for c in df.columns if _norm(c).startswith("unnamed")]
    if len(unnamed) == len(df.columns):
        raise RuntimeError(
            "CSVにヘッダが無い/壊れている可能性があります。\n"
            "converted_output.csv のように列名付きに変換してください。"
        )
    return df


def default_out_path(csv_path: str) -> str:
    base = os.path.splitext(os.path.basename(csv_path))[0]
    return f"{base}_follow_pitch.png"


def plot_and_save(df: pd.DataFrame, cols: Cols, target_m: float, timeout_s: float, fresh_min_hz: float,
                  out_path: str, show: bool) -> None:

    t = df[cols.time].astype(float).values
    follow_on = compute_follow_on(df, cols)
    follow_fresh = compute_follow_fresh(df, cols, timeout_s=timeout_s, fresh_min_hz=fresh_min_hz)
    follow_mask = follow_on & follow_fresh

    # series
    depth_cur = df[cols.depth].astype(float).values if cols.depth is not None else None
    depth_tgt = compute_depth_target(df, cols, target_m=target_m)
    e_pos = compute_e_pos(depth_tgt, depth_cur) if depth_cur is not None else None

    dx_px = df[cols.dx_px].astype(float).values if cols.dx_px is not None else None
    dy_px = df[cols.dy_px].astype(float).values if cols.dy_px is not None else None

    ex_dx = df[cols.ex_dx].astype(float).values if cols.ex_dx is not None else (compute_ex_from_px(dx_px) if dx_px is not None else None)
    ex_dy = df[cols.ex_dy].astype(float).values if cols.ex_dy is not None else (compute_ex_from_px(dy_px) if dy_px is not None else None)

    rx = df[cols.rx_hz].astype(float).values if cols.rx_hz is not None else None
    pitch_cmd = df[cols.follow_pitch_cmd].astype(float).values if cols.follow_pitch_cmd is not None else None

    # plot layout（必要な段数だけ作る：空の5段目が出ない）
    nrows = 2  # depth, e_pos, offsets
    if pitch_cmd is not None:
        nrows += 1
    # if rx is not None:
    #     nrows += 1

    # 横長 + 段数に応じて高さも確保（タイトルを下に出すため）
    fig_w = 24
    fig_h = max(9.5, 2.3 * nrows)
    fig, axes = plt.subplots(nrows=nrows, ncols=1, figsize=(25, 18), sharex=True)
    axes = np.atleast_1d(axes)

    # tick文字サイズ（全サブプロット）
    for ax in axes:
        ax.tick_params(axis="both", labelsize=TICK_FONTSIZE)

    ai = 0

    # 1) depth
    ax0 = axes[ai]; ai += 1
    if depth_cur is not None:
        ax0.plot(t, depth_cur,color="k" ,label="current [m]")
    ax0.plot(t, depth_tgt,color="k", linestyle="--", label="target [m]")
    ax0.set_ylabel("Distance [m]", fontsize=LABEL_FONTSIZE)
    ax0.grid(True)
    ax0.legend(fontsize=LEGEND_FONTSIZE, loc="best")
    title_bottom(ax0, "", fontsize=TITLE_FONTSIZE)
    _shade_mask(ax0, t, follow_mask)

    # 2) e_pos（凡例から e_pos を消す）
    # ax1 = axes[ai]; ai += 1
    # if e_pos is not None:
    #     ax1.plot(t, e_pos)  # labelなし
    #     ax1.axhline(0.0, linestyle="--")
    #     # ax1.legend(...) は呼ばない
    # else:
    #     ax1.text(0.01, 0.8, "depth column not found", transform=ax1.transAxes, fontsize=LABEL_FONTSIZE)

    # ax1.set_ylabel("Error [m]", fontsize=LABEL_FONTSIZE)
    # ax1.grid(True)
    # title_bottom(ax1, "Distance error", fontsize=TITLE_FONTSIZE)
    # _shade_mask(ax1, t, follow_mask)

    # 3) normalized only (NO px axis/ticks/labels)
    ax2 = axes[ai]; ai += 1

    # ex_dx / ex_dy が None の可能性に備えてガード（通常は compute_ex_from_px で埋まるはず）
    if ex_dx is not None:
        ax2.plot(t, ex_dx,color="k" ,linestyle="-", label="curent")
    if ex_dy is not None:
        ax2.plot(t, ex_dy,color="k" , linestyle="--", label="")

    ax2.axhline(0.0,color="k" ,linestyle="--",label="target")
    ax2.set_ylabel("Distance from center", fontsize=LABEL_FONTSIZE)

    # normalized だけなので見やすい範囲に固定（不要なら削除OK）
    ax2.set_ylim(-1.05, 1.05)

    ax2.grid(True)
    ax2.legend(fontsize=LEGEND_FONTSIZE, loc="best")

    title_bottom(ax2, "", fontsize=TITLE_FONTSIZE)
    _shade_mask(ax2, t, follow_mask)
    


    # 4) optional: pitch_cmd（あれば）
    if pitch_cmd is not None:
        axp = axes[ai]; ai += 1
        axp.plot(t, pitch_cmd, label="follow_pitch_cmd [rad]")
        axp.axhline(0.0, linestyle="--")
        axp.set_ylabel("rad", fontsize=LABEL_FONTSIZE)
        axp.grid(True)
        axp.legend(fontsize=LEGEND_FONTSIZE, loc="best")
        title_bottom(axp, "follow_pitch_cmd (added pitch angle) [rad]", fontsize=TITLE_FONTSIZE)
        _shade_mask(axp, t, follow_mask)

    # 5) optional: rx_hz（凡例から rx_hz を消す）
    # if rx is not None:
    #     axr = axes[ai]; ai += 1
    #     axr.plot(t, rx)  # labelなし
    #     axr.set_ylabel("rate [Hz]", fontsize=LABEL_FONTSIZE)
    #     axr.grid(True)
    #     # axr.legend(...) は呼ばない
    #     title_bottom(axr, "Receive rate", y=-0.35, fontsize=TITLE_FONTSIZE)
    #     _shade_mask(axr, t, follow_mask)

    axes[-1].set_xlabel("Time [s]", fontsize=LABEL_FONTSIZE)

    # タイトルを下に出すので、段間を広めに確保
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    fig.subplots_adjust(hspace=0.35)

    fig.savefig(out_path, dpi=150)
    print(f"Saved PNG: {out_path}")

    if show:
        try:
            plt.show()
        except Exception:
            pass

    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", help="converted_output.csv など（列名付き推奨）")
    ap.add_argument("--skiprows", type=int, default=0, help="先頭の不要行をスキップ（例: 44）")
    ap.add_argument("--target", type=float, default=2.0, help="目標距離[m]（列が無い場合に使用）")
    ap.add_argument("--timeout", type=float, default=0.2, help="fresh判定の許容遅延[s]（follow_last_us推定時）")
    ap.add_argument("--fresh-min-hz", type=float, default=1.0, help="rx_hzからfresh判定する場合の閾値[Hz]")
    ap.add_argument("--out", type=str, default="", help="保存するPNGパス（省略時は <csv名>_follow_pitch.png）")
    ap.add_argument("--show", action="store_true", help="PNG保存後に表示も試みる（GUI環境のみ）")
    args = ap.parse_args()

    df = read_csv_robust(args.csv, skiprows=args.skiprows)
    cols = detect_columns(df)

    print("===== DETECTED COLUMNS =====")
    for k, v in cols.__dict__.items():
        print(f"{k:>16}: {v}")
    print("============================")

    out_path = args.out.strip() if args.out.strip() else default_out_path(args.csv)

    plot_and_save(
        df=df,
        cols=cols,
        target_m=args.target,
        timeout_s=args.timeout,
        fresh_min_hz=args.fresh_min_hz,
        out_path=out_path,
        show=args.show,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
