# -*- coding: utf-8 -*-
"""Create a deterministic Windows distribution ZIP."""
from __future__ import annotations

import argparse
import zipfile
from pathlib import Path


def create_zip(source_dir: Path, output_file: Path) -> Path:
    source_dir = source_dir.resolve()
    output_file = output_file.resolve()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    if output_file.exists():
        output_file.unlink()
    with zipfile.ZipFile(output_file, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for item in sorted(source_dir.rglob("*")):
            if item.is_file():
                archive.write(item, Path(source_dir.name) / item.relative_to(source_dir))
    return output_file


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = create_zip(args.source, args.output)
    print(f"Created {result} ({result.stat().st_size / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
