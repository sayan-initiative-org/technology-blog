# Optimization Rules Reference

Before/after examples for each optimization pass, calibrated for
Claude Code instruction files (CLAUDE.md, slash commands, project docs).

---

## Pass 1 — Filler removal

**Before (19 tokens):**
> Please make sure to always read the existing code structure before making
> any changes to a file.

**After (9 tokens):**
> Read existing code structure before editing any file.

**Saving: ~53%**

---

## Pass 2 — Redundant rule merging

**Before (two rules, ~28 tokens):**
> - Always use type hints in Python functions.
> - When writing Python code, include type annotations on all function parameters
>   and return values.

**After (one rule, ~10 tokens):**
> - Use type hints on all Python function parameters and return values.

**Saving: ~64%**

---

## Pass 3 — Example compression

**Before (three examples, ~70 tokens):**
> Example: if the user asks to add a new API endpoint, first read the existing
> router file. Example: if the user asks to add a new database model, first read
> the existing models file. Example: if the user asks to add a new service, first
> read the existing services directory.

**After (pattern + one example, ~22 tokens):**
> For any "add new [X]" task, read the existing [X] file or directory first.
> Example: new endpoint → read router file first.

**Saving: ~69%**

---

## Pass 4 — Prose to directive

**Before (~55 tokens):**
> When you are working on a task that involves multiple files, you should think
> carefully about the order in which you make changes. It is usually best to
> start with the lowest-level modules and work your way up to the higher-level
> ones, since this helps avoid situations where you are editing a file that
> depends on something you have not yet updated.

**After (~18 tokens):**
> For multi-file tasks:
> - Edit low-level modules before high-level ones
> - Update dependencies before dependents

**Saving: ~67%**

---

## Pass 5 — Meta-commentary removal

**Before (~30 tokens):**
> ## Most important rule
> This is the most critical convention in this codebase. Always follow it.
> Never write functions longer than 50 lines.

**After (~8 tokens):**
> ## Function length
> Maximum 50 lines per function.

**Saving: ~73%**

---

## Combined savings benchmarks

| Optimization pass      | Typical saving |
|------------------------|----------------|
| Filler removal         | 10–20%         |
| Rule deduplication     | 5–15%          |
| Example compression    | 20–40%         |
| Prose → directives     | 30–50%         |
| Meta-commentary removal| 10–25%         |
| **Full pass (all)**    | **35–60%**     |

---

## CLAUDE.md before/after (full example)

### Before (~420 tokens):

```markdown
# My Project

This CLAUDE.md file contains important instructions for Claude when working on
this project. Please read it carefully before starting any task.

## About the project
This project is a FastAPI backend service that provides REST APIs for a React
frontend. It uses PostgreSQL as the database and Redis for caching.

## Code conventions
When you are writing Python code for this project, please make sure to always
use type hints. This is very important. Also, please make sure to write docstrings
for all public functions and classes. When writing tests, make sure to use pytest
and always include both happy path and error cases.

## Things to avoid
Please do not modify the alembic migration files directly. These are automatically
generated and should not be edited by hand. Also, please do not install new
packages without first checking if there is already a package that does the same
thing installed. Finally, please always run the linter before finishing a task.

## File structure
The main application code is in the app/ directory. Tests are in tests/. The
alembic migration files are in alembic/. Configuration files are in the root.
```

### After (~140 tokens):

```markdown
# My Project

FastAPI backend + React frontend. PostgreSQL + Redis.

## Conventions
- Type hints on all Python functions
- Docstrings on all public functions and classes
- Tests: pytest, include happy path + error cases

## Do not
- Edit alembic/ migration files (auto-generated)
- Add packages without checking existing deps
- Finish a task without running the linter

## Layout
app/ — source | tests/ — tests | alembic/ — migrations | root — config
```

**Saving: ~67%**
