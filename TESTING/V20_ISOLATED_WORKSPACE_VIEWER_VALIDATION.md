# V20 Isolated Workspace Viewer — Validation Record

## Outcome
V20 adds a read-only project viewer over the isolated V19 workspace database. It provides inspectability of recovered project records and locally previews recovered images/videos without wiring those records into the active production modules.

## Implementation
- Lists only workspace records with schema `AEX-ISOLATED-WORKSPACE-V19`, state `STAGED_ISOLATED`, and `active:false`.
- Reads the selected workspace entries through IndexedDB readonly transactions.
- Validates workspace entry count and V16 manifest identity/schema before presenting project data.
- Parses prompts, workflow, generation queue, orchestrator events, Quality Gate, and asset metadata.
- Checks that each asset metadata record has a corresponding stored media entry.
- Displays structured JSON sections for inspection.
- Builds local Blob URLs for image and video previews; revokes previous preview URLs when changing or refreshing the view.
- No edit, save, activation, workspace mutation, or active-project switch controls are provided.

## Safety boundaries
- No writes to active localStorage keys.
- No writes to active `aex-production-assets`.
- No writes or deletes in V19 workspace database.
- No changes to V17 recovery vault or V19 staged workspaces.
- No upload, network calls, credentials, paid services, or external dependencies.
- Recovered media is previewed locally from stored bytes only.

## Important limitation
This is a read-only viewer, not a namespace-aware editing runtime. Existing production modules still use their legacy active storage keys and active Asset Register database. V20 does not redirect those modules or claim that a recovered workspace is activated.

## Verification status
- E2E source assertions cover script order, UI references, read-only storage access, and local media preview wiring.
- Static JavaScript syntax and DOM/script integration checks should be run from the E2E panel.
- A real staged workspace, media playback, large workspace memory behavior, and physical Android browser acceptance remain pending.
