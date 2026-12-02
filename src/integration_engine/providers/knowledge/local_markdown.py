from __future__ import annotations

from pathlib import Path


class LocalMarkdownJournalProvider:
    integration_mode = "local"

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir

    def get_entry(self, entry_id: str) -> str:
        path = self._path(entry_id)
        return path.read_text(encoding="utf-8")

    def update_entry(self, entry_id: str, content: str) -> None:
        path = self._path(entry_id)
        path.write_text(content, encoding="utf-8")

    def _path(self, entry_id: str) -> Path:
        safe = entry_id.replace("..", "").replace("/", "_")
        return self.base_dir / f"{safe}.md"
