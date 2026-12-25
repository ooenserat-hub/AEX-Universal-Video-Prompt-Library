"""Read-only, allowlisted reader for a local AEX repository checkout.

No network access, writes, subprocesses, or code execution are performed here.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class CatalogError(RuntimeError):
    """Base exception for catalog failures."""


class SourcePathError(CatalogError):
    """Raised when a requested path is not allowlisted or escapes the checkout."""


class SourceIntegrityError(CatalogError):
    """Raised when a pinned Git blob SHA does not match local content."""


def git_blob_sha(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


class SourceCatalog:
    """Expose only files explicitly listed in source_manifest.json."""

    def __init__(self, repository_root: str | Path, manifest_path: str | Path):
        self.root = Path(repository_root).expanduser().resolve(strict=True)
        self.manifest_path = Path(manifest_path).expanduser().resolve(strict=True)
        raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        if raw.get("schema") != "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1":
            raise CatalogError("Unsupported source manifest schema.")
        if raw.get("access_mode") != "READ_ONLY":
            raise CatalogError("Source manifest must enforce READ_ONLY access.")
        self.source_repository = raw["source_repository"]
        self.source_commit = raw["source_commit"]
        self._entries = {}
        for item in raw.get("files", []):
            rel = item.get("path")
            if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")):
                raise CatalogError("Invalid manifest path.")
            if ".." in Path(rel).parts or "\\" in rel:
                raise CatalogError(f"Unsafe manifest path: {rel}")
            if rel in self._entries:
                raise CatalogError(f"Duplicate manifest path: {rel}")
            self._entries[rel] = item

    @property
    def source_info(self) -> dict[str, str]:
        return {
            "repository": self.source_repository,
            "commit": self.source_commit,
            "access_mode": "READ_ONLY",
        }

    def list_files(self, role: str | None = None) -> list[dict[str, Any]]:
        result = []
        for path, item in sorted(self._entries.items()):
            if role is None or item.get("role") == role:
                result.append({
                    "path": path,
                    "role": item.get("role"),
                    "pinned": bool(item.get("git_blob_sha")),
                })
        return result

    def _resolve_allowed(self, relative_path: str) -> tuple[Path, dict[str, Any]]:
        if relative_path not in self._entries:
            raise SourcePathError("Requested file is not in the source allowlist.")
        candidate = (self.root / relative_path).resolve(strict=True)
        if not candidate.is_relative_to(self.root):
            raise SourcePathError("Resolved path escapes the AEX checkout.")
        if not candidate.is_file():
            raise SourcePathError("Requested source is not a regular file.")
        return candidate, self._entries[relative_path]

    def read_text(self, relative_path: str) -> str:
        path, item = self._resolve_allowed(relative_path)
        data = path.read_bytes()
        expected = item.get("git_blob_sha")
        if expected:
            actual = git_blob_sha(data)
            if actual != expected:
                raise SourceIntegrityError(
                    f"Git blob SHA mismatch for {relative_path}: expected {expected}, got {actual}"
                )
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CatalogError(f"Source file is not UTF-8: {relative_path}") from exc

    def get_prompt(self, prompt_id: str) -> dict[str, str]:
        matches = [
            (path, item) for path, item in self._entries.items()
            if item.get("role") == prompt_id
        ]
        if len(matches) != 1:
            raise SourcePathError(f"Prompt role must resolve to exactly one file: {prompt_id}")
        path, item = matches[0]
        return {
            "id": prompt_id,
            "path": path,
            "content": self.read_text(path),
            "source_commit": self.source_commit,
            "integrity": "PINNED" if item.get("git_blob_sha") else "UNPINNED",
        }