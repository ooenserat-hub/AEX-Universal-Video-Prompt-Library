# Camera Movement Library

Use one dominant movement per shot. Add approximate duration and start/end framing.

| Movement | Meaning | Prompt direction |
|---|---|---|
| Static / Locked-off | Camera remains fixed | Keep camera completely stationary; no pan, tilt, zoom, or shake. |
| Dolly-in | Camera physically moves forward | Move camera smoothly forward toward [target], ending at [framing]. |
| Dolly-out | Camera physically moves backward | Move camera smoothly backward, revealing [environment]. |
| Pan | Rotate horizontally from a fixed position | Pan left/right at a constant, controlled speed to follow [subject]. |
| Tilt | Rotate vertically from a fixed position | Tilt up/down smoothly from [start] to [end]. |
| Truck | Camera translates sideways | Move camera laterally left/right while keeping [subject] framed. |
| Orbit | Camera travels around subject | Make a controlled [degrees]-degree arc around [subject], maintaining distance. |
| Crane/Jib | Camera rises or descends | Lift/lower camera smoothly from [start height] to [end height]. |
| Handheld | Human-operated camera movement | Use restrained natural handheld motion; avoid distracting shake. |
| Tracking | Camera follows moving subject | Track [subject] at matched speed, maintaining [shot size]. |
| Push-in with tilt | Combined forward move and tilt | Dolly forward while tilting [degrees] toward [target]; specify timing and final framing. |
| Rack focus | Focus shifts between depth planes | Keep camera fixed; shift focus from [foreground] to [background] over [duration]. |

## Precision checklist
- Start framing:
- End framing:
- Movement path:
- Direction:
- Duration:
- Speed profile:
- Stabilization:
- Focus behavior:
- What must remain fixed:

## Example
```text
Begin in a locked wide shot for 1 second. Then execute a smooth 3-second dolly-in along a straight path toward the illuminated doorway. Decelerate during the final second and settle into a stable medium shot. Keep the horizon level, preserve building geometry, and do not add pan, orbit, handheld shake, or optical zoom.
```

Camera controls and lens values are descriptive unless the chosen model exposes corresponding controls.
