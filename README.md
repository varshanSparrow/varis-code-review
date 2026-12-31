# V.A.R.I.S. Code Review Tool

An AI-powered code review tool that combines **static AST analysis** with **LLM-based review** via OpenRouter. Built for developers who want automated, intelligent code feedback on their changes.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-alpha-orange.svg)

---

## Features

| Feature | Description |
|---------|-------------|
| **Static Analysis** | AST-based detection of unused imports, unused variables, bare `except:` clauses |
| **AI Review** | Sends git diffs to LLMs (GPT-4o-mini, Claude, etc.) via OpenRouter |
| **Multi-format Output** | Text (terminal), JSON, HTML reports |
| **Git Integration** | Reviews working tree changes or diffs against any base ref |
| **CLI Interface** | Simple `review` and `scan` commands |

---

## Quick Start

### 1. Install
```bash
git clone https://github.com/yourusername/varis-code-review.git
cd varis-code-review
pip install -e .[dev]
```

### 2. Configure API Key
Create `.env` file:
```bash
cp .env.example .env
# Edit .env and add your OpenRouter key
```
```env
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxx
REVIEW_MODEL=openai/gpt-4o-mini
```
Get a key at [openrouter.ai/keys](https://openrouter.ai/keys)

### 3. Run Review
```bash
# Review uncommitted changes
code-review review

# Review against main branch
code-review review --base main

# HTML report for sharing
code-review review --format html
# Opens review_results.html
```

---

## Commands

### `code-review review` — Review Git Changes
```bash
code-review review [REPO_PATH] [OPTIONS]

Options:
  --base REF       Base ref for diff (e.g., main, HEAD~1)
  --format FORMAT  Output: text, json, html (default: text)
  --save PATH      Save report to file
```

### `code-review scan` — Quick Static Analysis
```bash
code-review scan [DIRECTORY]

Scans Python files for issues without git or AI.
```

---

## Example Output

### Terminal (Text)
```
============================================================
AI CODE REVIEW RESULTS
============================================================

Files reviewed: 3
Static issues:  0
AI comments:    8

------------------------------------------------------------
FILE: src/auth.py
------------------------------------------------------------
  Static Analysis Issues: none
  AI Review Comments:
    [MEDIUM] security (line 42): Password logged in plaintext
        -> Remove password from log statement
    [LOW] style (line 15): Unused import 'os'
        -> Remove unused import 'os'
  Summary: Good structure but security issue on line 42.
```

### HTML Report
Open `review_results.html` in browser for a styled, shareable report with color-coded severity levels.

---

## Project Structure
```
varis-code-review/
├── main.py              # CLI entry point
├── ai_reviewer.py       # OpenRouter AI integration
├── code_analyzer.py     # AST static analysis engine
├── config.py            # Settings & .env loader
├── git_integration.py   # Git diff extraction
├── review_reporter.py   # Text/JSON/HTML formatters
├── tests/               # Unit tests
├── .env.example         # Template for API keys
├── pyproject.toml       # Package config
└── README.md
```

---

## Static Analysis Rules

| Rule | Severity | Description |
|------|----------|-------------|
| Unused import | Low | Imported but never referenced |
| Unused variable | Low | Assigned but never read (ignores `_*`) |
| Bare `except:` | Medium | Catches `KeyboardInterrupt`, `SystemExit` |
| Module constants | — | Exported config vars excluded from unused checks |

---

## AI Review Categories

The AI reviewer evaluates diffs across:
- **Bugs** — Logic errors, edge cases
- **Security** — Secrets, injection, auth issues
- **Style** — Naming, formatting, conventions
- **Performance** — Complexity, redundant work
- **Maintainability** — Coupling, clarity, docs

---

## Configuration

Environment variables (`.env`):
```env
OPENROUTER_API_KEY=sk-or-v1-...    # Required for AI review
REVIEW_MODEL=openai/gpt-4o-mini    # Any OpenRouter model
MAX_FILE_SIZE_KB=500               # Skip large files
DEFAULT_OUTPUT_FORMAT=text         # text|json|html
```

---

## Development

```bash
# Install dev dependencies
pip install -e .[dev]

# Run tests
pytest

# Format code
black .
ruff check .

# Type check
mypy .
```

---

## Known Limitations

- AI reviewer may hallucinate (false positives) — always verify suggestions
- Static analysis Python-only (JS/TS planned)
- Large repos: scan skips files >500KB

---

## License

MIT © 2024 varshanSparrow

---

## Contributing

1. Fork the repo
2. Create feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing`)
5. Open Pull Request