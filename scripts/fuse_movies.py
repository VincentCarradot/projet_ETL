from __future__ import annotations

import argparse
import csv
import json
import statistics
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from common import clean, ensure_dir, parse_float, parse_int, read_json, split_pipe


SOURCE_PRIORITY = ["tmdb", "imdb", "wikidata"]
TEXT_PRIORITY = ["imdb", "tmdb", "wikidata"]


def read_imdb(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def source_records(sources_dir: Path) -> dict[str, dict[str, dict[str, Any]]]:
    records = {
        "imdb": read_imdb(sources_dir / "source_imdb.csv"),
        "tmdb": read_json(sources_dir / "source_tmdb.json", default=[]) or [],
        "wikidata": read_json(sources_dir / "source_wikidata.json", default=[]) or [],
    }
    return {
        source: {clean(record.get("source_id")): record for record in rows if clean(record.get("source_id"))}
        for source, rows in records.items()
    }


def as_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [clean(item) for item in value if clean(item)]
    return split_pipe(value)


def non_empty_values(records: list[tuple[str, dict[str, Any]]], field: str) -> list[tuple[str, Any]]:
    values = []
    for source, record in records:
        value = record.get(field)
        if isinstance(value, list):
            if value:
                values.append((source, value))
        elif clean(value):
            values.append((source, value))
    return values


def choose_by_priority(records: list[tuple[str, dict[str, Any]]], field: str, priority: list[str]) -> tuple[Any, str]:
    values = non_empty_values(records, field)
    for source_name in priority:
        for source, value in values:
            if source == source_name:
                return value, source
    if values:
        return values[0][1], values[0][0]
    return "", ""


def vote_scalar(records: list[tuple[str, dict[str, Any]]], field: str) -> tuple[str, str]:
    values = [(source, clean(value)) for source, value in non_empty_values(records, field)]
    if not values:
        return "", ""
    counts = Counter(value for _, value in values)
    best_value, best_count = counts.most_common(1)[0]
    if best_count > 1:
        provenance = "|".join(source for source, value in values if value == best_value)
        return best_value, provenance
    value, source = choose_by_priority(records, field, SOURCE_PRIORITY)
    return clean(value), source


def median_numeric(records: list[tuple[str, dict[str, Any]]], field: str) -> tuple[str, str]:
    parsed: list[tuple[str, float]] = []
    for source, value in non_empty_values(records, field):
        number = parse_float(value)
        if number is not None and number != 0:
            parsed.append((source, number))
    if not parsed:
        return "", ""
    median_value = statistics.median(number for _, number in parsed)
    if median_value.is_integer():
        value = str(int(median_value))
    else:
        value = f"{median_value:.2f}"
    return value, "|".join(source for source, _ in parsed)


def union_list(records: list[tuple[str, dict[str, Any]]], field: str) -> tuple[list[str], str]:
    seen: dict[str, str] = {}
    provenance = []
    for source, record in records:
        values = as_list(record.get(field))
        if values:
            provenance.append(source)
        for value in values:
            key = value.casefold()
            if key not in seen:
                seen[key] = value
    return list(seen.values()), "|".join(sorted(set(provenance)))


def source_only(records: list[tuple[str, dict[str, Any]]], field: str, source_name: str) -> tuple[str, str]:
    for source, record in records:
        if source == source_name and clean(record.get(field)):
            value = clean(record.get(field))
            if value in {"0", "0.0"} and field in {"budget", "revenue"}:
                return "", ""
            return value, source
    return "", ""


def fuse_cluster(cluster: dict[str, Any], lookup: dict[str, dict[str, dict[str, Any]]]) -> dict[str, Any]:
    records: list[tuple[str, dict[str, Any]]] = []
    for member in cluster.get("members", []):
        source = clean(member.get("source"))
        source_id = clean(member.get("source_id"))
        record = lookup.get(source, {}).get(source_id)
        if record:
            records.append((source, record))

    fused: dict[str, Any] = {
        "cluster_id": clean(cluster.get("cluster_id")),
        "imdb_id": clean(cluster.get("imdb_id")),
        "sources": "|".join(sorted({source for source, _ in records})),
        "source_count": str(len({source for source, _ in records})),
        "provenance": {},
    }

    for field in ["title", "original_title", "overview"]:
        value, provenance = choose_by_priority(records, field, TEXT_PRIORITY if field != "overview" else ["tmdb"])
        fused[field] = clean(value)
        fused["provenance"][field] = provenance

    for field in ["year", "release_date"]:
        value, provenance = vote_scalar(records, field)
        fused[field] = clean(value)
        fused["provenance"][field] = provenance

    for field in ["runtime_minutes"]:
        value, provenance = median_numeric(records, field)
        fused[field] = value
        fused["provenance"][field] = provenance

    for field in ["genres", "directors", "writers", "actors", "production_countries"]:
        value, provenance = union_list(records, field)
        fused[field] = value
        fused["provenance"][field] = provenance

    for field in ["budget", "revenue", "vote_average", "vote_count", "popularity"]:
        value, provenance = source_only(records, field, "tmdb")
        fused[field] = value
        fused["provenance"][field] = provenance

    for field in ["average_rating", "num_votes"]:
        value, provenance = source_only(records, field, "imdb")
        fused[field] = value
        fused["provenance"][field] = provenance

    value, provenance = source_only(records, "tmdb_id", "tmdb")
    fused["tmdb_id"] = value
    fused["provenance"]["tmdb_id"] = provenance
    value, provenance = source_only(records, "wikidata_id", "wikidata")
    fused["wikidata_id"] = value
    fused["provenance"]["wikidata_id"] = provenance
    return fused


def write_json(path: Path, rows: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    fields = [
        "cluster_id",
        "imdb_id",
        "tmdb_id",
        "wikidata_id",
        "sources",
        "source_count",
        "title",
        "original_title",
        "year",
        "release_date",
        "runtime_minutes",
        "genres",
        "directors",
        "writers",
        "actors",
        "production_countries",
        "average_rating",
        "num_votes",
        "vote_average",
        "vote_count",
        "budget",
        "revenue",
        "popularity",
        "overview",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            csv_row = {}
            for field in fields:
                value = row.get(field, "")
                csv_row[field] = "|".join(value) if isinstance(value, list) else clean(value)
            writer.writerow(csv_row)


def add_text(parent: ET.Element, name: str, value: Any) -> None:
    value = clean(value)
    if not value:
        return
    child = ET.SubElement(parent, name)
    child.text = value


def add_list(parent: ET.Element, name: str, values: list[str], item_name: str) -> None:
    if not values:
        return
    container = ET.SubElement(parent, name)
    for value in values:
        child = ET.SubElement(container, item_name)
        child.text = value


def write_xml(path: Path, rows: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    root = ET.Element("movies", {"source": "fusion"})
    for row in rows:
        movie = ET.SubElement(root, "movie")
        for field in [
            "cluster_id",
            "imdb_id",
            "tmdb_id",
            "wikidata_id",
            "sources",
            "source_count",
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
        ]:
            add_text(movie, field, row.get(field))
        add_list(movie, "genres", row.get("genres", []), "genre")
        add_list(movie, "directors", row.get("directors", []), "person")
        add_list(movie, "writers", row.get("writers", []), "person")
        add_list(movie, "actors", row.get("actors", []), "person")
        add_list(movie, "production_countries", row.get("production_countries", []), "country")
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def density(rows: list[dict[str, Any]]) -> dict[str, float]:
    tracked_fields = [
        "title",
        "year",
        "release_date",
        "runtime_minutes",
        "genres",
        "directors",
        "actors",
        "production_countries",
        "average_rating",
        "vote_average",
        "budget",
        "revenue",
        "overview",
    ]
    result = {}
    for field in tracked_fields:
        present = 0
        for row in rows:
            value = row.get(field)
            if isinstance(value, list):
                present += bool(value)
            else:
                present += bool(clean(value))
        result[field] = present / len(rows) if rows else 0.0
    return result


def write_report(path: Path, rows: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    source_counts = Counter(row.get("source_count") for row in rows)
    density_values = density(rows)
    lines = [
        "# Phase III - Fusion des donnees",
        "",
        f"- Entites fusionnees : {len(rows)}",
        f"- Entites issues d'une seule source : {source_counts.get('1', 0)}",
        f"- Clusters avec 2 sources : {source_counts.get('2', 0)}",
        f"- Clusters avec 3 sources : {source_counts.get('3', 0)}",
        f"- Entites enrichies par au moins une autre source : {source_counts.get('2', 0) + source_counts.get('3', 0)}",
        "",
        "## Strategies de fusion",
        "",
        "- Identifiants : conservation des identifiants IMDb, TMDb et Wikidata quand disponibles.",
        "- Champs textuels : priorite IMDb pour les titres, TMDb pour le resume.",
        "- Dates et annees : vote entre sources, puis priorite TMDb/IMDb/Wikidata en cas de conflit.",
        "- Duree : mediane des valeurs numeriques disponibles.",
        "- Listes : union des valeurs avec conservation de la provenance.",
        "- Budget, recettes, popularite : TMDb uniquement.",
        "",
        "## Densite apres fusion",
        "",
        "| Attribut | Densite |",
        "| --- | ---: |",
    ]
    for field, value in density_values.items():
        lines.append(f"| {field} | {value:.2%} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fuse movie records from identity clusters.")
    parser.add_argument("--sources-dir", type=Path, default=Path("data/sources"))
    parser.add_argument("--identity-dir", type=Path, default=Path("data/identity"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/fusion"))
    args = parser.parse_args()

    clusters_path = args.identity_dir / "clusters.json"
    if not clusters_path.exists():
        raise SystemExit(f"Missing {clusters_path}. Run scripts/resolve_identity.py first.")

    lookup = source_records(args.sources_dir)
    clusters = read_json(clusters_path, default=[]) or []
    fused_rows = [fuse_cluster(cluster, lookup) for cluster in clusters]
    fused_rows.sort(key=lambda row: row.get("imdb_id", ""))

    ensure_dir(args.output_dir)
    write_json(args.output_dir / "fused_movies.json", fused_rows)
    write_csv(args.output_dir / "fused_movies.csv", fused_rows)
    write_xml(args.output_dir / "fused_movies.xml", fused_rows)
    write_report(args.output_dir / "fusion_report.md", fused_rows)

    print(f"Wrote {args.output_dir / 'fused_movies.json'} with {len(fused_rows)} fused entities.")
    print(f"Wrote {args.output_dir / 'fused_movies.csv'}.")
    print(f"Wrote {args.output_dir / 'fused_movies.xml'}.")
    print(f"Wrote {args.output_dir / 'fusion_report.md'}.")


if __name__ == "__main__":
    main()
