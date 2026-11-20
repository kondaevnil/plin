import argparse
from pathlib import Path, PurePosixPath

from .common import read_json, stable_hash, write_jsonl
from .generate import source_blocks


def import_task(manifest, buggy_dir, clean_dir):
    provenance = manifest["annotation"]["provenance"]
    for key in ("dataset", "revision", "original_id", "source_url", "license"):
        if not isinstance(provenance.get(key), str) or not provenance[key].strip():
            raise ValueError(f"Missing provenance field {key}")
    files = manifest["files"]
    evidence = manifest["b_block_id"]
    if len(files) != len(set(files)) or not {manifest["a_block_id"], evidence} <= set(files):
        raise ValueError("Files must be unique and include both evidence blocks")
    for name in files:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or path.as_posix() != name or path.suffix != ".py":
            raise ValueError(f"Invalid source path: {name}")
    sources = {}
    for label, directory in (("buggy", buggy_dir), ("clean", clean_dir)):
        root = Path(directory).resolve()
        sources[label] = {}
        for name in sorted(files):
            path = (root / name).resolve()
            if not path.is_relative_to(root):
                raise ValueError(f"Source path escapes checkout: {name}")
            sources[label][name] = path.read_text(encoding="utf-8")
    changed = {name for name in files if sources["buggy"][name] != sources["clean"][name]}
    if changed != {evidence}:
        raise ValueError("The imported repair must change only evidence block B")
    task = {key: value for key, value in manifest.items() if key != "files"}
    return {
        **task,
        "sources": sources,
        "blocks": source_blocks(sources),
        "source_revision": stable_hash(sources),
        "dataset_version": provenance["revision"],
    }


def main():
    parser = argparse.ArgumentParser(description="Import complete Python files from two pinned source checkouts.")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--buggy-dir", required=True)
    parser.add_argument("--clean-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write_jsonl(args.output, [import_task(read_json(args.manifest), args.buggy_dir, args.clean_dir)])


if __name__ == "__main__":
    main()
