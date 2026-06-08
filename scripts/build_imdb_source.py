from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

from common import clean, ensure_dir, join_pipe, open_text, parse_int


OUTPUT_FIELDS = [
    "source_id",
    "imdb_id",
    "title",
    "original_title",
    "year",
    "runtime_minutes",
    "genres",
    "average_rating",
    "num_votes",
    "directors",
    "writers",
    "actors",
]


def required_file(raw_dir: Path, filename: str) -> Path:
    path = raw_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run scripts/download_imdb.py first.")
    return path


def load_movies(raw_dir: Path, start_year: int, end_year: int, limit: int | None) -> dict[str, dict[str, str]]:
    path = required_file(raw_dir, "title.basics.tsv.gz")
    movies: dict[str, dict[str, str]] = {}
    with open_text(path) as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            year = parse_int(row.get("startYear"))
            if row.get("titleType") != "movie":
                continue
            if clean(row.get("isAdult")) != "0":
                continue
            if year is None or year < start_year or year > end_year:
                continue

            imdb_id = clean(row.get("tconst"))
            movies[imdb_id] = {
                "source_id": f"imdb:{imdb_id}",
                "imdb_id": imdb_id,
                "title": clean(row.get("primaryTitle")),
                "original_title": clean(row.get("originalTitle")),
                "year": str(year),
                "runtime_minutes": clean(row.get("runtimeMinutes")),
                "genres": clean(row.get("genres")).replace(",", "|"),
                "average_rating": "",
                "num_votes": "",
                "directors": "",
                "writers": "",
                "actors": "",
            }
            if limit and len(movies) >= limit:
                break
    return movies


def enrich_ratings(raw_dir: Path, movies: dict[str, dict[str, str]]) -> None:
    path = required_file(raw_dir, "title.ratings.tsv.gz")
    movie_ids = set(movies)
    with open_text(path) as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            imdb_id = clean(row.get("tconst"))
            if imdb_id in movie_ids:
                movies[imdb_id]["average_rating"] = clean(row.get("averageRating"))
                movies[imdb_id]["num_votes"] = clean(row.get("numVotes"))


def collect_crew_ids(raw_dir: Path, movies: dict[str, dict[str, str]]) -> set[str]:
    path = required_file(raw_dir, "title.crew.tsv.gz")
    movie_ids = set(movies)
    name_ids: set[str] = set()
    with open_text(path) as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            imdb_id = clean(row.get("tconst"))
            if imdb_id not in movie_ids:
                continue
            directors = [item for item in clean(row.get("directors")).split(",") if item and item != "\\N"]
            writers = [item for item in clean(row.get("writers")).split(",") if item and item != "\\N"]
            movies[imdb_id]["_director_ids"] = join_pipe(directors)
            movies[imdb_id]["_writer_ids"] = join_pipe(writers)
            name_ids.update(directors)
            name_ids.update(writers)
    return name_ids


def collect_actor_ids(raw_dir: Path, movies: dict[str, dict[str, str]], max_actors: int) -> set[str]:
    path = required_file(raw_dir, "title.principals.tsv.gz")
    movie_ids = set(movies)
    actors_by_movie: dict[str, list[tuple[int, str]]] = defaultdict(list)
    name_ids: set[str] = set()
    with open_text(path) as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            imdb_id = clean(row.get("tconst"))
            if imdb_id not in movie_ids:
                continue
            if clean(row.get("category")) not in {"actor", "actress"}:
                continue
            nconst = clean(row.get("nconst"))
            ordering = parse_int(row.get("ordering")) or 999
            actors_by_movie[imdb_id].append((ordering, nconst))
            name_ids.add(nconst)

    for imdb_id, actors in actors_by_movie.items():
        actors = sorted(actors, key=lambda item: item[0])[:max_actors]
        movies[imdb_id]["_actor_ids"] = join_pipe(nconst for _, nconst in actors)
    return name_ids


def load_names(raw_dir: Path, wanted_ids: set[str]) -> dict[str, str]:
    path = required_file(raw_dir, "name.basics.tsv.gz")
    names: dict[str, str] = {}
    with open_text(path) as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            nconst = clean(row.get("nconst"))
            if nconst in wanted_ids:
                names[nconst] = clean(row.get("primaryName"))
    return names


def resolve_people(movies: dict[str, dict[str, str]], names: dict[str, str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for movie in movies.values():
        director_ids = [item for item in movie.pop("_director_ids", "").split("|") if item]
        writer_ids = [item for item in movie.pop("_writer_ids", "").split("|") if item]
        actor_ids = [item for item in movie.pop("_actor_ids", "").split("|") if item]
        movie["directors"] = join_pipe(names.get(item, item) for item in director_ids)
        movie["writers"] = join_pipe(names.get(item, item) for item in writer_ids)
        movie["actors"] = join_pipe(names.get(item, item) for item in actor_ids)
        rows.append(movie)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a clean IMDb movie source CSV.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/imdb"))
    parser.add_argument("--output", type=Path, default=Path("data/sources/source_imdb.csv"))
    parser.add_argument("--start-year", type=int, default=1980)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--limit", type=int, default=None, help="Limit kept movies for quick tests.")
    parser.add_argument("--max-actors", type=int, default=10)
    args = parser.parse_args()

    print("Loading and filtering IMDb title.basics...")
    movies = load_movies(args.raw_dir, args.start_year, args.end_year, args.limit)
    print(f"Kept {len(movies)} movies.")

    print("Adding ratings...")
    enrich_ratings(args.raw_dir, movies)

    print("Collecting crew and principal actor ids...")
    wanted_name_ids = collect_crew_ids(args.raw_dir, movies)
    wanted_name_ids.update(collect_actor_ids(args.raw_dir, movies, args.max_actors))

    print(f"Resolving {len(wanted_name_ids)} people names...")
    names = load_names(args.raw_dir, wanted_name_ids)
    rows = resolve_people(movies, names)

    ensure_dir(args.output.parent)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {args.output} with {len(rows)} rows.")


if __name__ == "__main__":
    main()

