# AI-Powered Code Review Tool

A desktop CLI application that analyzes code changes and generates AI-powered code reviews using static analysis (AST) and Claude AI.

## Features

- **AST-based code parsing** — detect bugs, unused variables, and patterns before sending to AI
- **AI code review** — Claude analyzes diffs for logic errors, security issues, and style
- **Git integration** — scans uncommitted changes, specific commits, or PR diffs
- **Smart caching** — SQLite caches file fingerprints so you don't re-analyze unchanged code
- **Desktop app** — PySide6 interface with review results panel
- **Fix suggestions** — AI-generated code corrections you can apply

## Requirements

- Windows 10/11
- Python 3.13
- Anthropic API key (for Claude)

## Install & Run

```bash
cd D:/AI_Code_Review
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Configuration

Create a `.env` file with your Anthropic API key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Default review settings live in `config.py`.

## Project Structure

| File | Purpose |
|------|---------|
| `main.py` | CLI entry point and desktop app launcher |
| `config.py` | Settings, API keys, paths |
| `code_analyzer.py` | AST parsing + static bug detection |
| `ai_reviewer.py` | Claude AI code review integration |
| `git_integration.py` | Git diff extraction, PR parsing |
| `review_reporter.py` | Review output formatting |