"""CLI entry point for opentriage-evals.

Subcommands:
    run     Run eval cases against an adapter
    view    Open the results dashboard in a browser
    report  Generate a report from existing results
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import logging
import sys
from pathlib import Path


def _import_adapter(dotted_path: str):
    """Import an adapter class from a dotted module:ClassName path.

    Examples:
        examples.echo_adapter:EchoAdapter
        my_package.adapters:MyCustomAdapter
    """
    if ":" not in dotted_path:
        print(f"Error: adapter must be 'module.path:ClassName', got '{dotted_path}'")
        sys.exit(1)

    module_path, class_name = dotted_path.rsplit(":", 1)

    # Add cwd to sys.path so local modules can be imported
    cwd = str(Path.cwd())
    if cwd not in sys.path:
        sys.path.insert(0, cwd)

    try:
        module = importlib.import_module(module_path)
    except ModuleNotFoundError as e:
        print(f"Error: could not import module '{module_path}': {e}")
        sys.exit(1)

    try:
        cls = getattr(module, class_name)
    except AttributeError:
        print(f"Error: module '{module_path}' has no attribute '{class_name}'")
        sys.exit(1)

    return cls()


def _cmd_run(args: argparse.Namespace) -> None:
    """Run evaluation cases against an adapter."""
    from opentriage_evals.runner import run_eval

    adapter = _import_adapter(args.adapter)

    results_dir = Path(args.results_dir) if args.results_dir else None
    cases_dir = Path(args.cases_dir) if args.cases_dir else None
    names = args.case.split(",") if args.case else None
    tags = args.tag.split(",") if args.tag else None

    results = asyncio.run(
        run_eval(
            adapter=adapter,
            cases_dir=cases_dir,
            results_dir=results_dir,
            names=names,
            tags=tags,
            skip_scoring=args.skip_scoring,
            concurrency=args.concurrency,
        )
    )

    # Print summary
    composites = [r.get("composite", 0) for r in results]
    if composites:
        mean = sum(composites) / len(composites)
        passed = sum(1 for c in composites if c >= 3.5)
        print(f"\nResults: {len(results)} cases, mean={mean:.2f}, "
              f"passed={passed}/{len(results)}")
    else:
        print("No results.")


def _cmd_view(args: argparse.Namespace) -> None:
    """Open the results viewer in a browser."""
    from opentriage_evals.viewer import serve_viewer

    results_dir = Path(args.results_dir) if args.results_dir else None
    serve_viewer(
        port=args.port,
        results_dir=results_dir,
        open_browser=not args.no_browser,
    )


def _cmd_report(args: argparse.Namespace) -> None:
    """Generate a report from existing results."""
    from opentriage_evals.report import generate_eval_report

    results_dir = Path(args.results_dir) if args.results_dir else Path("results")
    results_file = results_dir / "results.json"

    if not results_file.exists():
        print(f"No results found at {results_file}")
        print("Run an evaluation first: opentriage-evals run <adapter>")
        sys.exit(1)

    with open(results_file) as f:
        results = json.load(f)

    history_path = results_dir / "eval-history.jsonl"
    report = generate_eval_report(
        results,
        history_path=history_path if history_path.exists() else None,
    )

    if args.output:
        Path(args.output).write_text(report)
        print(f"Report written to {args.output}")
    else:
        print(report)


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="opentriage-evals",
        description="Evaluation framework for clinical triage AI agents",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- run ---
    run_parser = subparsers.add_parser("run", help="Run eval cases against an adapter")
    run_parser.add_argument(
        "adapter",
        help="Adapter class as module.path:ClassName (e.g. examples.echo_adapter:EchoAdapter)",
    )
    run_parser.add_argument(
        "--cases-dir", default=None, help="Directory containing YAML case files"
    )
    run_parser.add_argument(
        "--results-dir", default=None, help="Directory for output files"
    )
    run_parser.add_argument(
        "--case", default=None, help="Comma-separated case names to run"
    )
    run_parser.add_argument(
        "--tag", default=None, help="Comma-separated tags to filter cases"
    )
    run_parser.add_argument(
        "--skip-scoring", action="store_true", help="Skip LLM-as-judge scoring"
    )
    run_parser.add_argument(
        "--concurrency", type=int, default=4, help="Max concurrent cases (default: 4)"
    )

    # --- view ---
    view_parser = subparsers.add_parser("view", help="Open results dashboard")
    view_parser.add_argument(
        "--port", type=int, default=8787, help="Port for viewer server (default: 8787)"
    )
    view_parser.add_argument(
        "--results-dir", default=None, help="Directory containing results.json"
    )
    view_parser.add_argument(
        "--no-browser", action="store_true", help="Don't auto-open browser"
    )

    # --- report ---
    report_parser = subparsers.add_parser("report", help="Generate report from results")
    report_parser.add_argument(
        "--results-dir", default=None, help="Directory containing results.json"
    )
    report_parser.add_argument(
        "--output", "-o", default=None, help="Write report to file instead of stdout"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s %(name)s: %(message)s")
    else:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if args.command == "run":
        _cmd_run(args)
    elif args.command == "view":
        _cmd_view(args)
    elif args.command == "report":
        _cmd_report(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
