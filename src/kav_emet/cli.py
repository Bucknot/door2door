"""CLI entrypoint for Door2Door (kav_emet)."""
from __future__ import annotations

import argparse
import sys

import uvicorn

from kav_emet.config import GTFS_ZIP_PATH
from kav_emet.db import init_db
from kav_emet.gtfs import download_gtfs_zip, index_gtfs_zip


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="door2door", description="Door2Door — Empirical Israeli Transit & Car Analytics")
    sub = parser.add_subparsers(dest="cmd")

    serve_p = sub.add_parser("serve", help="Start the local web server (default)")
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8038)
    serve_p.add_argument("--reload", action="store_true")

    gtfs_p = sub.add_parser("index-gtfs", help="Download (optional) and index MOT GTFS into SQLite")
    gtfs_p.add_argument("--skip-download", action="store_true", help="Index existing data/gtfs.zip without re-downloading")

    args = parser.parse_args(argv)
    init_db()

    if args.cmd == "index-gtfs":
        def cb(msg: str, pct: float) -> None:
            print(f"[{int(pct * 100):3d}%] {msg}", flush=True)

        if not args.skip_download or not GTFS_ZIP_PATH.exists():
            download_gtfs_zip(progress_cb=cb)
        stats = index_gtfs_zip(progress_cb=cb)
        print(f"Indexed GTFS successfully: {stats}")
        return

    host = getattr(args, "host", "127.0.0.1")
    port = getattr(args, "port", 8038)
    reload_flag = getattr(args, "reload", False)
    print(f"Starting Door2Door on http://{host}:{port}")
    uvicorn.run("kav_emet.api:app", host=host, port=port, reload=reload_flag)


if __name__ == "__main__":
    main(sys.argv[1:])
