"""Local-only media generation through a ComfyUI-compatible API.

Workflow templates are JSON files stored under AEX_WORKFLOW_DIR. The engine
never contacts a remote provider and never executes workflow Python/code.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler, ProxyHandler
from ipaddress import ip_address

from .production import InvalidProjectData, ProjectNotFound


class GenerationError(RuntimeError):
    """A local media generation or artifact retrieval failure."""


MAX_WORKFLOW_BYTES = 16 * 1024 * 1024
MAX_OUTPUT_BYTES = 2 * 1024 * 1024 * 1024
ALLOWED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_VIDEO_SUFFIXES = {".mp4", ".webm", ".mkv", ".mov", ".gif"}
ALLOWED_AUDIO_SUFFIXES = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise GenerationError("ComfyUI redirects are disabled for local-only execution.")


_LOCAL_OPENER = build_opener(ProxyHandler({}), _NoRedirect)


def _local_comfyui_url() -> str:
    raw = os.environ.get("AEX_COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
    parsed = urlsplit(raw)
    if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password:
        raise GenerationError("AEX_COMFYUI_URL must be an unauthenticated local HTTP URL.")
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise GenerationError("AEX_COMFYUI_URL must contain only scheme, host, and optional port.")
    host = parsed.hostname.casefold()
    try:
        is_loopback = ip_address(host).is_loopback
    except ValueError:
        is_loopback = host == "localhost"
    if not is_loopback:
        raise GenerationError("Remote ComfyUI hosts are disabled; use localhost or a loopback IP.")
    return raw


def _safe_name(value: str, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}", value):
        raise InvalidProjectData(f"{field} must be a simple filename without path separators.")
    return value


class ComfyUIClient:
    def __init__(self, base_url: str | None = None, timeout_seconds: int = 30):
        self.base_url = (base_url or _local_comfyui_url()).rstrip("/")
        parsed = urlsplit(self.base_url)
        try:
            loopback = ip_address(parsed.hostname or "").is_loopback
        except ValueError:
            loopback = (parsed.hostname or "").casefold() == "localhost"
        if parsed.scheme != "http" or not loopback or parsed.username or parsed.password:
            raise GenerationError("ComfyUI client only supports unauthenticated loopback HTTP.")
        self.timeout_seconds = timeout_seconds

    def _json(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=data,
            headers={"Accept": "application/json", **({"Content-Type": "application/json"} if data else {})},
            method=method,
        )
        try:
            with _LOCAL_OPENER.open(request, timeout=self.timeout_seconds) as response:
                body = response.read(8 * 1024 * 1024 + 1)
            if len(body) > 8 * 1024 * 1024:
                raise GenerationError("ComfyUI response exceeded the 8 MiB limit.")
            result = json.loads(body.decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GenerationError(f"ComfyUI {method} {path} failed: {exc}") from exc
        if not isinstance(result, dict):
            raise GenerationError("ComfyUI returned an unexpected JSON response.")
        return result

    def queue(self, workflow: dict[str, Any]) -> str:
        result = self._json("POST", "/prompt", {"prompt": workflow, "client_id": uuid.uuid4().hex})
        prompt_id = result.get("prompt_id")
        if not isinstance(prompt_id, str) or not re.fullmatch(r"[A-Fa-f0-9-]{1,80}", prompt_id):
            raise GenerationError(f"ComfyUI rejected the workflow: {result.get('error', 'missing prompt_id')}")
        return prompt_id

    def wait_for_outputs(self, prompt_id: str, timeout_seconds: int = 3600) -> dict[str, Any]:
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            history = self._json("GET", "/history/" + prompt_id)
            item = history.get(prompt_id)
            if isinstance(item, dict):
                status = item.get("status", {})
                if isinstance(status, dict) and status.get("status_str") == "error":
                    raise GenerationError("ComfyUI reported a workflow execution error.")
                if isinstance(status, dict) and status.get("completed") is True and not item.get("outputs"):
                    raise GenerationError("ComfyUI completed without producing output files.")
                outputs = item.get("outputs")
                if isinstance(outputs, dict) and outputs:
                    return outputs
            time.sleep(1)
        raise GenerationError(f"ComfyUI generation timed out after {timeout_seconds} seconds.")

    def download_output(self, item: dict[str, Any], destination: Path) -> int:
        filename = item.get("filename")
        subfolder = item.get("subfolder", "")
        output_type = item.get("type", "output")
        if not isinstance(filename, str) or Path(filename).name != filename or "\\" in filename or filename in {"", ".", ".."}:
            raise GenerationError("ComfyUI returned an unsafe output filename.")
        if not isinstance(subfolder, str) or "\\" in subfolder or Path(subfolder).is_absolute() or ".." in Path(subfolder).parts:
            raise GenerationError("ComfyUI returned an unsafe output subfolder.")
        if output_type not in {"output", "temp"}:
            raise GenerationError("ComfyUI returned an unsupported output type.")
        query = urlencode({"filename": filename, "subfolder": subfolder, "type": output_type})
        request = Request(self.base_url + "/view?" + query, headers={"Accept": "application/octet-stream"})
        total = 0
        try:
            with _LOCAL_OPENER.open(request, timeout=self.timeout_seconds) as response, destination.open("xb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_OUTPUT_BYTES:
                        raise GenerationError("Generated asset exceeds the 2 GiB output limit.")
                    output.write(chunk)
        except (HTTPError, URLError, TimeoutError, OSError, GenerationError) as exc:
            destination.unlink(missing_ok=True)
            raise GenerationError(f"Could not retrieve ComfyUI output: {exc}") from exc
        if total == 0:
            destination.unlink(missing_ok=True)
            raise GenerationError("ComfyUI returned an empty output file.")
        return total


class LocalMediaGenerationEngine:
    def __init__(self, workspace):
        self.workspace = workspace
        self.root = workspace.root

    def _workflow_config(self, workflow_name: str, media_kind: str) -> dict[str, Any]:
        name = _safe_name(workflow_name, "workflow_name")
        workflow_root = Path(os.environ.get("AEX_WORKFLOW_DIR", Path(__file__).resolve().parents[1] / "workflows")).expanduser().resolve()
        path = (workflow_root / (name + ".json")).resolve()
        if not path.is_relative_to(workflow_root) or not path.is_file():
            raise GenerationError(f"Workflow template not found: {name}.json")
        if path.stat().st_size > MAX_WORKFLOW_BYTES:
            raise GenerationError("Workflow template exceeds the 16 MiB limit.")
        try:
            config = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GenerationError("Workflow template must be valid UTF-8 JSON.") from exc
        if not isinstance(config, dict) or config.get("schema") != "AEX-COMFYUI-WORKFLOW-V1":
            raise GenerationError("Unsupported workflow template schema.")
        if config.get("media_kind") != media_kind:
            raise GenerationError("Workflow media_kind does not match the requested asset.")
        if not isinstance(config.get("workflow"), dict) or not isinstance(config.get("bindings"), dict):
            raise GenerationError("Workflow template must contain workflow and bindings objects.")
        return config

    @staticmethod
    def _apply_binding(workflow: dict[str, Any], binding: Any, value: Any, label: str, required: bool = False) -> None:
        if not isinstance(binding, dict):
            if required:
                raise GenerationError(f"Workflow is missing the required {label} binding.")
            return
        node_id, input_name = binding.get("node_id"), binding.get("input")
        if not isinstance(node_id, str) or not isinstance(input_name, str):
            raise GenerationError(f"Invalid {label} binding.")
        node = workflow.get(node_id)
        if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict) or input_name not in node["inputs"]:
            raise GenerationError(f"{label} binding does not match the workflow node.")
        if value is not None:
            node["inputs"][input_name] = value

    def generate_scene_asset(self, project_id: str, scene_number: int, media_kind: str,
                             workflow_name: str, timeout_seconds: int = 3600) -> dict[str, Any]:
        if media_kind not in {"image", "video", "audio"}:
            raise InvalidProjectData("media_kind must be image, video, or audio.")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 10 <= timeout_seconds <= 7200:
            raise InvalidProjectData("timeout_seconds must be between 10 and 7200.")
        project = self.workspace.get_project(project_id)
        if project["status"] != "approved_for_generation" or not project["approval"]["generation"]:
            raise GenerationError("Generation requires recorded project-level approval.")
        scene = next((s for s in project["scenes"] if s["scene_number"] == scene_number), None)
        if scene is None:
            raise ProjectNotFound(f"Scene not found: {scene_number}")
        if scene["status"] not in {"approved_for_generation", "generated"}:
            raise GenerationError("Scene is not approved or already in its generation stage.")
        prompt_field = {"image": "image_prompt", "video": "video_prompt", "audio": "audio_prompt"}[media_kind]
        prompt = scene.get(prompt_field)
        if not prompt:
            raise GenerationError(f"Scene {scene_number} has no {media_kind} prompt.")
        config = self._workflow_config(workflow_name, media_kind)
        workflow = json.loads(json.dumps(config["workflow"]))
        bindings = config["bindings"]
        self._apply_binding(workflow, bindings.get("positive_prompt"), prompt, "positive_prompt", required=True)
        self._apply_binding(workflow, bindings.get("negative_prompt"), scene.get("negative_prompt"), "negative_prompt")
        seed_binding = bindings.get("seed")
        if seed_binding:
            self._apply_binding(workflow, seed_binding, int.from_bytes(os.urandom(4), "big"), "seed")
        client = ComfyUIClient()
        prompt_id = client.queue(workflow)
        outputs = client.wait_for_outputs(prompt_id, timeout_seconds)
        allowed = {"image": ALLOWED_IMAGE_SUFFIXES, "video": ALLOWED_VIDEO_SUFFIXES,
                   "audio": ALLOWED_AUDIO_SUFFIXES}[media_kind]
        output_items = []
        for node_id, node_output in outputs.items():
            if not isinstance(node_output, dict):
                continue
            keys = {"image": ("images",), "video": ("videos", "gifs", "images"),
                    "audio": ("audio", "audios")}[media_kind]
            for key in keys:
                entries = node_output.get(key, [])
                if isinstance(entries, list):
                    output_items.extend(x for x in entries if isinstance(x, dict))
        if not output_items:
            raise GenerationError(f"ComfyUI completed but returned no {media_kind} outputs.")
        target = self.root / project_id / "assets" / f"scene-{scene_number:04d}"
        target.mkdir(parents=True, exist_ok=True)
        target = target.resolve()
        if not target.is_relative_to(self.root):
            raise GenerationError("Scene asset directory resolves outside the workspace.")
        created = []
        for index, item in enumerate(output_items, start=1):
            original = item.get("filename", "")
            suffix = Path(original).suffix.lower()
            if suffix not in allowed:
                continue
            filename = f"{media_kind}-{uuid.uuid4().hex[:12]}{suffix}"
            destination = target / filename
            size = client.download_output(item, destination)
            relative = destination.relative_to(self.root).as_posix()
            try:
                self.workspace.register_generated_scene_asset(
                    project_id, scene_number, media_kind, relative,
                    f"Generated locally by ComfyUI workflow {workflow_name}; prompt_id={prompt_id}",
                )
            except Exception:
                destination.unlink(missing_ok=True)
                raise
            created.append({"path": relative, "bytes": size, "media_kind": media_kind})
        if not created:
            raise GenerationError(f"ComfyUI outputs did not contain an allowed {media_kind} file type.")
        self.workspace.record_scene_status(project_id, scene_number, "generated",
                                           f"Generated {len(created)} local {media_kind} asset(s).")
        return {"project_id": project_id, "scene_number": scene_number, "workflow": workflow_name,
                "provider": "local_comfyui", "prompt_id": prompt_id, "assets": created,
                "execution_status": "COMPLETED"}
