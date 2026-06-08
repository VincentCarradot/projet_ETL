from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
from typing import Any

from common import clean, read_json


ZERO_AS_MISSING_FIELDS = {"budget", "revenue", "runtime_minutes"}


def read_imdb(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def missing_count(records: list[dict[str, Any]], field: str) -> int:
    count = 0
    for record in records:
        value = record.get(field)
        if isinstance(value, list):
            if not value:
                count += 1
            continue

        value = clean(value)
        if not value:
            count += 1
            continue
        if field in ZERO_AS_MISSING_FIELDS and value in {"0", "0.0"}:
            count += 1
    return count


def profile(name: str, records: list[dict[str, Any]]) -> None:
    print(f"\n{name}")
    print("-" * len(name))
    print(f"Entities: {len(records)}")
    if not records:
        return

    fields = sorted({field for record in records for field in record})
    print(f"Attributes: {len(fields)}")
    print("Missing values:")
    for field in fields:
        missing = missing_count(records, field)
        pct = (missing / len(records)) * 100 if records else 0
        print(f"  {field}: {missing} ({pct:.1f}%)")


def id_set(records: list[dict[str, Any]], field: str = "imdb_id") -> set[str]:
    return {clean(record.get(field)) for record in records if clean(record.get(field))}


def main() -> None:
    parser = argparse.ArgumentParser(description="Profile clean source files and overlaps.")
    parser.add_argument("--sources-dir", type=Path, default=Path("data/sources"))
    args = parser.parse_args()

    imdb = read_imdb(args.sources_dir / "source_imdb.csv")
    tmdb = read_json(args.sources_dir / "source_tmdb.json", default=[]) or []
    wikidata = read_json(args.sources_dir / "source_wikidata.json", default=[]) or []

    profile("IMDb", imdb)
    profile("TMDb", tmdb)
    profile("Wikidata", wikidata)

    imdb_ids = id_set(imdb)
    tmdb_ids = id_set(tmdb)
    wikidata_ids = id_set(wikidata)

    print("\nOverlaps by IMDb id")
    print("-------------------")
    print(f"IMDb & TMDb: {len(imdb_ids & tmdb_ids)}")
    print(f"IMDb & Wikidata: {len(imdb_ids & wikidata_ids)}")
    print(f"TMDb & Wikidata: {len(tmdb_ids & wikidata_ids)}")
    print(f"IMDb & TMDb & Wikidata: {len(imdb_ids & tmdb_ids & wikidata_ids)}")

    source_counter = Counter()
    for imdb_id in imdb_ids:
        source_counter[imdb_id] += 1
    for imdb_id in tmdb_ids:
        source_counter[imdb_id] += 1
    for imdb_id in wikidata_ids:
        source_counter[imdb_id] += 1
    at_least_two = sum(1 for count in source_counter.values() if count >= 2)
    print(f"Entities present in at least 2 sources: {at_least_two}")


if __name__ == "__main__":
    main()
