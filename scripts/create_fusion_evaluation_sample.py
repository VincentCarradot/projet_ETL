from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path
from typing import Any

from common import clean, read_json, split_pipe


FIELDS = ["title", "year", "runtime_minutes", "directors"]


def read_imdb(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def display(value: Any) -> str:
    if isinstance(value, list):
        return "|".join(clean(item) for item in value if clean(item))
    return clean(value)


def index_by_imdb(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {clean(record.get("imdb_id")): record for record in records if clean(record.get("imdb_id"))}


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the manual evaluation sample required for Phase III.")
    parser.add_argument("--sources-dir", type=Path, default=Path("data/sources"))
    parser.add_argument("--fusion-file", type=Path, default=Path("data/fusion/fused_movies.json"))
    parser.add_argument("--output", type=Path, default=Path("data/fusion/manual_fusion_evaluation.csv"))
    parser.add_argument("--entities", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    fused = read_json(args.fusion_file, default=[]) or []
    imdb = index_by_imdb(read_imdb(args.sources_dir / "source_imdb.csv"))
    tmdb = index_by_imdb(read_json(args.sources_dir / "source_tmdb.json", default=[]) or [])
    wikidata = index_by_imdb(read_json(args.sources_dir / "source_wikidata.json", default=[]) or [])

    eligible = [row for row in fused if int(clean(row.get("source_count")) or 0) >= 2]
    rng = random.Random(args.seed)
    selected = rng.sample(eligible, min(args.entities, len(eligible)))

    rows = []
    for entity in selected:
        imdb_id = clean(entity.get("imdb_id"))
        for field in FIELDS:
            rows.append(
                {
                    "imdb_id": imdb_id,
                    "title_reference": clean(entity.get("title")),
                    "attribute": field,
                    "imdb_value": display(imdb.get(imdb_id, {}).get(field)),
                    "tmdb_value": display(tmdb.get(imdb_id, {}).get(field)),
                    "wikidata_value": display(wikidata.get(imdb_id, {}).get(field)),
                    "fused_value": display(entity.get(field)),
                    "external_reference_url": f"https://www.imdb.com/title/{imdb_id}/",
                    "expected_value": "",
                    "is_correct": "",
                    "comment": "",
                }
            )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {args.output} with {len(selected)} entities and {len(rows)} attribute checks.")


if __name__ == "__main__":
    main()
