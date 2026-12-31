"""AST-based static code analyzer for bugs and code quality issues."""
import ast
from pathlib import Path
from dataclasses import dataclass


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
        # track (name, lineno, col_offset) for imports
        self._imported_names: dict[str, tuple[int, int]] = {}
        # track (name, lineno, col_offset) for defined variables
        self._defined_vars: dict[str, tuple[int, int]] = {}
        # track (name, lineno, col_offset) for module-level constants (likely exported)
        self._module_constants: dict[str, tuple[int, int]] = {}
        # track names that are actually loaded/used
        self._used_names: set[str] = set()

    def run(self, tree: ast.AST) -> list[CodeIssue]:
        self.visit(tree)
        self._check_unused_imports()
        self._check_unused_variables()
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

    def _add_at(self, lineno: int, col_offset: int, category, severity, message, suggestion=None):
        """Add issue at specific location without an AST node."""
        self.issues.append(CodeIssue(
            category=category,
            severity=severity,
            line=lineno,
            column=col_offset,
            message=message,
            suggestion=suggestion,
        ))

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname or alias.name.split(".")[0]
            self._imported_names[name] = (node.lineno, node.col_offset)
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            name = alias.asname or alias.name
            self._imported_names[name] = (node.lineno, node.col_offset)
        self.generic_visit(node)

    def _is_module_level(self, node: ast.AST) -> bool:
        """Check if an assignment is at module level (col_offset == 0)."""
        return getattr(node, "col_offset", 0) == 0

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                # Module-level assignments (constants/config) are often exported
                # Track separately to avoid false-positive "unused variable" warnings
                if self._is_module_level(node):
                    self._module_constants[target.id] = (target.lineno, target.col_offset)
                else:
                    self._defined_vars[target.id] = (target.lineno, target.col_offset)
            elif isinstance(target, ast.Tuple):
                for elt in target.elts:
                    if isinstance(elt, ast.Name):
                        if self._is_module_level(node):
                            self._module_constants[elt.id] = (elt.lineno, target.col_offset)
                        else:
                            self._defined_vars[elt.id] = (elt.lineno, target.col_offset)
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self._used_names.add(node.id)
        self.generic_visit(node)

    # --- Issue checks ---

    def _check_unused_imports(self):
        """Flag imported names that are never used in the source."""
        for name, (lineno, col_offset) in self._imported_names.items():
            if name not in self._used_names:
                self._add_at(lineno, col_offset, "maintainability", "low",
                          f"Unused import: {name}",
                          suggestion=f"Remove unused import '{name}'")

    def _check_unused_variables(self):
        """Flag local variables that are assigned but never read."""
        for name, (lineno, col_offset) in self._defined_vars.items():
            if name not in self._used_names and not name.startswith("_"):
                self._add_at(lineno, col_offset, "maintainability", "low",
                          f"Unused variable: {name}",
                          suggestion=f"Remove unused variable '{name}' or prefix with '_'")
        # Module-level constants (stored in _module_constants) are not flagged as unused
        # even if not used locally - they may be imported by other modules as config/exports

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
    from varis_code_review.config import MAX_FILE_SIZE_KB, SUPPORTED_EXTENSIONS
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