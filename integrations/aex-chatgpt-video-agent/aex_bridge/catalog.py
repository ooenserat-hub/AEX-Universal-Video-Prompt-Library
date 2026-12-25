"""Read-only, allowlisted reader for a local AEX repository checkout.

No network access, writes, subprocesses, or code execution are performed here.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

MAX_MANIFEST_BYTES = 1024 * 1024
MAX_MANIFEST_ENTRIES = 100
MAX_SOURCE_FILE_BYTES = 1024 * 1024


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
        try:
            with self.manifest_path.open("rb") as stream:
                manifest_bytes = stream.read(MAX_MANIFEST_BYTES + 1)
            if len(manifest_bytes) > MAX_MANIFEST_BYTES:
                raise CatalogError("Source manifest exceeds the 1 MiB size limit.")
            raw = json.loads(manifest_bytes.decode("utf-8"))
        except CatalogError:
            raise
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
            raise CatalogError("Source manifest must be readable UTF-8 JSON.") from exc
        if not isinstance(raw, dict):
            raise CatalogError("Source manifest root must be an object.")
        if raw.get("schema") != "AEX-CHATGPT-VIDEO-AGENT-SOURCE-MANIFEST-V1":
            raise CatalogError("Unsupported source manifest schema.")
        if raw.get("access_mode") != "READ_ONLY":
            raise CatalogError("Source manifest must enforce READ_ONLY access.")
        self.source_repository = raw.get("source_repository")
        self.source_commit = raw.get("source_commit")
        if not isinstance(self.source_repository, str) or not self.source_repository.strip():
            raise CatalogError("Source manifest repository must be non-empty text.")
        if not isinstance(self.source_commit, str) or not self.source_commit.strip():
            raise CatalogError("Source manifest commit must be non-empty text.")
        files = raw.get("files")
        if not isinstance(files, list):
            raise CatalogError("Source manifest files must be a list.")
        if len(files) > MAX_MANIFEST_ENTRIES:
            raise CatalogError(f"Source manifest cannot contain more than {MAX_MANIFEST_ENTRIES} entries.")
        self._entries = {}
        roles = set()
        for index, item in enumerate(files):
            if not isinstance(item, dict):
                raise CatalogError(f"Source manifest entry {index} must be an object.")
            rel = item.get("path")
            if not isinstance(rel, str) or not rel.strip():
                raise CatalogError("Invalid manifest path.")
            posix = PurePosixPath(rel)
            has_windows_drive = len(rel) >= 2 and rel[0].isalpha() and rel[1] == ":"
            if (posix.is_absolute() or has_windows_drive or ".." in posix.parts
                    or "\\" in rel or rel in {".", "./"}):
                raise CatalogError(f"Unsafe manifest path: {rel}")
            role = item.get("role")
            if not isinstance(role, str) or not role.strip():
                raise CatalogError(f"Source manifest entry {index} must have a non-empty role.")
            if rel in self._entries:
                raise CatalogError(f"Duplicate manifest path: {rel}")
            if role in roles:
                raise CatalogError(f"Duplicate manifest role: {role}")
            blob_sha = item.get("git_blob_sha")
            if blob_sha is not None and (
                    not isinstance(blob_sha, str)
                    or not re.fullmatch(r"[0-9a-f]{40}", blob_sha)):
                raise CatalogError(f"Invalid Git blob SHA for {rel}.")
            self._entries[rel] = item
            roles.add(role)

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
        if not isinstance(relative_path, str) or relative_path not in self._entries:
            raise SourcePathError("Requested file is not in the source allowlist.")
        candidate = (self.root / relative_path).resolve(strict=True)
        if not candidate.is_relative_to(self.root):
            raise SourcePathError("Resolved path escapes the AEX checkout.")
        if not candidate.is_file():
            raise SourcePathError("Requested source is not a regular file.")
        return candidate, self._entries[relative_path]

    def read_text(self, relative_path: str) -> str:
        path, item = self._resolve_allowed(relative_path)
        try:
            with path.open("rb") as stream:
                data = stream.read(MAX_SOURCE_FILE_BYTES + 1)
        except OSError as exc:
            raise CatalogError(f"Source file could not be read: {relative_path}") from exc
        if len(data) > MAX_SOURCE_FILE_BYTES:
            raise CatalogError(f"Source file exceeds the 1 MiB size limit: {relative_path}")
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