"""Tests for code_analyzer module."""
import tempfile
from pathlib import Path
from varis_code_review.code_analyzer import analyze_file, CodeIssue


def test_unused_import_detection():
    """Detects unused imports."""
    code = """
import os
import sys
import json
x = 1
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        f.flush()
        issues = analyze_file(Path(f.name))

    import_issues = [i for i in issues if i.category == "maintainability" and "Unused import" in i.message]
    assert len(import_issues) == 3
    names = {i.message.split(": ")[1] for i in import_issues}
    assert names == {"os", "sys", "json"}


def test_unused_variable_detection():
    """Detects unused local variables."""
    code = """
def func():
    x = 1
    y = 2
    print(x)
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        f.flush()
        issues = analyze_file(Path(f.name))

    var_issues = [i for i in issues if i.category == "maintainability" and "Unused variable" in i.message]
    assert len(var_issues) == 1
    assert "y" in var_issues[0].message


def test_bare_except_detection():
    """Detects bare except clauses."""
    code = """
try:
    do_something()
except:
    pass
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        f.flush()
        issues = analyze_file(Path(f.name))

    bare_excepts = [i for i in issues if i.category == "bug" and "Bare except" in i.message]
    assert len(bare_excepts) == 1
    assert bare_excepts[0].severity == "medium"


def test_module_constants_not_flagged():
    """Module-level constants (exported config) not flagged as unused."""
    code = """
API_KEY = "secret"
MAX_SIZE = 100

def func():
    print("hello")
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        f.flush()
        issues = analyze_file(Path(f.name))

    var_issues = [i for i in issues if i.category == "maintainability" and "Unused variable" in i.message]
    # Should NOT flag API_KEY or MAX_SIZE (module-level)
    assert len(var_issues) == 0


def test_underscore_variables_ignored():
    """Variables prefixed with _ are not flagged."""
    code = """
def func():
    _internal = 1
    _ = 2
    print("hello")
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(code)
        f.flush()
        issues = analyze_file(Path(f.name))

    var_issues = [i for i in issues if i.category == "maintainability" and "Unused variable" in i.message]
    assert len(var_issues) == 0


def test_test_file_detection():
    """Test file with known issues detected correctly."""
    test_file = Path(__file__).parent.parent / "varis_code_review" / "test_with_issues.py"
    issues = analyze_file(test_file)
    assert len(issues) >= 7
    categories = {i.category for i in issues}
    assert "bug" in categories
    assert "maintainability" in categories
    # Check bare except detected
    bare = [i for i in issues if "Bare except" in i.message]
    assert len(bare) == 1
    assert bare[0].severity == "medium"