# AEX ChatGPT Video Agent — Phase 5: Local Media Generation

## Scope

Phase 5 adds real, local media execution to the MCP bridge:

- Image, video, and audio generation through a local ComfyUI-compatible API.
- Workflow templates are JSON API workflows exported from ComfyUI.
- Prompt, negative-prompt, and seed bindings are applied by the bridge.
- Generated files are downloaded from the local ComfyUI instance into the project workspace and registered against their scene.
- FFmpeg normalizes and assembles scene videos into an MP4. Scene audio is included only when every scene in the edit sequence has a registered audio asset; otherwise the export is explicitly marked silent.
- Generation is blocked unless the project and scene have passed the existing explicit approval gate.
- No remote provider, upload, publication, or paid API is used.

## Local prerequisites

1. Python 3.11+ and the existing project dependencies.
2. A local ComfyUI installation running on the same machine as the MCP bridge.
3. Locally installed ComfyUI models and any custom nodes required by the selected workflow.
4. FFmpeg available on PATH for MP4 assembly.

The bridge does not install models or custom nodes. Their licenses, compatibility, disk usage, and hardware requirements must be checked independently.

## Environment

- AEX_WORKSPACE_PATH: local production workspace; defaults to workspaces/.
- AEX_WORKFLOW_DIR: directory containing trusted workflow JSON templates; defaults to the integration workflows/ directory.
- AEX_COMFYUI_URL: local ComfyUI URL; defaults to http://127.0.0.1:8188.

The ComfyUI endpoint is restricted to localhost or a loopback IP, HTTP only, without credentials, path, query, fragment, proxy use, or redirects. Remote ComfyUI endpoints are intentionally rejected.

## Workflow template format

Each file is <workflow_name>.json. Workflow names may contain only letters, digits, underscore, dot, and hyphen.

Example wrapper:

    {
      "schema": "AEX-COMFYUI-WORKFLOW-V1",
      "media_kind": "image",
      "workflow": {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "YOUR_LOCAL_CHECKPOINT.safetensors"}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": "positive prompt", "clip": ["4", 1]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "negative prompt", "clip": ["4", 1]}},
        "7": {"class_type": "EmptyLatentImage", "inputs": {"width": 1024, "height": 1024, "batch_size": 1}},
        "3": {"class_type": "KSampler", "inputs": {"seed": 1, "steps": 25, "cfg": 7, "sampler_name": "euler", "scheduler": "normal", "denoise": 1, "model": ["4", 0], "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "AEX", "images": ["8", 0]}}
      },
      "bindings": {
        "positive_prompt": {"node_id": "5", "input": "text"},
        "negative_prompt": {"node_id": "6", "input": "text"},
        "seed": {"node_id": "3", "input": "seed"}
      }
    }

This is a template example, not a bundled model. Replace the checkpoint with a model already installed in your local ComfyUI instance. For video and audio, export an API-format workflow with the appropriate local nodes and set media_kind to video or audio. The workflow must expose a positive_prompt binding and save its outputs through ComfyUI output nodes. Video outputs must use .mp4, .webm, .mkv, .mov, or .gif; audio outputs must use .wav, .mp3, .flac, .ogg, or .m4a.

## MCP execution sequence

1. Create a project and add scenes.
2. Save story, references, scene prompts, and edit plan.
3. Call aex_request_generation_approval.
4. Record the explicit APPROVE GENERATION phrase using aex_record_generation_approval.
5. Start ComfyUI locally with the matching workflow and model.
6. Call aex_generate_scene_asset for each approved scene and media kind.
7. Call aex_render_project_video after each scene has a registered video asset.
8. Inspect the MP4 and any audio output before marking project QC as passed.

Generation outputs are stored under <workspace>/<project_id>/assets/. Final MP4 exports are stored under <workspace>/<project_id>/exports/. Export filenames are unique; existing outputs are not overwritten.

## Safety and known boundaries

- The AEX source catalog remains read-only.
- The local engine never invokes a remote generation API.
- ComfyUI workflow JSON is treated as data and is never executed as Python or shell code.
- FFmpeg is invoked with an argument array, not through a shell.
- Asset paths are checked against the project workspace before rendering.
- The bridge cannot prove that a local model is installed, licensed, suitable, or capable of producing a requested quality until a real local workflow is run.
- Audio is optional; the current renderer includes it only if every scene in the edit sequence has a registered audio asset. Otherwise it emits a silent MP4 and reports OMITTED_INCOMPLETE_SCENE_AUDIO.
- Model installation, custom-node installation, GPU compatibility, and visual/audio quality remain machine-specific acceptance checks.

## Tests

Run:

    python -m unittest discover -s tests -v

The offline tests use a loopback fake ComfyUI server to exercise queueing, polling, output download, prompt binding, and asset registration. FFmpeg invocation is tested with a controlled subprocess stub. A separate real-model smoke test requires ComfyUI, a compatible local model/workflow, and FFmpeg on the target machine.


## Android / Termux validation note

Android/Termux is not yet a supported, fully validated ComfyUI deployment target. On an ARM64 Termux device, FFmpeg rendering has been exercised with real local inputs and produced a decodable H.264/AAC MP4. The ComfyUI service and model runtime were not present during that validation.

The pinned MCP SDK dependency also pulls pydantic-core. On Termux, pip may need to build pydantic-core from source instead of using a platform wheel; that build requires a compatible Rust toolchain and Maturin. Confirm those prerequisites before attempting the full MCP server installation. A successful FFmpeg test alone does not establish that ComfyUI, PyTorch, or a video model can run on the device.

For practical local generation, validate the target machine's supported Python/PyTorch stack, available memory, GPU backend, model license, and model-specific storage requirements before downloading models. Do not treat model download or installation as part of this bridge's automatic setup.
