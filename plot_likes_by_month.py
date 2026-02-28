#!/usr/bin/env python3
"""Create a histogram PNG of YouTube likes by month."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plot histogram of likes by month from liked_videos.csv."
    )
    parser.add_argument(
        "--input",
        default="liked_videos.csv",
        help="Input CSV path from export_liked_videos.py (default: liked_videos.csv).",
    )
    parser.add_argument(
        "--output",
        default="likes_by_month.png",
        help="Output PNG path (default: likes_by_month.png).",
    )
    return parser.parse_args()


def parse_liked_at(value: str) -> date:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def month_range(start: date, end: date) -> list[str]:
    months: list[str] = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year += 1
            month = 1
    return months


def load_monthly_counts(path: Path) -> tuple[list[str], list[int]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        dates = [parse_liked_at(row["liked_at"]) for row in reader if row.get("liked_at")]

    if not dates:
        raise ValueError("No liked_at values found in input CSV.")

    counts = Counter(f"{d.year:04d}-{d.month:02d}" for d in dates)
    months = month_range(min(dates), max(dates))
    values = [counts[m] for m in months]
    return months, values


def plot_histogram(months: list[str], values: list[int], output: Path) -> None:
    width = max(12, len(months) * 0.22)
    fig, ax = plt.subplots(figsize=(width, 6), constrained_layout=True)
    ax.bar(months, values, color="#1f77b4", width=0.85)
    ax.set_title("YouTube Likes by Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Number of liked videos")
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    tick_step = max(1, len(months) // 12)
    tick_idx = list(range(0, len(months), tick_step))
    ax.set_xticks(tick_idx, [months[i] for i in tick_idx], rotation=45, ha="right")

    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=150)
    plt.close(fig)


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()

    if not input_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_path}")

    months, values = load_monthly_counts(input_path)
    plot_histogram(months, values, output_path)
    print(f"Saved histogram PNG to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
