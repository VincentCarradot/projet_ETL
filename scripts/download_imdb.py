from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

from common import ensure_dir


IMDB_BASE_URL = "https://datasets.imdbws.com"
IMDB_FILES = [
    "title.basics.tsv.gz",
    "title.ratings.tsv.gz",
    "title.crew.tsv.gz",
    "title.principals.tsv.gz",
    "name.basics.tsv.gz",
]


def download(url: str, target: Path) -> None:
    tmp = target.with_suffix(target.suffix + ".part")
    print(f"Downloading {url}")
    with urllib.request.urlopen(url, timeout=60) as response, tmp.open("wb") as handle:
        total = response.headers.get("Content-Length")
        total_bytes = int(total) if total else None
        downloaded = 0
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
            downloaded += len(chunk)
            if total_bytes:
                pct = downloaded * 100 / total_bytes
                print(f"\r  {downloaded / 1024 / 1024:.1f} MB / {total_bytes / 1024 / 1024:.1f} MB ({pct:.1f}%)", end="")
        print()
    tmp.replace(target)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download required IMDb datasets.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/imdb"))
    parser.add_argument("--force", action="store_true", help="Download again even if files already exist.")
    args = parser.parse_args()

    ensure_dir(args.raw_dir)
    for filename in IMDB_FILES:
        target = args.raw_dir / filename
        if target.exists() and not args.force:
            print(f"Skipping existing file: {target}")
            continue
        download(f"{IMDB_BASE_URL}/{filename}", target)


if __name__ == "__main__":
    main()

