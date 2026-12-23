# VFX review room

Start Post Supervisor with ./launch.sh CASE. Open VFX review in the header. The Creative Studio link opens the most recently started local Post Supervisor service. Keep that service running and confirm the case ID. For new material use Open folder in Post Supervisor and select a folder containing the plate and vendor versions. Each registered source ID identifies one file.

1. Choose A as reference and B as submission. Compare pair checks SHA-256, timing, raster and start TC using the conform reader. It requires supported SDR clips with up to 600 frames each. Missing TC is provisionally assigned. Confirm physical sync and framing yourself. There is no stabilization or shot matching in the measurement.
2. Choose Wipe, Split, Onion, Difference or Heatmap. Drag the wipe. Use arrow keys to step and Space to play. Review playback is silent and best effort. Paired PNGs are generated locally and can consume substantial disk space. The onscreen proxies are at most 960×540 per view. Pixel readouts refer to those proxies. Gain, exposure, gamma, scopes, false color, and independent 3D .cube LUTs (size 2–65, domain 0–1) are for display. Raw difference bypasses the LUTs. These controls are not calibrated mastering instruments.
3. Draw a rectangle around an intended modification. Measure outside region creates a revised screen. The green box marks the selection. Outside counts refer to the last measured rectangle. Amber indicates a lead. Native raster decoded 8-bit differences of at least 30 in any channel are counted. The largest contiguous cluster must reach 12 pixels and 0.01% of the frame. Static change measures mean absolute grayscale change in B where A changed by at most two codes. Review compression, color and timing before calling a defect.
4. Drag to Perplexity for local interpretation. The agent can choose additional tools and record advisory notes. It cannot approve through the CLI. For frame notes, use Draw on B, select a range and add one stroke per note. Ranges are inclusive. Compare a new B against the same plate to revisit open notes and see area counts over their frame ranges. Counts cannot determine creative intent. Remeasuring the same pair retains notes and archives previous approvals.
5. Record actual decisions as the local operator. These are attestations, not authenticated client signatures. A new note clears approvals. Open notes block sign-off. Creative approval enables Draft final request using registered requirements where available. Changes requested revokes sign-offs and the draft in this case. Nothing is sent. The ZIP contains current notes, annotated frame pairs, measurements, approval history and an optional text draft. Keep it private. Use Print / PDF for a snapshot. Verify returned finals separately.

## Reproduce

Use ./go demo and replace CASE with the resulting ID. Only the demo may prepare speech. The vendor screen does not require speech.

    ./go CASE vendor inspect V02 V01
    ./go CASE vendor status
    ./go CASE vendor advise RUN_ID "Review F89–97 against the reference."
    .venv-local/bin/python -EsB -m unittest test_vendor test_standard test_slap test_conform

Expected on Summit is a changed region at F89–97 and additional isolated cadence leads. An optional region after the two asset IDs uses x y width height in thousandths of the raster. Use only on the local machine. No automatic clearance.

## Reading the measurements

For a screen replacement and its immediate parent, the tool checks both the selected rectangle and the exported, hash-verified frame masks. To add this check to an existing review, run ./go CASE vendor mask RUN_ID. The original advice stays in the record. Read measurements.rectangle_thousandths as bounds. The raw roi stores left, top, width and height. outside_total counts all pixels over threshold in a frame. largest_connected counts only the largest contiguous group. peak gives the first frame tied for the largest group. The matte check names changes outside the nonzero alpha mask. Neither test proves creative intent.
