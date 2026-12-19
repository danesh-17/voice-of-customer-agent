import argparse
import json
import sys
from pathlib import Path

from voc_agent import analysis, report, synth
from voc_agent._kit.llm import ClaudeLLM, load_env
from voc_agent.agent import VocAgent
from voc_agent.taxonomy import LABELS


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="voice-of-customer-agent")
    ap.add_argument("--db", default="runtime/feedback.db")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-data", help="generate the synthetic feedback database")
    a = sub.add_parser("analyze", help="scrub, screen and label feedback")
    a.add_argument("--mode", choices=["reference", "claude"], default="reference")
    a.add_argument("--limit", type=int, help="label at most N new records (recommended with --mode claude)")
    sub.add_parser("themes", help="ranked themes and emerging issues")
    q = sub.add_parser("quotes", help="evidence quotes for a theme")
    q.add_argument("theme", choices=list(LABELS))
    r = sub.add_parser("report", help="write the HTML report")
    r.add_argument("--out", default="out/report.html")
    e = sub.add_parser("eval")
    e.add_argument("--mode", choices=["reference", "claude"], default="reference")
    args = ap.parse_args(argv)
    if args.cmd == "eval":
        from voc_agent.evals import run_evals

        res = run_evals(args.mode)
        print(json.dumps(res["summary"], indent=1))
        return 0 if res["passed"] else 1
    db = Path(args.db)
    if args.cmd == "build-data" or not db.exists():
        print(f"building synthetic feedback at {db} ...", file=sys.stderr)
        synth.build(db)
        if args.cmd == "build-data":
            return 0
    load_env()
    if args.cmd == "analyze":
        from voc_agent.reference import ReferenceLLM

        stats = VocAgent(ClaudeLLM() if args.mode == "claude" else ReferenceLLM(), db).run(args.limit)
        print(json.dumps(stats, indent=1))
        return 0
    recs = analysis.load(db)
    if not recs:
        print("nothing analyzed yet: run `analyze` first", file=sys.stderr)
        return 2
    if args.cmd == "themes":
        s = analysis.summary(recs)
        print(f"{s['records']:,} items, net sentiment {s['net_sentiment'] * 100:+.0f}")
        for x in s["ranking"]:
            print(f"  {x['label']:24} {x['count']:5,}  {x['share'] * 100:5.1f}%")
        for em in analysis.emerging(recs):
            print(f"\nEMERGING: {em['label']} is {em['ratio']}x its usual share (z={em['z']}, n={em['recent_count']})")
    elif args.cmd == "quotes":
        for qt in analysis.evidence(recs, args.theme, 5):
            print(f"  [{qt['id']}] {qt['day']} {qt['source']}: \"{qt['quote']}\"")
    elif args.cmd == "report":
        print(report.build(db, Path(args.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
