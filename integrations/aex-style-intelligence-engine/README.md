# AEX Style Intelligence Engine

A separate, local-first extension for the AEX ChatGPT Video Agent. This directory is intentionally isolated from the existing prompt library and production workspace.

## Goal

Analyze a small set of user-authorized reference videos, derive measurable style characteristics, combine those measurements with human/ChatGPT visual review, and produce an original edit plan for user-owned raw footage. The system must learn style attributes, not copy shots, scripts, logos, music, or distinctive protected expression from reference works.

## Integration status

This is a new development branch. It is not merged into `main`, deployed, connected to a ChatGPT custom MCP endpoint, or executed against user media.

The existing AEX bridge currently provides:
- an allowlisted, read-only prompt source catalog;
- local production-project orchestration and approval records;
- local JSON workspace storage and export manifests.

The existing bridge does not yet provide media generation, reference-video analysis, FFmpeg rendering, Whisper transcription, or ChatGPT account registration.

## Proposed workflow

1. **Workspace intake** — register raw footage and up to five reference videos using workspace-relative paths. Never overwrite source media.
2. **Reference selection** — user selects up to three references for analysis.
3. **Technical analysis** — use local `ffprobe` and `ffmpeg` to inspect duration, frame rate, aspect ratio, audio streams, shot boundaries, and sampled frames.
4. **Style profile** — record measurable observations such as average shot duration, cut density, aspect ratio, pacing, luminance/color summaries, subtitle presence when detectable, and audio characteristics. Unknown values remain unknown.
5. **AI-assisted interpretation** — ChatGPT reviews sampled frames and analysis JSON supplied in the conversation, then proposes an original Style DNA profile. This step is not falsely described as a local AI model.
6. **Edit planning** — generate a structured edit decision list (EDL) with source ranges, scene order, transitions, audio notes, and target format.
7. **Rendering** — execute a local FFmpeg renderer; Remotion or HyperFrames may be evaluated as optional graphics adapters, not mandatory duplicate renderers.
8. **Audio** — Whisper is an optional local transcription adapter; it is not required for basic video assembly.
9. **QC and export** — verify file existence, codec, duration, dimensions, frame rate, audio stream, decode integrity, and user-defined visual checks before marking export complete.

## Proposed workspace layout

```text
AEX-Style-Intelligence-Workspace/
  Raw_Footage/
  References/
  Assets/
  Analysis/
  Style_DNA/
  Scripts/
  Edit_Plan/
  Working_Files/
  Export/
  QC_Reports/
```

## Safety and execution rules

- Local-first; no upload or external media transfer by default.
- No paid provider, API, account, or cloud service is enabled by this extension.
- Do not download a reference unless the user has the right to use it and explicitly requests retrieval.
- Never modify or delete raw footage or existing AEX project records.
- Write generated files only under a dedicated output/workspace directory.
- Never copy a reference video or reproduce its exact sequence; derive general style attributes and create original edits.
- No publishing, deployment, merge to `main`, or paid usage without separate explicit approval.
- All subprocess calls must use argument arrays (never shell interpolation), bounded timeouts, and validated workspace-relative paths.
- Missing tools or unavailable capabilities must be reported, not silently simulated.

## Acceptance criteria

- Analysis works offline on local files when FFmpeg/ffprobe are installed.
- A reference set accepts at most five videos; the analysis selection accepts at most three.
- Invalid paths, symlinks escaping the workspace, unsupported media, and oversized inputs are rejected safely.
- Analysis produces a deterministic JSON report with explicit unknown/null values.
- Edit plans are validated before rendering.
- Rendering writes to a new output path and never overwrites an existing export.
- QC reopens and decodes the produced MP4; a successful process exit alone is insufficient.
- Unit tests use synthetic fixtures and temporary directories; a real-media smoke test is reported separately.
- ChatGPT MCP connectivity is considered unverified until a supported authenticated HTTPS/Secure MCP Tunnel is configured and tested from the user's ChatGPT account.

## Implementation phases

- **SI-01 — Contracts and workspace safety:** schemas, path validation, reference registry, tests.
- **SI-02 — Technical reference analyzer:** ffprobe metadata, frame sampling, shot-boundary and pacing metrics.
- **SI-03 — Style DNA and AI handoff:** normalized profile, evidence links, ChatGPT review package.
- **SI-04 — Edit decision list:** timeline model, validation, transitions, subtitles and audio plan.
- **SI-05 — Local rendering:** FFmpeg assembly with safe output handling.
- **SI-06 — Optional adapters:** Whisper transcription; evaluate Remotion/HyperFrames only where needed.
- **SI-07 — Quality control:** decode validation, technical checks, report and regression tests.
- **SI-08 — ChatGPT connection:** only after the user configures a supported secure MCP endpoint/tunnel and verifies account availability.

## Current status

Branch scaffold only. No analyzer, renderer, provider, tunnel, or ChatGPT account connection is implemented by this document.
