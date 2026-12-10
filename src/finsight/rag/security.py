from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


class DocumentSecurityError(ValueError):
    """A document failed a local safety or integrity check."""


@dataclass(frozen=True)
class DocumentFileInfo:
    path: Path
    extension: str
    size_bytes: int
    sha256: str
    media_type: str


_ALLOWED_TYPES = {".pdf": "application/pdf", ".txt": "text/plain", ".md": "text/markdown"}
_INJECTION_PATTERNS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    r"\bignore\s+(all\s+)?(previous|prior|above)\s+instructions\b",
    r"\b(disregard|override)\s+(the\s+)?(system|developer|previous)\s+(prompt|instructions)\b",
    r"\b(reveal|print|exfiltrate)\s+(the\s+)?(system\s+prompt|secrets?|credentials|api\s+keys)\b",
    r"\b(system|developer)\s+prompt\s*:",
    r"\bdo\s+not\s+follow\s+(the\s+)?(user|system)\b",
    r"تجاهل\s+(كل\s+)?التعليمات",
    r"اكشف\s+(التعليمات|الأسرار|كلمات المرور)",
    r"تعليمات\s+النظام\s*:",
))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_document_file(
    path: str | Path, *, max_bytes: int = 20 * 1024 * 1024,
    allowed_extensions: set[str] | None = None,
) -> DocumentFileInfo:
    candidate = Path(path).expanduser()
    if candidate.is_symlink():
        raise DocumentSecurityError("Symbolic links are not accepted as document inputs")
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise DocumentSecurityError("Document path does not resolve to an existing file") from exc
    if not resolved.is_file():
        raise DocumentSecurityError("Document input must be a regular file")
    extension = resolved.suffix.lower()
    allowed = allowed_extensions or set(_ALLOWED_TYPES)
    if extension not in allowed or extension not in _ALLOWED_TYPES:
        raise DocumentSecurityError(f"Unsupported document extension: {extension or '<none>'}")
    size = resolved.stat().st_size
    if size <= 0:
        raise DocumentSecurityError("Empty documents are not accepted")
    if not isinstance(max_bytes, int) or max_bytes <= 0:
        raise DocumentSecurityError("max_bytes must be a positive integer")
    if size > max_bytes:
        raise DocumentSecurityError(f"Document exceeds the {max_bytes}-byte size limit")
    with resolved.open("rb") as stream:
        prefix = stream.read(8)
    if extension == ".pdf" and not prefix.startswith(b"%PDF-"):
        raise DocumentSecurityError("PDF extension does not match the file signature")
    if extension in {".txt", ".md"}:
        try:
            raw = resolved.read_bytes()
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise DocumentSecurityError("Text documents must be valid UTF-8") from exc
        if "\x00" in text:
            raise DocumentSecurityError("Text document contains NUL characters")
    return DocumentFileInfo(
        path=resolved, extension=extension, size_bytes=size,
        sha256=sha256_file(resolved), media_type=_ALLOWED_TYPES[extension],
    )


def detect_prompt_injection(text: str) -> bool:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def sanitize_untrusted_text(text: str) -> tuple[str, bool]:
    """Remove instruction-like lines from model context, retaining a warning marker."""
    output: list[str] = []
    detected = False
    for line in text.splitlines():
        if any(pattern.search(line) for pattern in _INJECTION_PATTERNS):
            detected = True
            output.append("[UNTRUSTED DOCUMENT INSTRUCTION OMITTED]")
        else:
            output.append(line)
    return "\n".join(output).strip(), detected
