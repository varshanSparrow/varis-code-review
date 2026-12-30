"""AI-powered code review using OpenRouter via Anthropic library."""
import json
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

from config import OPENROUTER_BASE_URL, OPENROUTER_API_KEY, REVIEW_MODEL, REVIEW_CATEGORIES
from code_analyzer import CodeIssue


@dataclass
class ReviewResult:
    """Result of reviewing a single file."""
    file_path: str
    static_issues: list[CodeIssue]
    ai_comments: list[dict]
    summary: str
    tokens_used: int | None = None

    def to_dict(self) -> dict:
        return {
            "file_path": self.file_path,
            "static_issues": [i.to_dict() for i in self.static_issues],
            "ai_comments": self.ai_comments,
            "summary": self.summary,
            "tokens_used": self.tokens_used,
        }


class AIReviewer:
    """Sends code diffs to OpenRouter for review and returns structured feedback."""

    def __init__(self, api_key: str | None = None, model: str = REVIEW_MODEL):
        if Anthropic is None:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
        self.api_key = api_key or OPENROUTER_API_KEY
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is not set. Add it to .env or environment.")
        self.client = Anthropic(base_url=OPENROUTER_BASE_URL, auth_token=self.api_key)
        self.model = model

    def review_diff(self, file_path: str, diff: str, language: str = "python") -> ReviewResult:
        """Review a single file's diff using OpenRouter + static analysis."""
        from code_analyzer import analyze_file

        path = Path(file_path)
        static_issues = analyze_file(path) if path.exists() else []

        system_prompt = (
            "You are an expert code reviewer. Review the following git diff "
            "and provide constructive feedback. Focus on:\n"
            + "\n".join(f"- {cat}" for cat in REVIEW_CATEGORIES)
            + "\n\nFor each issue, specify: category, severity (low/medium/high/critical), "
              "line number (if applicable), message, and optional suggestion. "
              "Return valid JSON only, with keys: comments (array), summary (string). "
              "Be concise and practical. If the diff looks good, say so."
        )

        user_prompt = (
            f"File: {file_path}\n"
            f"Language: {language}\n"
            f"Diff:\n```diff\n{diff}\n```\n"
            "Respond with JSON: {\"comments\": [{\"category\": ..., \"severity\": ..., \"line\": ..., "
            "\"message\": ..., \"suggestion\": ...}], \"summary\": \"...\"}"
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                temperature=0,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt},
                ],
            )
            content = "".join(
                block.text for block in response.content if getattr(block, "type", None) == "text"
            ) or "{}"

            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                start = content.find("{")
                end = content.rfind("}") + 1
                if start >= 0 and end > start:
                    parsed = json.loads(content[start:end])
                else:
                    parsed = {"comments": [], "summary": content}

            ai_comments = parsed.get("comments", [])
            summary = parsed.get("summary", "No summary provided.")
            tokens_used = response.usage.output_tokens if hasattr(response, "usage") and response.usage else None

        except Exception as exc:
            ai_comments = [{"category": "bug", "severity": "high",
                            "line": 0, "message": f"AI review failed: {exc}",
                            "suggestion": None}]
            summary = "AI review could not complete."
            tokens_used = None

        return ReviewResult(
            file_path=file_path,
            static_issues=static_issues,
            ai_comments=ai_comments,
            summary=summary,
            tokens_used=tokens_used,
        )

    def review_files(self, files: list[tuple[str, str, str]]) -> list[ReviewResult]:
        """Review multiple (path, diff, language) tuples."""
        return [self.review_diff(path, diff, lang) for path, diff, lang in files]