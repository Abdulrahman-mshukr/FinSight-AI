# Part 02 — Development Environment / Repository Foundation

**Status:** In progress. This document records the local foundation created without downloading or installing third-party components.

## Existing environment retained

- Windows and Visual Studio Code workspace at `D:\FinSight AI`.
- Python 3.12.10 in `.venv` and pip 25.0.1.
- Git 2.30.0 for local version control.
- Existing VS Code Python and Pylance configuration retained.

## Foundation created by this part

- Git repository initialised on `main`; no commit is created until the user supplies a project-local Git identity.
- Project metadata in `pyproject.toml`; no runtime or development dependencies are declared or installed at this stage.
- Repository safety rules in `.gitignore` and `.gitattributes`.
- UTF-8 and editor consistency rules in `.editorconfig`.
- Non-secret local environment template in `.env.example`.
- Locale contract for British English and Modern Standard Arabic in `config/i18n/locales.json`.
- System-font and type-scale tokens in `config/ui/typography.json`.
- Standard-library-only tests under `tests/foundation/`.

## Deferred by explicit user instruction

FastAPI, Pydantic, SQLAlchemy, Alembic, pytest, data-science libraries, JavaScript tooling, database software, fonts, model runtimes, extensions, containers and every other downloadable or installable component remain deferred. No network installation is part of this foundation batch.

## Verification

Run the tests with the existing Python executable:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

The tests use Python's standard library only. They do not require pytest or network access.
