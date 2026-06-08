from __future__ import annotations

import argparse
import csv
from pathlib import Path


def as_bool(value: str) -> bool | None:
    value = value.strip().lower()
    if value in {"true", "1", "yes", "oui", "match"}:
        return True
    if value in {"false", "0", "no", "non", "non-match", "non_match"}:
        return False
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate rich similarity using manually labeled identity pairs.")
    parser.add_argument("--input", type=Path, default=Path("data/identity/manual_label_sample.csv"))
    parser.add_argument("--threshold", type=float, default=0.82)
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    tp = fp = fn = tn = labeled = 0
    for row in rows:
        gold = as_bool(row.get("manual_label", ""))
        if gold is None:
            continue
        labeled += 1
        predicted = float(row.get("rich_score") or 0) >= args.threshold
        if predicted and gold:
            tp += 1
        elif predicted:
            fp += 1
        elif gold:
            fn += 1
        else:
            tn += 1

    if not labeled:
        raise SystemExit("No manual labels found. Fill the manual_label column first.")
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    print(f"Labeled pairs: {labeled}")
    print(f"TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"Precision={precision:.4f} Recall={recall:.4f} F1={f1:.4f}")


if __name__ == "__main__":
    main()

