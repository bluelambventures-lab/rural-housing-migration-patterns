"""
Blue Lamb Ventures | Technology • Capital • Community
One command to rebuild everything: pull public data, build the county panel,
and render the interactive map.

    python run_pipeline.py              # full pull + build (uses cached raw files)
    python run_pipeline.py --refresh    # delete the raw cache first, re-download all
    python run_pipeline.py --no-extract # rebuild panel + map from data/processed only
"""
import shutil
import sys

from etl import build_panel
from etl.config import RAW
from viz import build_map

if __name__ == "__main__":
    if "--refresh" in sys.argv and RAW.exists():
        shutil.rmtree(RAW)
    build_panel.build(run_extracts="--no-extract" not in sys.argv)
    build_map.build()
