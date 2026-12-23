# Shot tools

Open a local case in Post Supervisor. Use Shot tools in either application. Creative Studio points to the most recently launched Post Supervisor service. Confirm the case ID. Media, layer archives and reviews stay on this machine.

## Rehearsal

    folder=$(.venv-local/bin/python -EsB fx_fixture.py)
    case_id=$(./go new "$folder")
    ./launch.sh "$case_id"

The four fixture clips are the damaged set, a clean plate, a replacement screen and a grain reference. The synthetic source is 48 frames at 24 fps. Demo marks appear on V01 at frame zero. For real footage, choose the source, select the first and last frame (inclusive), then click on the image. Changing tool or start frame resets marks. A blank last frame means through the end. Click Render candidate or drag the marked task into Perplexity Local. The agent chooses follow-ups and must use the given coordinates. Check events in the case. The CLI never grants clearance.

| Tool | Input and limits |
| --- | --- |
| Wire | At least two ordered points along a thin static cable. Radius is in source pixels. Telea inpainting can smear textured backgrounds. |
| Sensor dust | One point per fixed sensor spot. Match the radius to the spot. |
| Beauty | Mark opposite corners of an ellipse. Feathered bilateral smoothing. Use a short stable range. |
| Reflection | Same ellipse. Requires an aligned clean reference with identical timing and dimensions. |
| Screen | Four corners clockwise from top left. Perspective warp, with optional sparse optical flow. Insert needs the same frame count and rate. Verify occlusions and drift. |
| Object lock | Pick a high contrast corner. Forward/backward optical flow, translation only with reflected edges. Check boundaries. |
| Grain | Two corners on a flat patch shared with the reference. A robust high-pass estimate controls deterministic additive monochrome noise. This cannot subtract grain. |
| Lens | Two endpoints of a known frontal width. Active sensor width (mm), object width and camera distance (m). Pinhole estimate, no EXIF rewrite, no distortion or camera solve. |

Separate SDR ProRes HQ renders use 8-bit BGR processing and PCM audio where present. Maximum 600 frames up to 4096 × 2160. Existing conform input restrictions apply. Full clip is re-encoded even for a partial effect. Use the original for final color. Fixed selection masks do not follow actors. A track failure stops the candidate. Keep scene cuts out of tracked ranges. Output archives contain JSON recipes, frame masks for local effects and per-frame coordinates or noise estimates where applicable. These are not native compositing projects. Reuse an FX source to stack effects. Each render adds an encode generation. Compare individual versions or compare the original against a stacked result in Review room.

## Turnover

Import straight NDF cuts via Agentic Conform or use a registered XML / EDL. Select 0–120 frames per side. The CSV reports source and record ranges with exclusive outs, actual handles, shortages, source identity and first/last included timecode. Build vendor ZIPs revalidates the edit and source identity. Each ZIP contains the native raster ProRes HQ plate with available handles, audio where supported and shot.json. Only share after manual QC.

    ./go CASE finish pull T01 8
    ./go CASE finish turnover PULL_RUN
    ./go CASE finish render V01 wire '{"points":[[68,52],[225,176]],"radius":5,"strength":1}'
    ./go CASE finish status
    ./go CASE vendor inspect V01 FX001
    .venv-local/bin/python -EsB -m unittest test_finish test_vendor test_standard test_slap test_conform

Coordinates are normalized from 0 to 1000 across the first selected source frame. Source and render IDs are scoped to the current case.

See DEMO.md for the one-drag rehearsal. Matching settings reuse verified results. A one-ID vendor inspect FX001 uses the immediate parent. Supply both IDs to check a stack against the original. The optional After Effects script builds a review stack and awaits application testing.
