from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from common import clean, split_pipe


SCALAR_FIELDS = [
    "source_id",
    "imdb_id",
    "tmdb_id",
    "wikidata_id",
    "title",
    "original_title",
    "year",
    "release_date",
    "runtime_minutes",
    "average_rating",
    "num_votes",
    "vote_average",
    "vote_count",
    "budget",
    "revenue",
    "popularity",
    "overview",
]

LIST_FIELDS = {
    "genres": "genre",
    "directors": "person",
    "writers": "person",
    "actors": "person",
    "production_countries": "country",
}


def as_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [clean(item) for item in value if clean(item)]
    return split_pipe(value)


def add_text(parent: ET.Element, name: str, value: Any) -> None:
    value = clean(value)
    if not value:
        return
    child = ET.SubElement(parent, name)
    child.text = value


def add_list(parent: ET.Element, name: str, values: Any, item_name: str) -> None:
    items = as_list(values)
    if not items:
        return
    container = ET.SubElement(parent, name)
    for item in items:
        child = ET.SubElement(container, item_name)
        child.text = item


def parse_records(source: str, payload: str) -> list[dict[str, Any]]:
    if source == "imdb":
        return list(csv.DictReader(io.StringIO(payload)))
    data = json.loads(payload)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list for source {source}.")
    return data


def records_to_xml(source: str, records: list[dict[str, Any]]) -> bytes:
    root = ET.Element("movies", {"source": source})
    for record in records:
        movie = ET.SubElement(root, "movie")
        for field in SCALAR_FIELDS:
            add_text(movie, field, record.get(field))
        for field, item_name in LIST_FIELDS.items():
            add_list(movie, field, record.get(field), item_name)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    output = io.BytesIO()
    tree.write(output, encoding="utf-8", xml_declaration=True)
    return output.getvalue()


def read_input(path: Path | None) -> str:
    if path:
        return path.read_text(encoding="utf-8")
    return sys.stdin.buffer.read().decode("utf-8")


def write_output(path: Path | None, payload: bytes) -> None:
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        return
    sys.stdout.buffer.write(payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="NiFi-friendly stream converter from clean source files to XML.")
    parser.add_argument("--source", choices=["imdb", "tmdb", "wikidata"], required=True)
    parser.add_argument("--input", type=Path, default=None, help="Optional local input file for tests outside NiFi.")
    parser.add_argument("--output", type=Path, default=None, help="Optional local output file for tests outside NiFi.")
    args = parser.parse_args()

    payload = read_input(args.input)
    records = parse_records(args.source, payload)
    write_output(args.output, records_to_xml(args.source, records))


if __name__ == "__main__":
    main()

