"""AST-based static code analyzer for bugs and code quality issues."""
import ast
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

from config import MAX_FILE_SIZE_KB, SUPPORTED_EXTENSIONS


@dataclass
class CodeIssue:
    """A single detected issue in source code."""
    category: str        # "bug", "security", "style", "performance", "maintainability"
    severity: str        # "low", "medium", "high", "critical"
    line: int
    column: int
    message: str
    suggestion: str | None = None

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "severity": self.severity,
            "line": self.line,
            "column": self.column,
            "message": self.message,
            "suggestion": self.suggestion,
        }


class PythonAnalyzer(ast.NodeVisitor):
    """Walks a Python AST and reports potential issues."""

    def __init__(self, filename: str, source: str):
        self.filename = filename
        self.source = source
        self.issues: list[CodeIssue] = []
        self._imported_names: set[str] = set()
        self._defined_names: set[str] = set()

    def run(self, tree: ast.AST) -> list[CodeIssue]:
        self.visit(tree)
        self._check_unused_imports()
        return self.issues

    def _add(self, node, category, severity, message, suggestion=None):
        self.issues.append(CodeIssue(
            category=category,
            severity=severity,
            line=getattr(node, "lineno", 0),
            column=getattr(node, "col_offset", 0),
            message=message,
            suggestion=suggestion,
        ))

    def visit_Import(self, node):
        for alias in node.names:
            self._imported_names.add(alias.asname or alias.name.split(".")[0])
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            self._imported_names.add(alias.asname or alias.name)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self._defined_names.add(node.name)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        self._defined_names.add(node.name)
        self.generic_visit(node)

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                self._defined_names.add(target.id)
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self._defined_names.add(node.id)
        self.generic_visit(node)

    # --- Issue checks ---

    def _check_bare_return(self, node):
        """Flag bare return statements in non-void contexts."""
        for child in ast.walk(node):
            if isinstance(child, ast.Return) and child.value is None:
                # Only flag if inside a function that returns values elsewhere —
                # keep it simple: just note bare returns as style
                self._add(child, "style", "low",
                          "Bare return statement (returns None)",
                          suggestion="Consider returning an explicit value or removing the return")

    def _check_unused_imports(self):
        """Flag imported names that are never used in the source."""
        tree = ast.parse(self.source)
        used_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                used_names.add(node.id)
        for name in self._imported_names:
            if name not in used_names:
                self._add(ast.Name(id=name, ctx=ast.Load()), "maintainability", "low",
                          f"Unused import: {name}",
                          suggestion=f"Remove unused import '{name}'")

    def visit_Try(self, node):
        """Flag bare except clauses."""
        for handler in node.handlers:
            if handler.type is None:
                self._add(handler, "bug", "medium",
                          "Bare except clause catches all exceptions including KeyboardInterrupt",
                          suggestion="Catch specific exceptions instead of bare 'except:'")
        self.generic_visit(node)


def analyze_python_file(path: Path) -> list[CodeIssue]:
    """Read a Python file and return static analysis issues."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    analyzer = PythonAnalyzer(str(path), source)
    return analyzer.run(tree)


def analyze_file(path: Path) -> list[CodeIssue]:
    """Dispatch to the right language analyzer based on file extension."""
    ext = path.suffix.lower()
    if ext == ".py":
        return analyze_python_file(path)
    # For non-Python files, return empty (AST not available)
    return []


def analyze_directory(root: Path, extensions: set[str] | None = None) -> dict[str, list[CodeIssue]]:
    """Analyze all supported files under a directory."""
    extensions = extensions or SUPPORTED_EXTENSIONS
    results: dict[str, list[CodeIssue]] = {}
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in extensions:
            # skip large files
            if path.stat().st_size > MAX_FILE_SIZE_KB * 1024:
                continue
            try:
                issues = analyze_file(path)
                if issues:
                    results[str(path)] = issues
            except Exception as exc:  # pragma: no cover - defensive
                results[str(path)] = [CodeIssue(
                    category="bug", severity="medium", line=0, column=0,
                    message=f"Analysis failed: {exc}",
                )]
    return results
