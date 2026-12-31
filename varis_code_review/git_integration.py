"""Git integration: extract diffs and changed files from a repository."""
import subprocess
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class ChangedFile:
    """A single file changed in a git diff."""
    path: str
    status: str          # added, modified, deleted, renamed
    old_path: str | None = None
    diff: str = ""


@dataclass
class GitDiff:
    """Collection of changed files between two refs or working tree vs ref."""
    files: list[ChangedFile] = field(default_factory=list)
    summary: str = ""


def _run_git(cwd: Path, *args: str) -> str:
    """Run a git command and return stdout, raising on failure."""
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def _get_name_status(cwd: Path, ref_args: list[str]) -> dict[str, tuple[str, str | None]]:
    """Return {new_path: (status, old_path)} from `git diff --name-status`."""
    out = _run_git(cwd, "diff", "--name-status", *ref_args, "--")
    mapping: dict[str, tuple[str, str | None]] = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            code = parts[0][0]           # M, A, D, R, C, ...
            status = {"M": "modified", "A": "added", "D": "deleted",
                      "R": "renamed", "C": "copied"}.get(code, "modified")
            if status in ("renamed", "copied") and len(parts) >= 3:
                mapping[parts[2]] = (status, parts[1])
            else:
                mapping[parts[1]] = (status, None)
    return mapping


def _split_full_diff(full_diff: str) -> dict[str, str]:
    """Split `git diff` output into {new_path: per-file diff block}."""
    blocks: dict[str, str] = {}
    current_path: str | None = None
    buffer: list[str] = []

    for line in full_diff.splitlines(keepends=True):
        if line.startswith("diff --git "):
            # flush previous block
            if current_path is not None:
                blocks[current_path] = "".join(buffer)
            buffer = [line]
            parts = line.split()
            if len(parts) >= 4:
                b = parts[3]
                if b.startswith("b/"):
                    b = b[2:]
                current_path = b
            else:
                current_path = ""
        else:
            buffer.append(line)

    if current_path is not None:
        blocks[current_path] = "".join(buffer)
    return blocks


def get_changed_files(cwd: Path, base_ref: str | None = None) -> GitDiff:
    """Return changed files in the working tree, optionally vs a base ref."""
    ref_args: list[str] = []
    if base_ref:
        ref_args = [base_ref]

    # summary line
    summary = _run_git(cwd, "diff", "--shortstat", *ref_args, "--").strip()

    status_map = _get_name_status(cwd, ref_args)
    full_diff = _run_git(cwd, "diff", *ref_args, "--")
    blocks = _split_full_diff(full_diff)

    files: list[ChangedFile] = []
    for path, (status, old_path) in status_map.items():
        files.append(ChangedFile(
            path=path,
            status=status,
            old_path=old_path,
            diff=blocks.get(path, ""),
        ))

    return GitDiff(files=files, summary=summary)


def get_commit_diff(cwd: Path, commit: str) -> GitDiff:
    """Return changed files for a specific commit."""
    summary = _run_git(cwd, "show", "--shortstat", "--format=", commit).strip()
    status_map = _get_name_status(cwd, [f"{commit}^", commit])
    full_diff = _run_git(cwd, "diff", f"{commit}^", commit, "--")
    blocks = _split_full_diff(full_diff)

    files: list[ChangedFile] = []
    for path, (status, old_path) in status_map.items():
        files.append(ChangedFile(
            path=path,
            status=status,
            old_path=old_path,
            diff=blocks.get(path, ""),
        ))
    return GitDiff(files=files, summary=summary)


def is_git_repo(path: Path) -> bool:
    """Check if a directory is a git repository."""
    return (path / ".git").exists()


def get_repo_root(path: Path) -> Path | None:
    """Find the git root of a path, or return None."""
    try:
        root = _run_git(path, "rev-parse", "--show-toplevel").strip()
        return Path(root)
    except RuntimeError:
        return None
