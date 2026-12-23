"""Command line: audit past sessions, or run an ablation."""

import argparse
import os
import shutil
import tomllib
from pathlib import Path

from agentprobe.ablation import plan, run_all, words
from agentprobe.adapters import ADAPTERS
from agentprobe.audit import audit, summarise


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="agentprobe", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)

    a = sub.add_parser("audit", help="describe saved sessions (free, local)")
    a.add_argument("sessions", type=Path, help="directory of session logs")
    a.add_argument("--agent", choices=ADAPTERS, default="claude")
    a.add_argument("--out", type=Path, required=True, help="keep this private")

    s = sub.add_parser("snapshot", help="copy your own rules into an arm")
    s.add_argument("rules", type=Path)
    s.add_argument("arm", type=Path)

    r = sub.add_parser("run", help="show an ablation's plan, or run it with --go")
    r.add_argument("config", type=Path)
    r.add_argument("--go", action="store_true", help="make the (paid) agent calls")
    r.add_argument("--limit", type=int, help="stop after this many runs")

    args = parser.parse_args(argv)
    if args.action == "audit":
        files = list(args.sessions.glob("*.jsonl"))
        if not files:
            parser.error(f"no .jsonl files in {args.sessions}")
        sessions, candidates = audit(files, ADAPTERS[args.agent])
        args.out.mkdir(parents=True, exist_ok=True)
        sessions.write_csv(args.out / "sessions.csv")
        candidates.write_csv(args.out / "correction_candidates.csv")
        print(summarise(sessions).write_csv(), end="")
    elif args.action == "snapshot":
        shutil.copytree(args.rules, args.arm / "rules", dirs_exist_ok=True)
        print(f"{args.arm}: {words(args.arm)} words")
    else:
        config = tomllib.loads(args.config.read_text())
        if args.go:
            adapter = ADAPTERS[config["agent"]]
            if not any(os.environ.get(k) for k in adapter.credentials):
                parser.error(f"set one of: {', '.join(adapter.credentials)}")
            run_all(args.config, adapter, args.limit)
            return
        runs = plan(config)
        for run in runs:
            print(run.id)
        cap = len(runs) * config["max_usd_per_run"]
        print(f"{len(runs)} runs, at most ${cap:.2f}. Add --go to start.")
