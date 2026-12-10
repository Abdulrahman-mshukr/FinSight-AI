from __future__ import annotations

import hashlib
from pathlib import Path

from .contracts import PromptDescriptor


class PromptRegistryError(ValueError):
    pass


class PromptRegistry:
    """Read-only, content-addressed prompt catalogue; files are never rewritten here."""

    def __init__(self, prompt_root: str | Path) -> None:
        self.root = Path(prompt_root).resolve()
        if not self.root.exists():
            raise PromptRegistryError("prompt root does not exist")

    def load(self, descriptor: PromptDescriptor) -> str:
        target = (self.root / descriptor.template_relative_path).resolve()
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise PromptRegistryError("prompt path escapes configured prompt root") from exc
        if not target.is_file():
            raise PromptRegistryError("prompt template file does not exist")
        content = target.read_text(encoding="utf-8")
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        if digest.lower() != descriptor.content_sha256.lower():
            raise PromptRegistryError("prompt content hash does not match descriptor")
        if not content.strip():
            raise PromptRegistryError("prompt template is empty")
        return content

    def verify(self, descriptor: PromptDescriptor) -> bool:
        try:
            self.load(descriptor)
            return True
        except PromptRegistryError:
            return False
