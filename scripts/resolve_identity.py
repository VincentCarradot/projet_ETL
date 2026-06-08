from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable

from common import clean, ensure_dir, parse_int, read_json, split_pipe


SOURCE_PAIRS = [("imdb", "tmdb"), ("imdb", "wikidata"), ("tmdb", "wikidata")]


@dataclass(frozen=True)
class MovieRecord:
    source: str
    source_id: str
    imdb_id: str
    title: str
    original_title: str
    year: int | None
    runtime_minutes: int | None
    directors: tuple[str, ...]
    actors: tuple[str, ...]


def normalize_text(value: str) -> str:
    value = clean(value).lower()
    kept = []
    for char in value:
        if char.isalnum():
            kept.append(char)
        elif char.isspace() or char in {"-", "_", ":", "'", "."}:
            kept.append(" ")
    return " ".join("".join(kept).split())


def as_list(value: Any) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(clean(item) for item in value if clean(item))
    return tuple(split_pipe(value))


def read_imdb(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def to_record(source: str, row: dict[str, Any]) -> MovieRecord:
    return MovieRecord(
        source=source,
        source_id=clean(row.get("source_id")),
        imdb_id=clean(row.get("imdb_id")),
        title=clean(row.get("title")),
        original_title=clean(row.get("original_title")),
        year=parse_int(row.get("year")),
        runtime_minutes=parse_int(row.get("runtime_minutes")),
        directors=as_list(row.get("directors")),
        actors=as_list(row.get("actors")),
    )


def load_records(sources_dir: Path) -> dict[str, list[MovieRecord]]:
    return {
        "imdb": [to_record("imdb", row) for row in read_imdb(sources_dir / "source_imdb.csv")],
        "tmdb": [to_record("tmdb", row) for row in (read_json(sources_dir / "source_tmdb.json", default=[]) or [])],
        "wikidata": [to_record("wikidata", row) for row in (read_json(sources_dir / "source_wikidata.json", default=[]) or [])],
    }


def by_imdb(records: Iterable[MovieRecord]) -> dict[str, MovieRecord]:
    return {record.imdb_id: record for record in records if record.imdb_id}


def title_similarity(left: MovieRecord, right: MovieRecord) -> float:
    left_titles = [normalize_text(left.title), normalize_text(left.original_title)]
    right_titles = [normalize_text(right.title), normalize_text(right.original_title)]
    left_titles = [title for title in left_titles if title]
    right_titles = [title for title in right_titles if title]
    if not left_titles or not right_titles:
        return 0.0
    return max(SequenceMatcher(None, a, b).ratio() for a in left_titles for b in right_titles)


def jaccard(left: Iterable[str], right: Iterable[str]) -> float:
    left_set = {normalize_text(item) for item in left if normalize_text(item)}
    right_set = {normalize_text(item) for item in right if normalize_text(item)}
    if not left_set or not right_set:
        return 0.0
    return len(left_set & right_set) / len(left_set | right_set)


def year_score(left: MovieRecord, right: MovieRecord) -> float:
    if left.year is None or right.year is None:
        return 0.0
    delta = abs(left.year - right.year)
    if delta == 0:
        return 1.0
    if delta == 1:
        return 0.7
    return 0.0


def runtime_score(left: MovieRecord, right: MovieRecord) -> float:
    if left.runtime_minutes is None or right.runtime_minutes is None:
        return 0.0
    delta = abs(left.runtime_minutes - right.runtime_minutes)
    if delta <= 5:
        return 1.0
    if delta <= 10:
        return 0.7
    if delta <= 20:
        return 0.4
    return 0.0


def rich_score(left: MovieRecord, right: MovieRecord) -> float:
    return (
        title_similarity(left, right) * 0.55
        + year_score(left, right) * 0.15
        + runtime_score(left, right) * 0.10
        + jaccard(left.directors, right.directors) * 0.10
        + jaccard(left.actors, right.actors) * 0.10
    )


def matcher_decisions(left: MovieRecord, right: MovieRecord) -> dict[str, bool]:
    title_sim = title_similarity(left, right)
    year_delta = None if left.year is None or right.year is None else abs(left.year - right.year)
    runtime_delta = (
        None
        if left.runtime_minutes is None or right.runtime_minutes is None
        else abs(left.runtime_minutes - right.runtime_minutes)
    )
    return {
        "exact_imdb": bool(left.imdb_id and left.imdb_id == right.imdb_id),
        "title_year": title_sim >= 0.92 and year_delta == 0,
        "title_year_runtime": title_sim >= 0.88 and (year_delta is not None and year_delta <= 1) and (runtime_delta is not None and runtime_delta <= 10),
        "rich_similarity": rich_score(left, right) >= 0.82,
    }


def pair_features(source_a: str, left: MovieRecord, source_b: str, right: MovieRecord, is_match: bool) -> dict[str, Any]:
    decisions = matcher_decisions(left, right)
    year_delta = "" if left.year is None or right.year is None else abs(left.year - right.year)
    runtime_delta = "" if left.runtime_minutes is None or right.runtime_minutes is None else abs(left.runtime_minutes - right.runtime_minutes)
    return {
        "source_a": source_a,
        "id_a": left.source_id,
        "source_b": source_b,
        "id_b": right.source_id,
        "imdb_id_a": left.imdb_id,
        "imdb_id_b": right.imdb_id,
        "gold_match": str(is_match).lower(),
        "title_similarity": f"{title_similarity(left, right):.4f}",
        "year_delta": year_delta,
        "runtime_delta": runtime_delta,
        "director_jaccard": f"{jaccard(left.directors, right.directors):.4f}",
        "actor_jaccard": f"{jaccard(left.actors, right.actors):.4f}",
        "rich_score": f"{rich_score(left, right):.4f}",
        **{name: str(value).lower() for name, value in decisions.items()},
    }


def build_evaluation_pairs(records: dict[str, list[MovieRecord]], negatives_per_positive: float, seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    for source_a, source_b in SOURCE_PAIRS:
        left_by_imdb = by_imdb(records[source_a])
        right_by_imdb = by_imdb(records[source_b])
        common_ids = sorted(set(left_by_imdb) & set(right_by_imdb))
        right_by_year: dict[int, list[MovieRecord]] = defaultdict(list)
        for record in records[source_b]:
            if record.year is not None:
                right_by_year[record.year].append(record)

        for imdb_id in common_ids:
            rows.append(pair_features(source_a, left_by_imdb[imdb_id], source_b, right_by_imdb[imdb_id], True))

        negative_target = int(len(common_ids) * negatives_per_positive)
        source_left = list(left_by_imdb.values())
        attempts = 0
        seen_negatives: set[tuple[str, str, str, str]] = set()
        while len(seen_negatives) < negative_target and attempts < negative_target * 30 + 100:
            attempts += 1
            left = rng.choice(source_left) if source_left else None
            if left is None:
                break
            candidates = right_by_year.get(left.year or -1) or list(right_by_imdb.values())
            if not candidates:
                break
            right = rng.choice(candidates)
            if left.imdb_id == right.imdb_id:
                continue
            key = (source_a, left.source_id, source_b, right.source_id)
            if key in seen_negatives:
                continue
            seen_negatives.add(key)
            rows.append(pair_features(source_a, left, source_b, right, False))

    return rows


def evaluate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matcher_names = ["exact_imdb", "title_year", "title_year_runtime", "rich_similarity"]
    total_candidate_pairs = len(rows)
    results: list[dict[str, Any]] = []
    for matcher in matcher_names:
        tp = fp = fn = tn = 0
        predicted_matches = 0
        for row in rows:
            gold = row["gold_match"] == "true"
            predicted = row[matcher] == "true"
            if predicted:
                predicted_matches += 1
            if predicted and gold:
                tp += 1
            elif predicted and not gold:
                fp += 1
            elif not predicted and gold:
                fn += 1
            else:
                tn += 1
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        reduction_rate = 1 - (predicted_matches / total_candidate_pairs) if total_candidate_pairs else 0.0
        results.append(
            {
                "matcher": matcher,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "tn": tn,
                "precision": f"{precision:.4f}",
                "recall": f"{recall:.4f}",
                "f1": f"{f1:.4f}",
                "reduction_rate": f"{reduction_rate:.4f}",
            }
        )
    return results


def build_clusters(records: dict[str, list[MovieRecord]]) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, list[MovieRecord]]] = defaultdict(lambda: defaultdict(list))
    for source, source_records in records.items():
        for record in source_records:
            if record.imdb_id:
                by_id[record.imdb_id][source].append(record)

    clusters: list[dict[str, Any]] = []
    for imdb_id, grouped in sorted(by_id.items()):
        members = []
        for source in sorted(grouped):
            for record in grouped[source]:
                members.append({"source": source, "source_id": record.source_id, "title": record.title})
        clusters.append({"cluster_id": f"movie:{imdb_id}", "imdb_id": imdb_id, "members": members})
    return clusters


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, evaluation: list[dict[str, Any]], rows: list[dict[str, Any]], clusters: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    positives = sum(1 for row in rows if row["gold_match"] == "true")
    negatives = len(rows) - positives
    multi_source_clusters = sum(
        1 for cluster in clusters if len({member["source"] for member in cluster.get("members", [])}) >= 2
    )
    lines = [
        "# Phase II - Resolution d'identite",
        "",
        "La verite terrain utilisee ici est une verite terrain argent (`silver standard`) fondee sur l'identifiant IMDb commun aux trois sources.",
        "Elle sert a evaluer plusieurs strategies de matching avant d'utiliser la cle IMDb comme strategie principale de clustering.",
        "",
        f"- Paires candidates evaluees : {len(rows)}",
        f"- Paires positives : {positives}",
        f"- Paires negatives echantillonnees : {negatives}",
        f"- Clusters produits au total : {len(clusters)}",
        f"- Clusters multi-sources : {multi_source_clusters}",
        "",
        "## Resultats",
        "",
        "| Matcher | TP | FP | FN | TN | Precision | Recall | F1 | Taux de reduction |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in evaluation:
        lines.append(
            f"| {row['matcher']} | {row['tp']} | {row['fp']} | {row['fn']} | {row['tn']} | "
            f"{row['precision']} | {row['recall']} | {row['f1']} | {row['reduction_rate']} |"
        )
    lines.extend(
        [
            "",
            "## Strategie retenue",
            "",
            "La strategie retenue pour la fusion est `exact_imdb`, car les trois jeux de donnees exposent directement l'identifiant IMDb.",
            "Les matchers bases sur le titre, l'annee, la duree et les personnes sont conserves comme alternatives experimentales et comme controles qualite.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate identity resolution pairs, metrics and clusters.")
    parser.add_argument("--sources-dir", type=Path, default=Path("data/sources"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/identity"))
    parser.add_argument("--negatives-per-positive", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    records = load_records(args.sources_dir)
    rows = build_evaluation_pairs(records, args.negatives_per_positive, args.seed)
    evaluation = evaluate(rows)
    clusters = build_clusters(records)

    ensure_dir(args.output_dir)
    write_csv(args.output_dir / "candidate_pairs.csv", rows)
    write_csv(args.output_dir / "evaluation.csv", evaluation)
    with (args.output_dir / "clusters.json").open("w", encoding="utf-8") as handle:
        json.dump(clusters, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    write_report(args.output_dir / "identity_report.md", evaluation, rows, clusters)

    print(f"Wrote {args.output_dir / 'candidate_pairs.csv'} with {len(rows)} pairs.")
    print(f"Wrote {args.output_dir / 'evaluation.csv'} with {len(evaluation)} matcher results.")
    print(f"Wrote {args.output_dir / 'clusters.json'} with {len(clusters)} clusters.")
    print(f"Wrote {args.output_dir / 'identity_report.md'}.")


if __name__ == "__main__":
    main()
