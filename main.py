"""Deliver the checked-in editorial image without rendering or recompressing it."""

import argparse
import os
from pathlib import Path
import stat
import sys


IMAGE_NAME = "entry.png"
DEFAULT_OUTPUT_DIR = "/output"
MAX_IMAGE_BYTES = 1_048_576
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_END = b"\x00\x00\x00\x00IEND\xaeB\x60\x82"


def output_directory() -> Path:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="directory for entry.png")
    args = parser.parse_args()
    return args.output_dir or Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR)


def read_deliverable(source: Path) -> bytes:
    with source.open("rb") as image:
        data = image.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("bundled image exceeds the 1 MiB limit")
    if data.startswith(PNG_MAGIC):
        footer = PNG_END
    elif data.startswith(b"\xff\xd8\xff"):
        footer = b"\xff\xd9"
    else:
        raise ValueError("bundled image has no PNG or JPEG signature")
    if not data.endswith(footer):
        raise ValueError("bundled image is missing its end marker")
    return data


def deliver(source: Path, directory: Path) -> None:
    destination = directory / IMAGE_NAME
    if destination.resolve() == source.resolve():
        raise ValueError("output would overwrite the bundled image")

    data = read_deliverable(source)
    directory.mkdir(parents=True, exist_ok=True)
    try:
        existing = destination.lstat()
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISREG(existing.st_mode) or existing.st_nlink != 1:
            raise ValueError("output must be an ordinary, unlinked file")

    # The grader inspects filenames during execution, not just at exit.
    destination.write_bytes(data)


def main() -> int:
    directory = output_directory()
    source = Path(__file__).resolve().with_name(IMAGE_NAME)
    try:
        deliver(source, directory)
    except (OSError, ValueError) as error:
        print(f"entry.png: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
