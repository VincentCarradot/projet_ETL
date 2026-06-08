from __future__ import annotations

import argparse
import csv
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from common import clean, read_json, write_json


TMDB_BASE_URL = "https://api.themoviedb.org/3"


def build_url(path: str, api_key: str | None, params: dict[str, Any] | None = None) -> str:
    params = dict(params or {})
    if api_key:
        params["api_key"] = api_key
    query = urllib.parse.urlencode(params)
    return f"{TMDB_BASE_URL}{path}?{query}" if query else f"{TMDB_BASE_URL}{path}"


def request_json(url: str, bearer_token: str | None, retries: int = 4) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    if bearer_token:
        headers["Authorization"] = f"Bearer {bearer_token}"
    request = urllib.request.Request(url, headers=headers)

    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                import json

                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(2 + attempt * 2)
                continue
            if 500 <= exc.code < 600 and attempt < retries - 1:
                time.sleep(1 + attempt)
                continue
            raise
    raise RuntimeError(f"Failed after {retries} retries: {url}")


def compact_movie(imdb_id: str, find_payload: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
    credits = detail.get("credits") or {}
    crew = credits.get("crew") or []
    cast = credits.get("cast") or []
    directors = [person.get("name") for person in crew if person.get("job") == "Director" and person.get("name")]
    actors = [person.get("name") for person in sorted(cast, key=lambda item: item.get("order", 999))[:10] if person.get("name")]

    return {
        "source_id": f"tmdb:{detail.get('id')}",
        "imdb_id": imdb_id,
        "tmdb_id": detail.get("id"),
        "title": clean(detail.get("title") or detail.get("name")),
        "original_title": clean(detail.get("original_title") or detail.get("original_name")),
        "release_date": clean(detail.get("release_date")),
        "year": clean(detail.get("release_date"))[:4],
        "runtime_minutes": detail.get("runtime"),
        "genres": [genre.get("name") for genre in detail.get("genres", []) if genre.get("name")],
        "budget": detail.get("budget"),
        "revenue": detail.get("revenue"),
        "vote_average": detail.get("vote_average"),
        "vote_count": detail.get("vote_count"),
        "popularity": detail.get("popularity"),
        "overview": clean(detail.get("overview")),
        "production_countries": [country.get("name") for country in detail.get("production_countries", []) if country.get("name")],
        "directors": directors,
        "actors": actors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch TMDb data from IMDb ids.")
    parser.add_argument("--input", type=Path, default=Path("data/sources/source_imdb.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/sources/source_tmdb.json"))
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--sleep", type=float, default=0.25)
    parser.add_argument("--language", default="fr-FR")
    args = parser.parse_args()

    api_key = os.environ.get("TMDB_API_KEY")
    bearer_token = os.environ.get("TMDB_BEARER_TOKEN")
    if not api_key and not bearer_token:
        raise SystemExit("Missing TMDb credentials. Set TMDB_API_KEY or TMDB_BEARER_TOKEN.")
    if not args.input.exists():
        raise SystemExit(f"Missing {args.input}. Run scripts/build_imdb_source.py first.")

    existing = read_json(args.output, default=[])
    results: list[dict[str, Any]] = list(existing or [])
    seen = {clean(item.get("imdb_id")) for item in results}

    with args.input.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    selected = [row for row in rows if clean(row.get("imdb_id")) and clean(row.get("imdb_id")) not in seen]
    if args.limit:
        selected = selected[: max(0, args.limit - len(results))]

    for index, row in enumerate(selected, start=1):
        imdb_id = clean(row.get("imdb_id"))
        print(f"[{index}/{len(selected)}] Fetching TMDb for {imdb_id}")

        find_url = build_url(
            f"/find/{urllib.parse.quote(imdb_id)}",
            api_key,
            {"external_source": "imdb_id", "language": args.language},
        )
        find_payload = request_json(find_url, bearer_token)
        movie_results = find_payload.get("movie_results") or []
        if not movie_results:
            continue

        tmdb_id = movie_results[0].get("id")
        detail_url = build_url(
            f"/movie/{tmdb_id}",
            api_key,
            {"append_to_response": "credits", "language": args.language},
        )
        detail = request_json(detail_url, bearer_token)
        results.append(compact_movie(imdb_id, find_payload, detail))
        write_json(args.output, results)
        time.sleep(args.sleep)

    print(f"Wrote {args.output} with {len(results)} records.")


if __name__ == "__main__":
    main()
