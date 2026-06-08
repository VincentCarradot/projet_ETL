from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


def as_bool(value: str) -> bool | None:
    value = value.strip().lower()
    if value in {"true", "1", "yes", "oui", "correct"}:
        return True
    if value in {"false", "0", "no", "non", "incorrect"}:
        return False
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure manual fusion accuracy by attribute.")
    parser.add_argument("--input", type=Path, default=Path("data/fusion/manual_fusion_evaluation.csv"))
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    totals: Counter[str] = Counter()
    correct: Counter[str] = Counter()
    entities: defaultdict[str, int] = defaultdict(int)
    for row in rows:
        verdict = as_bool(row.get("is_correct", ""))
        if verdict is None:
            continue
        field = row.get("attribute", "")
        totals[field] += 1
        correct[field] += int(verdict)
        entities[row.get("imdb_id", "")] += 1

    if not totals:
        raise SystemExit("No manual verdicts found. Fill the is_correct column first.")

    print(f"Evaluated entities: {len(entities)}")
    for field in sorted(totals):
        accuracy = correct[field] / totals[field]
        print(f"{field}: {correct[field]}/{totals[field]} = {accuracy:.2%}")
    overall_correct = sum(correct.values())
    overall_total = sum(totals.values())
    print(f"Overall accuracy: {overall_correct}/{overall_total} = {overall_correct / overall_total:.2%}")


if __name__ == "__main__":
    main()
