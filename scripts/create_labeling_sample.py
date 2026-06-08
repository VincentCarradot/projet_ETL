from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path
from typing import Any

from common import ensure_dir


def read_pairs(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run scripts/resolve_identity.py first.")
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def split_name(index: int, total: int) -> str:
    ratio = index / total if total else 0
    if ratio < 0.6:
        return "train"
    if ratio < 0.8:
        return "validation"
    return "test"


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a manual labeling sample for identity resolution.")
    parser.add_argument("--input", type=Path, default=Path("data/identity/candidate_pairs.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/identity/manual_label_sample.csv"))
    parser.add_argument("--size", type=int, default=600)
    parser.add_argument("--seed", type=int, default=123)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    rows = read_pairs(args.input)
    positives = [row for row in rows if row.get("gold_match") == "true"]
    negatives = [row for row in rows if row.get("gold_match") != "true"]
    hard_negatives = [
        row
        for row in negatives
        if float(row.get("title_similarity") or 0) >= 0.65
        or float(row.get("rich_score") or 0) >= 0.45
    ]

    target_positive = max(1, int(args.size * 0.20))
    target_hard_negative = max(1, int(args.size * 0.30))
    target_random_negative = max(1, args.size - target_positive - target_hard_negative)

    sample = []
    sample.extend(rng.sample(positives, min(target_positive, len(positives))))
    sample.extend(rng.sample(hard_negatives, min(target_hard_negative, len(hard_negatives))))
    remaining_negatives = [row for row in negatives if row not in sample]
    sample.extend(rng.sample(remaining_negatives, min(target_random_negative, len(remaining_negatives))))
    rng.shuffle(sample)

    output_rows = []
    for index, row in enumerate(sample):
        output = {
            "split": split_name(index, len(sample)),
            "manual_label": "",
            "silver_label": row.get("gold_match", ""),
            "source_a": row.get("source_a", ""),
            "id_a": row.get("id_a", ""),
            "source_b": row.get("source_b", ""),
            "id_b": row.get("id_b", ""),
            "imdb_id_a": row.get("imdb_id_a", ""),
            "imdb_id_b": row.get("imdb_id_b", ""),
            "title_similarity": row.get("title_similarity", ""),
            "year_delta": row.get("year_delta", ""),
            "runtime_delta": row.get("runtime_delta", ""),
            "director_jaccard": row.get("director_jaccard", ""),
            "actor_jaccard": row.get("actor_jaccard", ""),
            "rich_score": row.get("rich_score", ""),
        }
        output_rows.append(output)

    ensure_dir(args.output.parent)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"Wrote {args.output} with {len(output_rows)} pairs.")


if __name__ == "__main__":
    main()

