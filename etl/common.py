"""Shared helpers: cached downloads and small utilities."""
from __future__ import annotations

import logging
import time
from pathlib import Path

import requests

from etl.config import RAW

log = logging.getLogger("blv.etl")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# A plain, generic client name. Some agencies (BLS, IRS) reject the default
# python-requests user agent.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; blv-open-data-etl/1.0)"}


def fetch(url: str, dest: Path | str | None = None, refresh: bool = False,
          retries: int = 4, timeout: int = 180) -> Path:
    """Download `url` into data/raw (once) and return the local path.

    Files are cached so the pipeline can be re-run offline; pass refresh=True
    (or delete data/raw) to force a fresh pull.
    """
    dest = Path(dest) if dest else RAW / url.split("?")[0].rsplit("/", 1)[-1]
    if not dest.is_absolute():
        dest = RAW / dest
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, retries + 1):
        try:
            log.info("GET %s", url)
            with requests.get(url, headers=HEADERS, stream=True, timeout=timeout) as r:
                r.raise_for_status()
                tmp = dest.with_suffix(dest.suffix + ".part")
                with open(tmp, "wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
                tmp.rename(dest)
            return dest
        except requests.RequestException as exc:
            if attempt == retries:
                raise
            wait = 2 ** attempt
            log.warning("%s (attempt %d/%d); retrying in %ds", exc, attempt, retries, wait)
            time.sleep(wait)
    return dest


def fips5(state, county) -> str:
    return f"{int(state):02d}{int(county):03d}"
