from __future__ import annotations

import base64
from typing import Any

import httpx

from integration_engine.policies.security import SecurityPolicy


class GitHubMarkdownJournalProvider:
    integration_mode = "live"

    def __init__(
        self,
        repo: str,
        token: str,
        policy: SecurityPolicy,
        branch: str = "main",
        path_prefix: str = "journals",
        allow_write: bool = False,
        api_base: str = "https://api.github.com",
    ) -> None:
        policy.assert_safe_url(api_base)
        self._repo = repo
        self._branch = branch
        self._path_prefix = path_prefix.strip("/")
        self._allow_write = allow_write
        self._client = httpx.Client(
            base_url=api_base,
            timeout=15.0,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

    def get_entry(self, entry_id: str) -> str:
        path = self._entry_path(entry_id)
        payload = self._read_file(path)
        encoded = payload.get("content")
        if not isinstance(encoded, str):
            raise ValueError(f"GitHub content missing for {path}")
        normalized = encoded.replace("\n", "")
        decoded = base64.b64decode(normalized)
        return decoded.decode("utf-8")

    def update_entry(self, entry_id: str, content: str) -> None:
        if not self._allow_write:
            raise PermissionError("GitHub journal updates are disabled by policy")

        path = self._entry_path(entry_id)
        existing = self._read_file(path)
        sha = existing.get("sha")
        if not isinstance(sha, str) or not sha:
            raise ValueError(f"GitHub SHA missing for {path}")

        encoded = base64.b64encode(content.encode("utf-8")).decode("utf-8")
        body: dict[str, Any] = {
            "message": f"update journal {entry_id}",
            "content": encoded,
            "sha": sha,
            "branch": self._branch,
        }
        response = self._client.put(f"/repos/{self._repo}/contents/{path}", json=body)
        response.raise_for_status()

    def _read_file(self, path: str) -> dict[str, Any]:
        response = self._client.get(f"/repos/{self._repo}/contents/{path}", params={"ref": self._branch})
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("unexpected GitHub content response")
        return payload

    def _entry_path(self, entry_id: str) -> str:
        safe = entry_id.replace("..", "").replace("/", "_")
        suffix = f"{safe}.md"
        if self._path_prefix:
            return f"{self._path_prefix}/{suffix}"
        return suffix
