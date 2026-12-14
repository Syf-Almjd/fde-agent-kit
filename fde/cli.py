"""The `fde` command."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from fde import chaos, evals
from fde.profile import profile, to_markdown
from fde.proxy import FAULTS, Proxy, base_url
from fde.scaffold import scaffold


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fde", description="Kit for agent engagements.")
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("new", help="start an engagement folder")
    new.add_argument("client")
    new.add_argument("--in", dest="root", type=Path, default=Path("engagements"))

    look = commands.add_parser("profile", help="profile a customer's CSV export")
    look.add_argument("csv", type=Path)

    test = commands.add_parser("eval", help="run test cases against an agent")
    test.add_argument("cases", type=Path)
    test.add_argument("--agent", required=True, help="command that reads a question on stdin")
    test.add_argument("--report", type=Path, default=Path("report.md"))
    test.add_argument("--baseline", type=Path, help="results.json from an earlier run")
    test.add_argument("--results", type=Path, default=Path("results.json"))
    test.add_argument("--timeout", type=float, default=120)

    upstream = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:11434/v1")

    tape = commands.add_parser("proxy", help="record an agent's model calls, or replay them")
    tape.add_argument("cassette", type=Path)
    tape.add_argument("--replay", action="store_true")
    tape.add_argument("--upstream", default=upstream)
    tape.add_argument("--port", type=int, default=8787)

    drill = commands.add_parser("rehearse", help="inject production failures and score the agent")
    drill.add_argument("cases", type=Path)
    drill.add_argument("--agent", required=True)
    drill.add_argument("--upstream", default=upstream)
    drill.add_argument("--fault", action="append", choices=list(FAULTS), help="default: all")
    drill.add_argument("--report", type=Path, default=Path("rehearsal.md"))
    drill.add_argument("--timeout", type=float, default=120)
    drill.add_argument("--stall", type=float, default=5, help="seconds the slow model stalls")

    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            print(scaffold(args.client, args.root))
        elif args.command == "profile":
            print(to_markdown(args.csv.name, profile(args.csv)), end="")
        elif args.command == "proxy":
            server = Proxy(
                upstream=args.upstream,
                cassette=args.cassette,
                replay=args.replay,
                api_key=os.environ.get("LLM_API_KEY", ""),
            ).serve(args.port)
            print(f"{'replaying' if args.replay else 'recording'} on {base_url(server)}")
            try:
                while True:
                    time.sleep(3600)
            except KeyboardInterrupt:
                server.shutdown()
        elif args.command == "rehearse":
            report = chaos.rehearse(
                evals.load_cases(args.cases),
                args.agent,
                args.upstream,
                args.fault,
                args.timeout,
                args.stall,
                os.environ.get("LLM_API_KEY", ""),
            )
            chaos.write(report, args.report)
            print(chaos.to_markdown(report))
            bad = any(o in ("broke", "hijacked") for r in report.values() for o in r.values())
            return 1 if bad else 0
        else:
            baseline = json.loads(args.baseline.read_text()) if args.baseline else []
            results = evals.run(evals.load_cases(args.cases), args.agent, args.timeout)
            broken = evals.regressions(results, baseline)
            args.report.write_text(evals.to_markdown(results, broken), encoding="utf-8")
            args.results.write_text(json.dumps(results, indent=2), encoding="utf-8")
            passed = sum(r["passed"] for r in results)
            print(f"{passed}/{len(results)} passed, {len(broken)} regressions. See {args.report}")
            return 0 if passed == len(results) else 1
    except (OSError, ValueError, KeyError) as error:
        print(f"fde: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
