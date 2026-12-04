from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from ..common import stable_hash
from .planning import git, prepare_corpus

PIN = "4.0.4"


def reproduce(repo, manifest, sources, reference):
    if version("pylint") != PIN or reference["corpus_hash"] != stable_hash(manifest):
        raise ValueError("Reference reproduction requires the frozen corpus and Pylint " + PIN)
    spec = manifest["snapshot"]
    reproduced_manifest, reproduced_sources = prepare_corpus(repo, spec)
    if reproduced_manifest != manifest or reproduced_sources != sources:
        raise ValueError("Source bytes do not match the specified Git revision")
    rules = sorted({bug["rule_id"] for bug in reference["bugs"]})
    if not rules or not all(re.fullmatch(r"[A-Z][0-9]{4}", rule) for rule in rules):
        raise ValueError("Expected Pylint rule codes")
    argv = ["-m", "pylint", "--rcfile=", "--persistent=no", "--disable=all",
            "--enable=" + ",".join(rules), "--output-format=json", "--score=no"]

    def inspect(tree):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for path, source in tree.items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.encode("utf-8"))
            env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(root), *(str(root / item) for item in spec["roots"])])}
            files = sorted(tree)
            result = subprocess.run([sys.executable, *argv, *files], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=180)
            if result.returncode & (1 | 32):
                raise RuntimeError(f"Pylint invocation failed ({result.returncode}): {result.stderr}")
            return {"source_hash": stable_hash(tree), "files": files, "returncode": result.returncode,
                    "stderr": result.stderr, "findings": json.loads(result.stdout)}

    before = inspect(sources)
    repairs = {}
    for bug in reference["bugs"]:
        commit = bug["fix_commit"]
        if commit not in repairs:
            if git(repo, "merge-base", spec["commit"], commit).decode().strip() != spec["commit"]:
                raise ValueError(f"Fix {commit} does not descend from the snapshot")
            _, fixed = prepare_corpus(repo, {**spec, "commit": commit})
            repairs[commit] = inspect(fixed)
    return {"analyzer": "Pylint", "version": PIN, "corpus_hash": stable_hash(manifest),
            "python": platform.python_version(),
            "versions": {name: version(name) for name in ("astroid", "dill", "isort", "mccabe", "platformdirs", "tomlkit")},
            "argv": argv, "snapshot": before, "repairs": repairs}


def rule_switch(evidence, bug):
    site = bug["site"]

    def matches(row):
        return (row["path"] == site["file"] and row["message-id"] == bug["rule_id"]
                and row["message"] == bug["diagnostic"])

    before = evidence["snapshot"]["findings"]
    after = evidence["repairs"][bug["fix_commit"]]["findings"]
    return (any(matches(row) and site["lines"][0] <= row["line"] <= site["lines"][1] for row in before)
            and not any(matches(row) for row in after))


def review_scope(corpus_hash, bug):
    return stable_hash({"corpus_hash": corpus_hash, "bug": {
        key: value for key, value in bug.items() if key not in {"status", "review", "exclusion_reason"}
    }})


def require_accepted(reference, evidence, manifest, sources):
    corpus_hash = stable_hash(manifest)
    if (not evidence or evidence["corpus_hash"] != corpus_hash or evidence["analyzer"] != "Pylint"
            or evidence["version"] != PIN or evidence["snapshot"]["source_hash"] != stable_hash(sources)
            or reference.get("analyzer_evidence_hash") != stable_hash(evidence)):
        raise ValueError("Live dispatch requires the bound pinned analyzer artifact")
    accepted = [bug for bug in reference["bugs"] if bug["status"] == "accepted"]
    if not accepted:
        raise ValueError("Live dispatch requires at least one independently reviewed reference defect")
    for bug in accepted:
        review = bug.get("review") or {}
        if (not rule_switch(evidence, bug) or review.get("decision") != "accepted"
                or review.get("scope_hash") != review_scope(corpus_hash, bug)
                or review.get("reviewer_type") not in {"automated", "human"}
                or not review.get("reviewer", "").strip()
                or review["reviewer"].strip().casefold() == reference["curator"].strip().casefold()
                or not review.get("rationale", "").strip() or not review.get("source", "").strip()):
            raise ValueError(f'Live dispatch requires reproduced and independently reviewed evidence for {bug["id"]}')
