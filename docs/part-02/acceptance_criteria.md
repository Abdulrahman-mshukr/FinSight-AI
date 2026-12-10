# Part 02 — Acceptance Criteria

| ID | Acceptance condition | Evidence |
|---|---|---|
| P02-AC-01 | Existing Python 3.12.10 environment and VS Code configuration are retained. | Baseline audit and environment checks |
| P02-AC-02 | A local Git repository exists on branch `main`; no global Git identity is changed. | `git branch --show-current` and Git config scope |
| P02-AC-03 | Secrets, virtual environments, local data, model files, backups and generated archives are excluded from Git. | `.gitignore` and `git check-ignore` |
| P02-AC-04 | UTF-8 and consistent line-ending/editor rules are defined. | `.editorconfig` and `.gitattributes` |
| P02-AC-05 | Project metadata declares Python compatibility and no unapproved third-party dependencies. | `pyproject.toml` and `tomllib` check |
| P02-AC-06 | `en-GB` LTR and Modern Standard Arabic `ar` RTL contracts are defined. | `config/i18n/locales.json` |
| P02-AC-07 | Arabic-Indic digits are used for Arabic presentation and Western digits for English presentation; numeric runs remain LTR-isolated. | Locale contract and standard-library tests |
| P02-AC-08 | Readable system font stacks, a 16px body baseline and a 14px minimum are documented. | `config/ui/typography.json` |
| P02-AC-09 | Foundation tests run using Python standard library without pytest or network access. | `unittest` results |
| P02-AC-10 | Existing Part 01 documents and evidence archives are preserved. | Dated backup manifest and SHA256 checks |

## Explicit deferrals

- No third-party Python package, JavaScript package, database, font, model, extension, container or external tool is downloaded or installed.
- No product `src/` or `frontend/` implementation is created prematurely.
- No first Git commit is made until the user provides a project-local Git name and email.
- No database server or model runtime is configured in Part 02.
