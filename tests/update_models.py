#!/usr/bin/env python3
"""Generate tinyasr/models.json from a pinned upstream revision.

Downloads every published model once. Run this only when reviewing a new
TINYASR_REV; the app itself downloads only the selected model.
"""

import argparse
import concurrent.futures
import gzip
import hashlib
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "https://github.com/dkaraush/tinyasr"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", help="full TinyASR commit SHA (default: read Dockerfile)")
    parser.add_argument("--output", type=Path, default=ROOT / "tinyasr/models.json")
    args = parser.parse_args()

    revision = args.revision
    if revision is None:
        dockerfile = (ROOT / "tinyasr/Dockerfile").read_text()
        revision = re.search(r"^ARG TINYASR_REV=([0-9a-f]{40})$", dockerfile, re.MULTILINE).group(1)
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        parser.error("--revision must be a full 40-character lowercase commit SHA")

    base = f"https://raw.githubusercontent.com/dkaraush/tinyasr/{revision}"
    with urllib.request.urlopen(
        f"https://api.github.com/repos/dkaraush/tinyasr/git/trees/{revision}?recursive=1",
        timeout=60,
    ) as response:
        tree = json.load(response)
    models = sorted(
        item["path"].removeprefix("models/").removesuffix(".tzf.gz")
        for item in tree["tree"]
        if item["path"].startswith("models/") and item["path"].endswith(".tzf.gz")
    )

    def fetch(model: str) -> tuple[str, dict[str, str | int]]:
        url = f"{base}/models/{model}.tzf.gz"
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=120) as response:
                    packed = response.read()
                unpacked = gzip.decompress(packed)
                return model, {
                    "archive_sha256": hashlib.sha256(packed).hexdigest(),
                    "sha256": hashlib.sha256(unpacked).hexdigest(),
                    "size": len(unpacked),
                }
            except Exception:
                if attempt == 2:
                    raise
        raise AssertionError("unreachable")

    result: dict[str, object] = {
        "revision": revision,
        "default": "pl-cs-sk",
        "models": {},
    }
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch, model): model for model in models}
        for future in concurrent.futures.as_completed(futures):
            model, hashes = future.result()
            result["models"][model] = hashes  # type: ignore[index]
            print(f"{model}: {hashes['size']} bytes")

    result["models"] = dict(sorted(result["models"].items()))  # type: ignore[union-attr]
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Wrote {args.output} with {len(models)} models")


if __name__ == "__main__":
    main()