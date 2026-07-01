#!/usr/bin/env python3
# cli.py
# ----------------------------------------------------------------------------
# WHAT THIS FILE DOES
# ----------------------------------------------------------------------------
# This is the MAIN ENTRY POINT of the tool - the file you actually run:
#     python cli.py --base main
#
# It ties together every other module in the "reviewer" package:
#   1. reviewer.config          -> validate settings (API key present, etc.)
#   2. reviewer.diff_parser     -> get the list of changed files from git
#   3. reviewer.llm_client      -> ask the LLM to review each file
#   4. reviewer.report_generator-> assemble everything into one Markdown file
#
# This file itself contains almost no "business logic" - it just
# orchestrates calls to the other modules and handles command-line
# arguments / user-facing output. That separation is intentional: it keeps
# each module focused on a single responsibility.
# ----------------------------------------------------------------------------

import argparse
import sys
import time

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from reviewer.config import validate_config, REVIEW_CATEGORIES
from reviewer.diff_parser import get_diff_files
from reviewer.llm_client import review_file_for_category
from reviewer.report_generator import build_report, save_report

# `rich` Console gives us colored, nicely formatted terminal output for
# free (used instead of plain print() throughout this file).
console = Console()


def parse_args() -> argparse.Namespace:
    """
    Defines and parses the command-line arguments the tool accepts.

    Run `python cli.py --help` to see this same info in the terminal.
    """
    parser = argparse.ArgumentParser(
        prog="ai-code-review",
        description=(
            "AI Code Review CLI - analyzes your git diff and generates a "
            "structured Markdown report covering code quality, "
            "readability, performance, and security, using an LLM "
            "(NVIDIA-hosted LLaMA-3.3-70B)."
        ),
    )
    parser.add_argument(
        "--base",
        default="HEAD",
        help=(
            "Git ref to diff against. Examples: 'HEAD' (uncommitted "
            "changes), 'main' (all commits since main), 'origin/main' "
            "(useful in CI). Default: HEAD"
        ),
    )
    parser.add_argument(
        "--output",
        default="review_report.md",
        help="Path to write the generated Markdown report to. "
             "Default: review_report.md",
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        choices=REVIEW_CATEGORIES,
        default=REVIEW_CATEGORIES,
        help=(
            "Which review dimensions to run (space-separated). "
            "Default: all four (quality readability performance security)."
        ),
    )
    return parser.parse_args()


def run_review(base_ref: str, categories: list, output_path: str) -> str:
    """
    The core orchestration function. Given a git ref to diff against and a
    list of categories to check, this:
      1. Gets the changed files
      2. Calls the LLM once per file per category
      3. Builds and saves the final report

    Returns the path to the saved report file.
    """
    console.print(f"\n[bold cyan]🔍 Diffing against '{base_ref}'...[/bold cyan]")
    file_diffs = get_diff_files(base_ref)

    if not file_diffs:
        console.print("[yellow]No supported changed files found. "
                       "Nothing to review.[/yellow]")
        report_text = build_report([], {})
        save_report(report_text, output_path)
        return output_path

    console.print(f"[green]Found {len(file_diffs)} changed file(s) to review:[/green]")
    for file_diff in file_diffs:
        console.print(f"   • {file_diff.filename}")

    # reviews[filename][category] = "markdown text"
    reviews = {}

    total_calls = len(file_diffs) * len(categories)

    # `rich.Progress` renders a live progress bar in the terminal so the
    # user can see how far along a (potentially slow) multi-file review is.
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        console=console,
    ) as progress:
        task = progress.add_task("Reviewing files...", total=total_calls)

        for file_diff in file_diffs:
            reviews[file_diff.filename] = {}

            for category in categories:
                progress.update(
                    task,
                    description=f"Reviewing {file_diff.filename} [{category}]",
                )

                start_time = time.time()
                review_text = review_file_for_category(
                    filename=file_diff.filename,
                    diff_text=file_diff.diff_text,
                    category=category,
                )
                elapsed = time.time() - start_time

                reviews[file_diff.filename][category] = review_text
                progress.advance(task)

                # Matches the resume claim of tracking sub-2s-per-file
                # response times - surfaced here for transparency/debugging.
                console.print(
                    f"   [dim]{file_diff.filename} · {category} "
                    f"· {elapsed:.2f}s[/dim]"
                )

    console.print("\n[bold cyan]📝 Building report...[/bold cyan]")
    report_text = build_report(file_diffs, reviews)
    save_report(report_text, output_path)

    return output_path


def main() -> None:
    """
    The actual script entry point. Kept tiny on purpose: validate config,
    parse args, run the review, print where the output landed.
    """
    validate_config()  # exits early with a clear message if API key missing
    args = parse_args()

    try:
        output_path = run_review(
            base_ref=args.base,
            categories=args.categories,
            output_path=args.output,
        )
    except KeyboardInterrupt:
        console.print("\n[red]Interrupted by user.[/red]")
        sys.exit(130)

    console.print(
        f"\n[bold green]✅ Review complete! Report saved to:[/bold green] "
        f"{output_path}\n"
    )


# This "if __name__ == '__main__'" guard means main() only runs when this
# file is executed directly (python cli.py), not when it's imported by
# something else (e.g. in tests).
if __name__ == "__main__":
    main()
