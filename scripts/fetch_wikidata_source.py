from __future__ import annotations

import argparse
import csv
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from common import clean, read_json, write_json


SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"


def chunks(values: list[str], size: int):
    for index in range(0, len(values), size):
        yield values[index : index + size]


def sparql_query(imdb_ids: list[str]) -> str:
    values = " ".join(f'"{imdb_id}"' for imdb_id in imdb_ids)
    return f"""
SELECT ?film ?filmLabel ?imdbId ?publicationDate
       (GROUP_CONCAT(DISTINCT ?directorLabel; separator="|") AS ?directors)
       (GROUP_CONCAT(DISTINCT ?castLabel; separator="|") AS ?actors)
       (GROUP_CONCAT(DISTINCT ?genreLabel; separator="|") AS ?genres)
       (GROUP_CONCAT(DISTINCT ?countryLabel; separator="|") AS ?countries)
       (SAMPLE(?duration) AS ?durationMinutes)
WHERE {{
  VALUES ?imdbId {{ {values} }}
  ?film wdt:P345 ?imdbId.
  OPTIONAL {{ ?film wdt:P577 ?publicationDate. }}
  OPTIONAL {{ ?film wdt:P57 ?director. }}
  OPTIONAL {{ ?film wdt:P161 ?cast. }}
  OPTIONAL {{ ?film wdt:P136 ?genre. }}
  OPTIONAL {{ ?film wdt:P495 ?country. }}
  OPTIONAL {{ ?film wdt:P2047 ?duration. }}
  SERVICE wikibase:label {{
    bd:serviceParam wikibase:language "fr,en".
    ?film rdfs:label ?filmLabel.
    ?director rdfs:label ?directorLabel.
    ?cast rdfs:label ?castLabel.
    ?genre rdfs:label ?genreLabel.
    ?country rdfs:label ?countryLabel.
  }}
}}
GROUP BY ?film ?filmLabel ?imdbId ?publicationDate
"""


def request_sparql(query: str, retries: int = 4) -> dict[str, Any]:
    payload = urllib.parse.urlencode({"query": query, "format": "json"}).encode("utf-8")
    request = urllib.request.Request(
        SPARQL_ENDPOINT,
        data=payload,
        headers={
            "Accept": "application/sparql-results+json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "etl-movie-student-project/1.0",
        },
        method="POST",
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                import json

                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if retryable and attempt < retries - 1:
                time.sleep(2 + attempt * 2)
                continue
            raise
        except TimeoutError:
            if attempt < retries - 1:
                time.sleep(2 + attempt * 2)
                continue
            raise
    raise RuntimeError("SPARQL request failed after retries.")


def value(binding: dict[str, Any], key: str) -> str:
    return clean((binding.get(key) or {}).get("value"))


def compact_row(binding: dict[str, Any]) -> dict[str, Any]:
    publication_date = value(binding, "publicationDate")
    film_uri = value(binding, "film")
    wikidata_id = film_uri.rsplit("/", 1)[-1] if film_uri else ""
    return {
        "source_id": f"wikidata:{wikidata_id}",
        "wikidata_id": wikidata_id,
        "wikidata_uri": film_uri,
        "imdb_id": value(binding, "imdbId"),
        "title": value(binding, "filmLabel"),
        "release_date": publication_date[:10],
        "year": publication_date[:4],
        "runtime_minutes": value(binding, "durationMinutes"),
        "genres": [item for item in value(binding, "genres").split("|") if item],
        "production_countries": [item for item in value(binding, "countries").split("|") if item],
        "directors": [item for item in value(binding, "directors").split("|") if item],
        "actors": [item for item in value(binding, "actors").split("|") if item][:10],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Wikidata movie data using IMDb ids.")
    parser.add_argument("--input", type=Path, default=Path("data/sources/source_imdb.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/sources/source_wikidata.json"))
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--sleep", type=float, default=0.5)
    args = parser.parse_args()

    if not args.input.exists():
        raise SystemExit(f"Missing {args.input}. Run scripts/build_imdb_source.py first.")

    existing = read_json(args.output, default=[])
    results_by_imdb = {clean(item.get("imdb_id")): item for item in (existing or [])}

    with args.input.open("r", encoding="utf-8", newline="") as handle:
        imdb_ids = [clean(row.get("imdb_id")) for row in csv.DictReader(handle)]
    imdb_ids = [imdb_id for imdb_id in imdb_ids if imdb_id and imdb_id not in results_by_imdb]
    if args.limit:
        imdb_ids = imdb_ids[: max(0, args.limit - len(results_by_imdb))]

    for batch_index, batch in enumerate(chunks(imdb_ids, args.batch_size), start=1):
        print(f"Fetching Wikidata batch {batch_index} ({len(batch)} IMDb ids)")
        payload = request_sparql(sparql_query(batch))
        for binding in payload.get("results", {}).get("bindings", []):
            row = compact_row(binding)
            results_by_imdb[row["imdb_id"]] = row
        write_json(args.output, list(results_by_imdb.values()))
        time.sleep(args.sleep)

    print(f"Wrote {args.output} with {len(results_by_imdb)} records.")


if __name__ == "__main__":
    main()
