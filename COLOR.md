# Color match

Run `bash setup.sh` once and `./go color-demo` to open a synthetic sky mismatch. For registered footage open **Color match** on the Post Supervisor desk. Creative Studio links to the most recently launched Post desk on this machine. Verify the case ID first.

Choose two aligned versions, their encodings, a shared zero-based frame and a rectangular area in native pixels. Select **Measure new match**. This starts a new history and preserves earlier run folders. Drag the task to Perplexity Local. Only the command and case context travel. The agent chooses changes from numbers. No model sees the picture in this workflow. Use the wipe with Original and Reference and inspect the boundary. The operator can also try individual adjustments.

## Scope

- The anchor is one native frame, F0–599, up to 4096 × 2160 pixels. No alignment or temporal test. FFmpeg decodes RGB48 using a BT.709 YUV matrix and source range metadata. Only use known SDR Rec.709 inputs with sRGB, gamma 2.4 or linear encoding. Unsupported or incorrect tags can give misleading results. Camera log, RAW and HDR need upstream processing.
- OCIO CG config v4, ACES 2.0. Convert declared RGB to float32 ACEScg. Preview uses a simple sRGB encoding and clips for display. No ACES display rendering transform. The EXR preserves the unbounded working data after decode.
- Score sums absolute differences in log2 mean Y relative to 18% grey, mean red minus blue divided by mean Y, relative Y standard deviation and mean RGB spread divided by mean Y. Respective weights are 1, 0.6, 0.4 and 0.5. These statistics cannot verify spatial detail or creative intent.
- Up to three trials with up to three controls each. Keep a proposal only if score drops by more than 0.000001 and the count of pixels outside the sRGB preview range does not increase. Rejected trials keep the prior run and record their own measurements. An accepted grade can still look wrong.
- EXR layers include result RGB, Source, Reference, signed Delta and Matte. Reopen and compare losslessly. The lock covers decoded ACEScg pixels outside the rectangle. It makes no guarantee about the performance within it or a later video encode.
- Run `.venv-local/bin/python -EsB -m unittest test_color`. Inspect events.jsonl and each color run's result.json under the case. Never distribute these private artifacts automatically.

## Moving region

Launch `./go sequence-demo` and drag the task to Perplexity Local. The two registered 24 fps clips show a moving sign. For your own pair, choose **Set frame & region**, select aligned SDR takes of the same scene, set the first frame and rectangle and choose 3–120 frames. Keep the range within F0–599 and 130 million total pixels. Use **Track motion** for a textured patch that translates up to 48 pixels per frame or **Fixed** for a stationary mask. A single cut, occlusion, repeated pattern, scale change or camera rotation can invalidate the match. Review the tracked rectangle throughout.

The agent chooses a grade on the anchor frame and can request a single sequence render before review. Manual users can retain an adjustment and select **Render sequence**. Keep matching frame rates, raster, framing and editorial timing. Input timestamps are logged independently. There is no automatic edit alignment. **Reduce flicker** uses a five-frame median of the exposure error relative to the reference and limits the extra correction to ±0.25 stops per frame. Intentional lighting changes can be affected.

The export is withheld on ambiguous tracking, increased out-of-range pixel counts, worse frame scores beyond numerical tolerance or increased temporal error beyond 0.002 EV RMS or 0.005 EV peak tolerance. These are engineering thresholds. A silent WebM shows original and result with a tracking guide. The protected pixels are verified on the layered EXR files only. The ZIP includes those files and recipe.json with ordered adjustments, source IDs and hashes, per-frame rectangles, trims and metrics. Check edges, tracking and intent before use.

Run `.venv-local/bin/python -EsB -m unittest test_color test_sequence` for the single-frame and sequence fixtures.
