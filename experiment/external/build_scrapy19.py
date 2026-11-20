"""Build an adapted structural-review quartet from the pinned Scrapy pair."""

import ast
from collections import defaultdict
import argparse
import platform
import http.cookiejar
import inspect
from pathlib import Path
import sysconfig
from urllib.request import urlopen

from experiment.external.check_scrapy19 import REVISIONS
from experiment.src.common import read_json, stable_hash, write_jsonl
from experiment.src.generate import source_blocks
from experiment.src.import_external import import_task
from experiment.src.serialize import reference_tokenizer, serialize_tasks


def build(output, include_controls=False):
    if platform.python_version() != "3.12.3":
        raise ValueError("Build contexts with Python 3.12.3 to pin the standard-library source")
    config = read_json("experiment/configs/smoke.json")
    encoder, _ = reference_tokenizer(config)
    caller = inspect.getsource(http.cookiejar.is_third_party)
    caller = caller.replace("    req_host = request_host(request)",
                            "    request = WrappedRequest(request)\n    req_host = request_host(request)", 1)
    caller = (
        "from http.cookiejar import request_host, domain_match, reach\n"
        "from adapter import WrappedRequest\n\n\n" + caller
    )
    line = next(i for i, value in enumerate(caller.splitlines(), 1) if "request.origin_req_host" in value)
    stdlib = Path(sysconfig.get_path("stdlib"))
    extras = {}
    origins = {}
    counts = defaultdict(int)
    tokens = 0
    for module in ("decimal", "textwrap", "functools", "statistics", "random", "string",
                   "calendar", "fractions", "itertools", "collections", "gzip", "csv", "heapq", "difflib", "shutil"):
        path = stdlib / f"{module}.py"
        if not path.is_file():
            continue
        source = path.read_text()
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, ast.FunctionDef) or node.decorator_list:
                continue
            text = ast.unparse(node) + "\n"
            size = len(encoder.encode(text, disallowed_special=()))
            if not 150 <= size <= 315 or counts[module] >= 5:
                continue
            name = f"library_{module}_{node.name.lstrip('_')}.py"
            if name in extras:
                continue
            extras[name] = text
            origins[name] = {"module": path.name, "lines": [node.lineno, node.end_lineno]}
            counts[module] += 1
            tokens += size + 20
            if tokens >= 7320:
                break
        if tokens >= 7320:
            break

    versions = {}
    for variant, revision in REVISIONS.items():
        url = f"https://raw.githubusercontent.com/scrapy/scrapy/{revision}/scrapy/http/cookies.py"
        with urlopen(url, timeout=30) as response:
            source = response.read().decode()
        node = next(node for node in ast.parse(source).body
                    if isinstance(node, ast.ClassDef) and node.name == "WrappedRequest")
        adapter = "from urllib.parse import urlparse\n\n\ndef urlparse_cached(request):\n    return urlparse(request.url)\n\n\n"
        adapter += ast.get_source_segment(source, node) + "\n"
        directory = output / ("clean" if variant == "fixed" else "buggy")
        directory.mkdir(parents=True, exist_ok=True)
        for name, text in {"caller.py": caller, "adapter.py": adapter, **extras}.items():
            (directory / name).write_text(text)
        versions[variant] = directory

    manifest = {
        "task_id": "scrapy19",
        "template_id": "scrapy19",
        "source_group": "BugsInPy/scrapy",
        "family": "missing_attribute",
        "category": "structural_logic",
        "split": "smoke",
        "a_block_id": "caller.py",
        "b_block_id": "adapter.py",
        "files": ["caller.py", "adapter.py", *extras],
        "annotation": {
            "defect_site": {"file": "caller.py", "symbol": "is_third_party", "lines": [line, line]},
            "evidence_site": {"file": "adapter.py", "symbol": "WrappedRequest", "lines": [8, 100]},
            "required_explanation": ["The caller reads origin_req_host", "The buggy WrappedRequest lacks that property"],
            "rule_id": "E1101",
            "reference_analyzer": "Pylint",
            "review_status": "pending",
            "provenance": {
                "dataset": "BugsInPy",
                "revision": "11c5f1eea954a42132cfd06bf257766a7963e0fd",
                "original_id": "scrapy/19",
                "source_url": "https://github.com/scrapy/scrapy",
                "license": "BSD-3-Clause (adapter); PSF-2.0 (Python caller and distractors)",
                "source_revisions": REVISIONS,
                "stdlib_version": sysconfig.get_python_version(),
                "distractor_origins": origins,
                "adaptations": ["Extracted http.cookiejar.is_third_party; bind the adapter explicitly before the unchanged attribute access",
                                "Extracted WrappedRequest with local URL parser stand-in",
                                "AST-normalized standalone functions from local CPython standard library"],
            },
        },
    }
    task = import_task(manifest, versions["buggy"], versions["fixed"])
    tasks = [task]
    if include_controls:
        templates = read_json("experiment/templates/smoke.json")
        controls = [next(row for row in templates if row["task_id"] == "call_001"),
                    read_json("experiment/templates/missing_argument.json")]
        for control in controls:
            sources = {label: {**files, **extras} for label, files in control["sources"].items()}
            control.update(sources=sources, blocks=source_blocks(sources), split="smoke",
                           source_revision=stable_hash(sources), dataset_version="research-smoke-v1")
            control["annotation"]["provenance"].update(
                distractor_origins=origins, stdlib_version=platform.python_version(),
                distractor_license="PSF-2.0", distractor_processing="AST-normalized functions")
            tasks.append(control)
    write_jsonl(output / "tasks.jsonl", tasks)
    write_jsonl(output / "rendered.jsonl", serialize_tasks(tasks, config))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--include-controls", action="store_true")
    args = parser.parse_args()
    build(args.output_dir, args.include_controls)
