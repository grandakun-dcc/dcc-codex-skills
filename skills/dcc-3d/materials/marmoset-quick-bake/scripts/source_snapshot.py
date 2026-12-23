"""Create and verify immutable input evidence for a Toolbag bake.

Only the caller-owned work directory is written. The original FBX is read-only.
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare(source, work_dir):
    source = Path(source).resolve(strict=True)
    work_dir = Path(work_dir).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() != ".fbx":
        raise ValueError("Source must be an existing FBX file.")
    if not work_dir.is_dir():
        raise ValueError("Work directory must already exist.")
    manifest = work_dir / "source.json"
    if manifest.exists():
        raise ValueError("Use a new task-owned work directory; source.json already exists.")

    before = source.stat()
    data = source.read_bytes()
    after = source.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size, after.st_mtime_ns, after.st_ino
    ):
        raise RuntimeError("Source changed while it was read. Prepare a fresh snapshot.")
    if not data:
        raise ValueError("Source FBX is empty.")
    digest = hashlib.sha256(data).hexdigest()
    snapshot = work_dir / f"{source.stem}_{digest[:16]}{source.suffix}"
    created = False
    manifest_created = False
    try:
        with snapshot.open("xb") as stream:
            created = True
            stream.write(data)
        if checksum(snapshot) != digest or checksum(source) != digest:
            raise RuntimeError("Source changed during snapshot creation.")
        record = {
            "schema_version": 1,
            "source": str(source),
            "source_stem": source.stem,
            "source_bytes": len(data),
            "source_modified": datetime.fromtimestamp(
                after.st_mtime_ns / 1_000_000_000
            ).astimezone().isoformat(),
            "sha256": digest,
            "snapshot": str(snapshot),
            "manifest": str(manifest),
        }
        with manifest.open("x", encoding="utf-8") as stream:
            manifest_created = True
            json.dump(record, stream, ensure_ascii=False, indent=2)
    except Exception:
        if manifest_created:
            manifest.unlink(missing_ok=True)
        if created:
            snapshot.unlink(missing_ok=True)
        raise
    return {"status": "prepared", **record}


def verify(manifest):
    manifest = Path(manifest).resolve(strict=True)
    record = json.loads(manifest.read_text(encoding="utf-8"))
    if record.get("schema_version") != 1:
        raise ValueError("Unsupported source manifest version.")
    expected = record["sha256"]
    for key in ("source", "snapshot"):
        path = Path(record[key]).resolve(strict=True)
        if path.stat().st_size != record["source_bytes"] or checksum(path) != expected:
            raise RuntimeError(f"{key} changed. Discard this bake and import a new snapshot.")
    return {
        "status": "verified",
        "source": record["source"],
        "source_modified": record["source_modified"],
        "source_bytes": record["source_bytes"],
        "sha256": expected,
        "snapshot": record["snapshot"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("prepare", help="Copy the current FBX to a hash-named snapshot.")
    create.add_argument("--source", required=True)
    create.add_argument("--work-dir", required=True)
    check = commands.add_parser("verify", help="Reject changed source or snapshot bytes.")
    check.add_argument("--manifest", required=True)
    args = parser.parse_args()
    try:
        result = (
            prepare(args.source, args.work_dir)
            if args.command == "prepare"
            else verify(args.manifest)
        )
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print(json.dumps({"status": "error", "message": str(error)}, ensure_ascii=False),
              file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
