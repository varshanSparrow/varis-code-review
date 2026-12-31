"""AI-Powered Code Review Tool — Main Entry Point.

Usage:
    # Desktop/CLI app
    python main.py

    # Quick review of a git repo
    python main.py review /path/to/repo

    # Review specific files with diffs
    python main.py review /path/to/repo --base main --format html
"""

import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from varis_code_review.config import load_env_file, PROJECT, SUPPORTED_EXTENSIONS
from varis_code_review.git_integration import (
    is_git_repo,
    get_repo_root,
    get_changed_files,
    get_commit_diff,
)
from varis_code_review.ai_reviewer import AIReviewer, ReviewResult
from varis_code_review.review_reporter import format_text, format_json, format_html, save_report
from varis_code_review.code_analyzer import CodeIssue, analyze_file, analyze_directory


def cmd_review(args):
    """Review code in a git repository."""
    repo_path = Path(args.repo) if args.repo else Path.cwd()

    # Load environment
    load_env_file()

    # Check if it's a git repo
    if not is_git_repo(repo_path):
        print(f"Error: {repo_path} is not a git repository.")
        sys.exit(1)

    # Find repo root
    root = get_repo_root(repo_path)
    if not root:
        print("Error: Could not find git root.")
        sys.exit(1)

    print(f"Reviewing code in: {root}")

    # Get changed files (working tree vs HEAD by default)
    diff_result = get_changed_files(root) if not args.base else get_commit_diff(root, args.base)

    print(f"\n{diff_result.summary}\n")

    # Initialize AI reviewer
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("Warning: OPENROUTER_API_KEY not set. Set it in environment or create .env file.")
        print("Continuing with static analysis only...")

    reviewer = AIReviewer(api_key=api_key) if api_key else None

    # Analyze each changed file
    results: list[ReviewResult] = []

    for changed_file in diff_result.files:
        if not changed_file.diff.strip():
            continue  # skip files with no diff

        # Determine language from extension
        ext = Path(changed_file.path).suffix.lower()
        language = SUPPORTED_EXTENSIONS.get(ext, "text")
        if ext not in SUPPORTED_EXTENSIONS:
            print(f"  [skip] {changed_file.path}: unsupported language (extension {ext})")
            continue

        print(f"  Reviewing: {changed_file.path}")

        # Full path on disk
        full_path = root / changed_file.path

        # Static analysis
        try:
            from .code_analyzer import analyze_file
            static_issues = analyze_file(full_path)
        except Exception as exc:
            static_issues = []
            print(f"    [WARN] Static analysis failed: {exc}")

        # AI review (if API key available)
        ai_comments = []
        summary = ""
        tokens_used = None

        if reviewer:
            try:
                review = reviewer.review_diff(str(full_path), changed_file.diff, language)
                ai_comments = review.ai_comments
                summary = review.summary
                tokens_used = review.tokens_used
            except Exception as exc:
                ai_comments = [{"category": "bug", "severity": "high",
                                "message": f"AI review failed: {exc}", "suggestion": None}]
                summary = "AI review could not complete."

        result = ReviewResult(
            file_path=changed_file.path,
            static_issues=static_issues,
            ai_comments=ai_comments,
            summary=summary,
            tokens_used=tokens_used,
        )
        results.append(result)

        # Print immediate feedback
        if result.static_issues:
            print(f"    [STATIC] {len(result.static_issues)} issues found")
        if result.ai_comments:
            print(f"    [AI] {len(result.ai_comments)} AI comments")
        if summary:
            print(f"    [SUMMARY] {summary[:80]}...")

    # Print formatted report
    if args.format == "json":
        content = format_json(results)
        out_path = PROJECT / "review_results.json"
        save_report(results, out_path, "json")
        print(f"\nJSON report saved to: {out_path}")
    elif args.format == "html":
        content = format_html(results)
        out_path = PROJECT / "review_results.html"
        save_report(results, out_path, "html")
        print(f"\nHTML report saved to: {out_path}")
    else:
        # default text
        text_output = format_text(results)
        print("\n" + text_output)

        # Ask if user wants to save
        if args.save:
            out_path = Path(args.save)
            save_report(results, out_path, args.format or "text")
            print(f"\nReport saved to: {out_path}")


def cmd_quick_scan(args):
    """Quick static analysis of Python files in a directory."""
    from code_analyzer import analyze_directory

    repo_path = Path(args.dir) if args.dir else Path.cwd()
    load_env_file()

    print(f"Scanning: {repo_path}")
    results = analyze_directory(repo_path)

    total = sum(len(issues) for issues in results.values())
    print(f"\nFiles analyzed: {len(results)}")
    print(f"Total issues: {total}")

    for filepath, issues in sorted(results.items(), key=lambda x: -len(x[1])):
        print(f"\n  {filepath}:")
        for issue in issues:
            print(f"    [{issue.severity}] {issue.category}: {issue.message}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        prog="code-review",
        description="AI-Powered Code Review Tool",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Review command
    review_parser = subparsers.add_parser("review", help="Review code changes in a git repo")
    review_parser.add_argument("repo", nargs="?", default=None, help="Path to git repo (default: cwd)")
    review_parser.add_argument("--base", default=None, help="Base ref for diff (e.g. 'main', 'HEAD~1')")
    review_parser.add_argument("--format", choices=["text", "json", "html"], default="text", help="Output format")
    review_parser.add_argument("--save", default=None, help="Save report to file path")

    # Quick scan command
    scan_parser = subparsers.add_parser("scan", help="Quick static analysis of Python files")
    scan_parser.add_argument("dir", nargs="?", default=None, help="Directory to scan (default: cwd)")

    args = parser.parse_args()

    if args.command == "review":
        cmd_review(args)
    elif args.command == "scan":
        cmd_quick_scan(args)
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
