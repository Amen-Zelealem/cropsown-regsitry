"""Reject added or grown Python files in extension source trees."""

import argparse
import json
import os
import subprocess
from pathlib import PurePosixPath


def git(*args):
    return subprocess.check_output(["git", *args])


def is_extension_python(path):
    parts = PurePosixPath(path).parts
    return (
        path.endswith(".py")
        and "src" in parts[1:-1]
        and not {"tests", "test", "ci"}.intersection(parts[:-1])
    )


def line_count(revision, path):
    content = git("show", f"{revision}:{path}")
    return content.count(b"\n") + bool(content and not content.endswith(b"\n"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()

    labels = json.loads(os.environ.get("PR_LABELS", "[]"))
    if any(label["name"] == "python-justified" for label in labels):
        print("Extension Python check waived by the python-justified label.")
        return 0

    base = git("merge-base", args.base, args.head).decode().strip()
    changes = git(
        "diff",
        "--name-status",
        "-z",
        "--no-renames",
        "--diff-filter=AMT",
        base,
        args.head,
        "--",
    ).split(b"\0")
    failed = False
    for status, raw_path in zip(changes[::2], changes[1::2]):
        path = os.fsdecode(raw_path)
        if not is_extension_python(path):
            continue
        added = status == b"A"
        before = 0 if added else line_count(base, path)
        after = line_count(args.head, path)
        if added or after > before:
            print(f"{path!r}: {before} -> {after} lines ({'added' if added else 'grown'})")
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
