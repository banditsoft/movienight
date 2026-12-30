"""Minimal CLI hook for exporting a Movie Night JSON backup.

Usage:
    python -m app.cli.backup > backup.json
    python -m app.cli.backup --output /path/to/backup.json
"""
import argparse
import os
from pathlib import Path
import sys

from sqlmodel import Session

from app.core.database import get_engine
from app.services.backup import export_backup_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description="Export a Movie Night JSON backup.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write backup JSON to this file path (mode 0600) instead of stdout.",
    )
    args = parser.parse_args()

    with Session(get_engine()) as session:
        data = export_backup_bytes(session)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
    else:
        sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
