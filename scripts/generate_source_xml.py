from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from common import clean, ensure_dir, read_json, split_pipe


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

LIST_FIELDS = ["genres", "directors", "writers", "actors", "production_countries"]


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
    values = as_list(values)
    if not values:
        return
    container = ET.SubElement(parent, name)
    for value in values:
        child = ET.SubElement(container, item_name)
        child.text = value


def write_xml(records: list[dict[str, Any]], source_name: str, output: Path) -> None:
    ensure_dir(output.parent)
    root = ET.Element("movies", {"source": source_name})
    for record in records:
        movie = ET.SubElement(root, "movie")
        for field in SCALAR_FIELDS:
            add_text(movie, field, record.get(field))
        add_list(movie, "genres", record.get("genres"), "genre")
        add_list(movie, "directors", record.get("directors"), "person")
        add_list(movie, "writers", record.get("writers"), "person")
        add_list(movie, "actors", record.get("actors"), "person")
        add_list(movie, "production_countries", record.get("production_countries"), "country")

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(output, encoding="utf-8", xml_declaration=True)
    print(f"Wrote {output} with {len(records)} records.")


def read_imdb(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert clean source files to integrated XML.")
    parser.add_argument("--sources-dir", type=Path, default=Path("data/sources"))
    parser.add_argument("--xml-dir", type=Path, default=Path("data/xml"))
    args = parser.parse_args()

    imdb = read_imdb(args.sources_dir / "source_imdb.csv")
    tmdb = read_json(args.sources_dir / "source_tmdb.json", default=[])
    wikidata = read_json(args.sources_dir / "source_wikidata.json", default=[])

    if imdb:
        write_xml(imdb, "imdb", args.xml_dir / "source_imdb.xml")
    else:
        print("Skipping IMDb XML: data/sources/source_imdb.csv not found.")

    if tmdb:
        write_xml(tmdb, "tmdb", args.xml_dir / "source_tmdb.xml")
    else:
        print("Skipping TMDb XML: data/sources/source_tmdb.json not found or empty.")

    if wikidata:
        write_xml(wikidata, "wikidata", args.xml_dir / "source_wikidata.xml")
    else:
        print("Skipping Wikidata XML: data/sources/source_wikidata.json not found or empty.")


if __name__ == "__main__":
    main()

