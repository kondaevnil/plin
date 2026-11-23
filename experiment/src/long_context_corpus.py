"""Build the long-context background bank from checksum-pinned wheel sources."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import urllib.request
from zipfile import ZipFile

import tiktoken

from .common import read_json, write_json
from .serialize import format_block

PROJECTS = """sympy networkx pandas xarray matplotlib seaborn statsmodels scikit-learn bokeh dask distributed
ipython sphinx astropy openpyxl plotly altair pyvista gensim nltk spacy scikit-image pillow imageio reportlab
weasyprint pygments rich jinja2 django sqlalchemy numpy black isort pylint astroid mypy pytest hypothesis
coverage poetry setuptools httpx tornado botocore paramiko jsonschema cloudpickle pydantic pydantic-settings
sqlglot ibis-framework polars great-expectations sqlalchemy-utils pip celery kombu ruff-lsp jupyter-server
jupyterlab mypy-boto3-s3 moto faker twine aiosqlite pycryptodome mutagen click prompt-toolkit datadog
sentry-sdk torchmetrics lightning jax prefect ray apache-beam dvc conda-package-handling tabulate
python-dateutil markdown-it-py gitpython nbconvert nbformat beautifulsoup4 lxml trafilatura""".split()
EXCLUDED_PATH = {"test", "tests", "testing", "benchmarks", "examples", "conftest.py", "__main__.py", "vendor", "_vendor"}
UNSAFE_TEXT = re.compile(r"\b(?:sql injection|exploit|shellcode|malware|subprocess|eval|exec)\b", re.I)
MIN_TOKENS = 65500


def request(url, limit):
    with urllib.request.urlopen(url, timeout=45) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Download exceeded its cap")
    return data


def pinned_release(project):
    from urllib.parse import quote

    metadata = json.loads(request(f"https://pypi.org/pypi/{quote(project)}/json", 12_000_000))
    wheels = [asset for asset in metadata["urls"]
              if asset["filename"].endswith(".whl") and 100_000 < asset["size"] <= 32_000_000]
    if not wheels:
        raise ValueError("No suitable wheel")
    wheels.sort(key=lambda row: ("none-any.whl" not in row["filename"], row["size"], row["filename"]))
    wheel = wheels[0]
    if not wheel["url"].startswith("https://files.pythonhosted.org/"):
        raise ValueError("Unexpected wheel origin")
    info = metadata["info"]
    return {"project": project, "version": info["version"], "wheel_url": wheel["url"],
            "sha256": wheel["digests"]["sha256"], "license": info.get("license_expression") or
            [c for c in info["classifiers"] if "License :: OSI Approved" in c]}


def extract(release, encoder):
    wheel = request(release["wheel_url"], 32_000_000)
    if hashlib.sha256(wheel).hexdigest() != release["sha256"]:
        raise ValueError("Wheel hash mismatch")
    blocks = []
    with ZipFile(io.BytesIO(wheel)) as archive:
        for item in sorted(archive.infolist(), key=lambda row: row.filename):
            path = PurePosixPath(item.filename)
            if (path.is_absolute() or ".." in path.parts or path.suffix != ".py"
                    or any(segment.lower() in EXCLUDED_PATH or segment.startswith("test_") for segment in path.parts)
                    or not 1200 <= item.file_size <= 55000):
                continue
            text = archive.read(item).decode("utf-8-sig", errors="replace")
            if UNSAFE_TEXT.search(text):
                continue
            try:
                tree = ast.parse(text)
            except (ValueError, SyntaxError):
                continue
            if not any(isinstance(node, (ast.FunctionDef, ast.ClassDef)) for node in tree.body):
                continue
            source = ast.unparse(tree) + "\n"
            name = f"support/{path.as_posix()}"
            rendered = format_block({"file": name, "start_line": 1, "text": source})
            count = len(encoder.encode(rendered, disallowed_special=()))
            if 240 <= count <= 2400:
                blocks.append({"file": name, "text": source, "tokens": count})
    if sum(block["tokens"] for block in blocks) < MIN_TOKENS:
        raise ValueError("Insufficient eligible Python source")
    return {"release": release, "blocks": blocks}


def build_bank(output, projects=PROJECTS, pins=None):
    output.mkdir(parents=True, exist_ok=True)
    encoder = tiktoken.get_encoding("o200k_base")

    def build(project):
        path = output / f"{project}.json"
        if path.exists():
            row = read_json(path)
            if pins is not None and row["release"] != pins[project]:
                raise ValueError(f"Cached background pin differs for {project}")
            return {"project": project, "eligible_tokens": sum(b["tokens"] for b in row["blocks"])}
        try:
            release = pinned_release(project) if pins is None else pins[project]
            if release["project"] != project:
                raise ValueError("Background pin has a mismatched project name")
            result = extract(release, encoder)
        except (ValueError, OSError, KeyError) as error:
            return {"project": project, "excluded": str(error)}
        write_json(path, result)
        print(project, len(result["blocks"]), flush=True)
        return {"project": project, "eligible_tokens": sum(b["tokens"] for b in result["blocks"])}

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(pool.map(build, projects))
    write_json(output / "selection.json", statuses)
    print(json.dumps({"eligible": sum("eligible_tokens" in row for row in statuses),
                      "excluded": sum("excluded" in row for row in statuses)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pins", type=Path, help="Reuse the exact releases from published provenance")
    parser.add_argument("projects", nargs="*")
    args = parser.parse_args()
    pins = read_json(args.pins)["wheel_pins"] if args.pins else None
    build_bank(args.output, args.projects or (sorted(pins) if pins is not None else PROJECTS), pins)


if __name__ == "__main__":
    main()
