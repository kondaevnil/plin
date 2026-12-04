import argparse
from pathlib import Path

from ..common import read_json, read_jsonl, stable_hash, write_json
from ..run import append_durable
from .evaluation import analyze, findings, report_markdown, review_packet, validate_reviews
from .execution import accounting, execute, load_journals, locked, now, save_once
from .planning import build_plan, load_plan, prepare_corpus, reference_coverage, require_corpus
from .reference import reproduce, require_accepted, review_scope


def paths(parser, *names):
    for name in names:
        parser.add_argument("--" + name, type=Path, required=True)


def main():
    parser = argparse.ArgumentParser(description="Build, run, and adjudicate a frozen repository snapshot pilot.")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    paths(prepare, "repo", "snapshot", "corpus")
    for name, arguments in (
        ("plan", ("corpus", "config", "prompt", "plan")),
        ("evidence", ("corpus", "repo", "reference", "output")),
        ("coverage", ("corpus", "prompt", "plan", "reference", "output")),
        ("run", ("corpus", "prompt", "plan", "reference", "run-dir")),
        ("export", ("corpus", "prompt", "plan", "reference", "run-dir", "output")),
        ("import", ("corpus", "prompt", "plan", "reference", "run-dir", "validity", "matches", "output")),
        ("report", ("corpus", "prompt", "plan", "reference", "run-dir", "reviews", "output")),
        ("reconcile", ("corpus", "prompt", "plan", "reference", "run-dir", "receipt")),
    ):
        command = commands.add_parser(name)
        paths(command, *arguments)
        if name in {"coverage", "run", "export", "import", "report", "reconcile"}:
            command.add_argument("--mode", choices=("fixture", "live"), default="fixture")
        if name == "run":
            command.add_argument("--fixtures", type=Path)
            command.add_argument("--analyzer-evidence", type=Path)
            command.add_argument("--budget-usd", type=float)
        if name == "export":
            command.add_argument("--validity", type=Path, help="Export private matching packet after existence review")
    args = parser.parse_args()
    if args.command == "prepare":
        manifest, sources = prepare_corpus(args.repo, read_json(args.snapshot))
        with locked(args.corpus):
            save_once(args.corpus / "manifest.json", manifest)
            save_once(args.corpus / "sources.json", sources)
        return
    manifest = read_json(args.corpus / "manifest.json")
    sources = read_json(args.corpus / "sources.json")
    require_corpus(manifest, sources)
    if args.command == "evidence":
        write_json(args.output, reproduce(args.repo, manifest, sources, read_json(args.reference)))
        return
    prompt = args.prompt.read_bytes().decode("utf-8")
    if args.command == "plan":
        plan, _ = build_plan(manifest, sources, read_json(args.config), prompt)
        args.plan.parent.mkdir(parents=True, exist_ok=True)
        with locked(args.plan.parent):
            save_once(args.plan, plan)
        print(f'{len(plan["requests"])} requests, reserve ${plan["comparison_reserve_usd"]:.8f}, {plan["plan_hash"]}')
        return
    plan = read_json(args.plan)
    reference = read_json(args.reference)
    jobs = load_plan(plan, manifest, sources, prompt)
    mode = args.mode
    model_id = plan["config"]["model"]["id"]
    coverage = reference_coverage(plan, manifest, reference, fixture=mode == "fixture")
    if args.command == "coverage":
        write_json(args.output, {"corpus_hash": plan["corpus_hash"], "plan_hash": plan["plan_hash"],
                                 "reference_hash": stable_hash(reference), "coverage": coverage,
                                 "candidate_coverage": [item for item in reference_coverage(
                                     plan, manifest, reference, fixture=mode == "fixture", include_candidates=True)
                                     if item["status"] == "candidate"],
                                 "review_scopes": {bug["id"]: review_scope(plan["corpus_hash"], bug)
                                                   for bug in reference["bugs"] if mode == "live"}})
        return
    if args.command == "run":
        if mode == "live":
            if (args.fixtures or not args.analyzer_evidence
                    or model_id == "offline-fixture"):
                parser.error("Live mode requires a real model config, an analyzer artifact and no fixture responses")
            require_accepted(reference, read_json(args.analyzer_evidence), manifest, sources)
        elif not args.fixtures or args.budget_usd is not None or args.analyzer_evidence:
            parser.error("Fixture mode requires --fixtures")
        execute(args.run_dir, plan, manifest, reference, jobs, mode=mode, budget=args.budget_usd,
                fixtures=read_json(args.fixtures) if args.fixtures else None)
        return
    with locked(args.run_dir):
        histories = load_journals(args.run_dir, plan, reference, manifest, mode)
        claims = findings(manifest, histories)
        if args.command == "export":
            packet = review_packet(manifest, sources, claims)
            if args.validity:
                validity, _ = validate_reviews(read_jsonl(args.validity), [], claims, reference, mode, model_id)
                packet.update(validity=validity, reference_hash=stable_hash(reference),
                              accepted_reference=[bug for bug in reference["bugs"] if bug["status"] == "accepted"])
            write_json(args.output, packet)
        elif args.command == "import":
            validity = read_jsonl(args.validity)
            matches = read_jsonl(args.matches)
            validate_reviews(validity, matches, claims, reference, mode, model_id)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            save_once(args.output, {"mode": mode, "plan_hash": plan["plan_hash"], "reference_hash": stable_hash(reference),
                                    "validity": validity, "matches": matches})
        elif args.command == "report":
            reviews = read_json(args.reviews)
            if (reviews["plan_hash"] != plan["plan_hash"] or reviews["mode"] != mode
                    or reviews["reference_hash"] != stable_hash(reference)):
                raise ValueError("Review artifact is for a different run plan, reference or mode")
            report = analyze(args.run_dir, plan, manifest, histories, claims, reviews["validity"], reviews["matches"],
                             coverage, reference, mode)
            write_json(args.output / "analysis.json", report)
            (args.output / "report.md").write_text(report_markdown(report), encoding="utf-8")
        elif args.command == "reconcile":
            receipt = read_json(args.receipt)
            accounting(args.run_dir, plan, histories, mode, new_receipt=receipt)
            append_durable(args.run_dir / "reconciliation.jsonl", {**receipt, "recorded_at": now()})


if __name__ == "__main__":
    main()
