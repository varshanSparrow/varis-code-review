"""Formats code review results into text, JSON, or HTML output."""
from pathlib import Path
from typing import List
from varis_code_review.ai_reviewer import ReviewResult
from varis_code_review.code_analyzer import CodeIssue


def format_text(results: List[ReviewResult]) -> str:
    """Human-readable text output for the terminal."""
    lines: list[str] = []
    lines.append("=" * 60)
    lines.append("AI CODE REVIEW RESULTS")
    lines.append("=" * 60)
    lines.append("")

    total_static = sum(len(r.static_issues) for r in results)
    total_ai = sum(len(r.ai_comments) for r in results)
    lines.append(f"Files reviewed: {len(results)}")
    lines.append(f"Static issues:  {total_static}")
    lines.append(f"AI comments:    {total_ai}")
    lines.append("")

    for result in results:
        lines.append("-" * 60)
        lines.append(f"FILE: {result.file_path}")
        lines.append("-" * 60)

        if result.static_issues:
            lines.append("  Static Analysis Issues:")
            for issue in result.static_issues:
                lines.append(
                    f"    [{issue.severity.upper()}] {issue.category}: {issue.message}"
                    f" (line {issue.line}, col {issue.column})"
                )
                if issue.suggestion:
                    lines.append(f"        -> {issue.suggestion}")
        else:
            lines.append("  Static Analysis Issues: none")

        if result.ai_comments:
            lines.append("  AI Review Comments:")
            for comment in result.ai_comments:
                cat = comment.get("category", "general")
                sev = comment.get("severity", "medium")
                msg = comment.get("message", "")
                line = comment.get("line", "?")
                suggestion = comment.get("suggestion")
                lines.append(f"    [{sev.upper()}] {cat} (line {line}): {msg}")
                if suggestion:
                    lines.append(f"        -> {suggestion}")
        else:
            lines.append("  AI Review Comments: none")

        if result.summary:
            lines.append(f"  Summary: {result.summary}")
        lines.append("")

    return "\n".join(lines)


def format_json(results: List[ReviewResult]) -> str:
    """Machine-readable JSON output."""
    import json
    data = [r.to_dict() for r in results]
    return json.dumps(data, indent=2)


def format_html(results: List[ReviewResult]) -> str:
    """HTML output suitable for saving to a file."""
    html: list[str] = []
    html.append("<!DOCTYPE html>")
    html.append("<html><head><meta charset='utf-8'>")
    html.append("<title>AI Code Review Results</title>")
    html.append("""<style>
    body { font-family: 'Segoe UI', sans-serif; background: #0A0D14; color: #E6EDF8; padding: 20px; }
    h1 { color: #00F0FF; }
    .file { border: 1px solid #1F2633; border-radius: 8px; margin-bottom: 20px; padding: 16px; }
    .file h2 { margin-top: 0; color: #00FFA3; }
    .issue { margin: 8px 0; padding: 8px; border-radius: 4px; background: #141923; }
    .critical { border-left: 4px solid #FF3366; }
    .high { border-left: 4px solid #FFB800; }
    .medium { border-left: 4px solid #7E8B9B; }
    .low { border-left: 4px solid #00FFA3; }
    .summary { font-style: italic; color: #7E8B9B; margin-top: 8px; }
    .static { color: #33F3FF; margin-bottom: 4px; }
    .ai { color: #00FFA3; margin-bottom: 4px; }
    </style>""")
    html.append("</head><body>")
    html.append("<h1>AI Code Review Results</h1>")

    total_static = sum(len(r.static_issues) for r in results)
    total_ai = sum(len(r.ai_comments) for r in results)
    html.append(f"<p>Files reviewed: {len(results)} | Static issues: {total_static} | AI comments: {total_ai}</p>")

    for result in results:
        html.append("<div class='file'>")
        html.append(f"<h2>{result.file_path}</h2>")

        if result.static_issues:
            html.append("<h3>Static Analysis Issues</h3>")
            for issue in result.static_issues:
                sev_class = issue.severity.lower()
                html.append(
                    f"<div class='issue {sev_class}'>"
                    f"<span class='static'>[{issue.severity.upper()}] {issue.category}:</span> "
                    f"{issue.message} (line {issue.line}, col {issue.column})"
                )
                if issue.suggestion:
                    html.append(f"<br><em>Suggestion: {issue.suggestion}</em>")
                html.append("</div>")
        else:
            html.append("<p class='summary'>Static Analysis Issues: none</p>")

        if result.ai_comments:
            html.append("<h3>AI Review Comments</h3>")
            for comment in result.ai_comments:
                sev = comment.get("severity", "medium").lower()
                html.append(
                    f"<div class='issue {sev}'>"
                    f"<span class='ai'>[{comment.get('category', 'general')}] (line {comment.get('line', '?')}):</span> "
                    f"{comment.get('message', '')}"
                )
                if comment.get("suggestion"):
                    html.append(f"<br><em>Suggestion: {comment['suggestion']}</em>")
                html.append("</div>")
        else:
            html.append("<p class='summary'>AI Review Comments: none</p>")

        if result.summary:
            html.append(f"<p class='summary'><strong>Summary:</strong> {result.summary}</p>")

        html.append("</div>")

    html.append("</body></html>")
    return "\n".join(html)


def save_report(results: List[ReviewResult], output_path: Path, fmt: str = "text"):
    """Save review results to a file in the specified format."""
    if fmt == "json":
        content = format_json(results)
    elif fmt == "html":
        content = format_html(results)
    else:
        content = format_text(results)

    output_path.write_text(content, encoding="utf-8")
    return output_path
