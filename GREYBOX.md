# Greybox · from set to rough comp

Run ./go grey and use ./launch.sh with the printed case ID. The synthetic sources are a performance, clean plate, replacement background and white-on-black matte. The included EDL cuts out frames 24 through 35. For real media register a folder with ./go new or the desk, then assign the four roles explicitly.

1. In Creative Studio save a plan. In Greybox choose Import latest blocking and confirm the shot ID. The report is a guide, never a measured camera solve. Changes require a new import and render.
2. Drag the Greybox task to Perplexity Local. It chooses checks, assembly and follow-ups. To reproduce manually use the commands below, replacing CASE with the ID.
3. Inspect the pass for rhythm, then the full take for edge contamination, motion, scale and contact shadows. The pass uses the last validated edit. The comp operates independently on a single performance, frame for frame.
4. Download the prep ZIP. The actor PNGs contain the entire decoded proxy RGB under straight alpha, including hidden background. Treat these as private. The inverse is white in the environment. Review the local hero, manifest, lighting guide and remix instructions. No external service runs.

    ./go CASE conform plan T01
    ./go CASE slap pass edit
    ./go CASE slap prep V01 V02 V03 V04 36
    ./go CASE slap status

Use a dash for missing clean plate or matte. With no matte use a locked camera and clean plate. Difference keying can retain floor marks, moving shadows or camera shake. A supplied matte must be grayscale. Matching timestamps cannot prove physical registration. Background must already match the camera and perspective. Outputs are silent, SDR, max 1280×720, up to 600 frames. Existing conform restrictions apply. Lighting data is metadata. No automatic depth, relighting, AI generation or delivery approval.

Test with .venv-local/bin/python -EsB -m unittest test_slap test_conform
