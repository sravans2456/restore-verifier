"""Compare a restored directory with a trusted baseline manifest."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile


def snapshot(root):
    if root.is_symlink() or root.is_junction() or not root.is_dir():
        raise ValueError("expected a real directory")
    records = {}

    def fail(error):
        raise error

    for folder, dirs, files in os.walk(root, onerror=fail):
        for name in dirs + files:
            path = Path(folder, name)
            if path.is_symlink() or path.is_junction():
                raise ValueError(f"linked path: {path.relative_to(root)}")
        for name in files:
            path = Path(folder, name)
            if not path.is_file():
                raise ValueError(f"non-regular file: {path.relative_to(root)}")
            with path.open("rb") as stream:
                records[path.relative_to(root).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return records


def verify(expected, actual):
    return {
        "matched": sum(expected[path] == actual[path] for path in expected.keys() & actual.keys()),
        "missing": sorted(expected.keys() - actual.keys()),
        "unexpected": sorted(actual.keys() - expected.keys()),
        "changed": sorted(path for path in expected.keys() & actual.keys() if expected[path] != actual[path]),
    }


def demo():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        source, restored = root / "source", root / "restored"
        source.mkdir()
        restored.mkdir()
        for name, value in {"inventory.txt": "item A", "notes.txt": "version 1", "receipt.txt": "001"}.items():
            (source / name).write_text(value, encoding="utf-8")
        for name, value in {"inventory.txt": "item A", "notes.txt": "version 2", "extra.txt": "extra"}.items():
            (restored / name).write_text(value, encoding="utf-8")
        return verify(snapshot(source), snapshot(restored))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo")
    for subcommand in ("baseline", "verify"):
        command = commands.add_parser(subcommand)
        command.add_argument("directory", type=Path)
        command.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            print(json.dumps(demo(), indent=2))
            return 0
        if args.manifest.resolve().is_relative_to(args.directory.resolve()):
            raise ValueError("keep the manifest outside the directory being scanned")
        current = snapshot(args.directory)
        if args.command == "baseline":
            with args.manifest.open("x", encoding="utf-8") as stream:
                json.dump({"version": 1, "algorithm": "sha256", "files": current}, stream, indent=2, sort_keys=True)
            return 0
        payload = json.loads(args.manifest.read_text(encoding="utf-8"))
        if (not isinstance(payload, dict) or payload.get("version") != 1
                or payload.get("algorithm") != "sha256" or not isinstance(payload.get("files"), dict)
                or any(not isinstance(value, str) or len(value) != 64
                       or any(char not in "0123456789abcdef" for char in value)
                       for value in payload["files"].values())):
            raise ValueError("unsupported or invalid manifest")
        report = verify(payload["files"], current)
        print(json.dumps(report, indent=2))
        return int(any(report[key] for key in ("missing", "unexpected", "changed")))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
