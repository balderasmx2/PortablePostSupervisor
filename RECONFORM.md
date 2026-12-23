# Reconform and VFX lineup

Run `./go lineup-demo` to generate two original cuts locally. On the desk, select the previous edit, current edit and requested handles per side. Drag to Perplexity Local to let it inspect the changes and record advice. **Compare cuts** runs just the local calculation. **Import edit** attaches another timeline to an existing case. Use a new case to register new media.

The CLI accepts `./go CASE lineup brief`, `lineup compare T01 T02 8`, `lineup rows RUN 0` (25 per page) and `lineup advise RUN "English recommendation"`. Use the latest comparison ID. Each run keeps an evidence trail. The archive contains the change list, two planned pull lists, generic record markers and JSON. Advice stays in the case. Native pulls can be prepared separately from **Shot tools** after human confirmation.

Only straight picture cuts supported by Agentic Conform qualify. Use matching rates, NDF, registered originals and simple CMX EDL, FCP 7 XML or FCPXML. Timeline IDs are local to this case. Shot IDs are per edit. Same source hash and a unique overlapping frame range in both directions suggest a match. Repeats and split or merged events can be ambiguous. Disjoint ranges and replacement media appear as removals and additions. Confirm identities manually. Thumbnails use the first visible source frame when below F600.

- **Extend** means the current visible edit exceeds the previous planned pull. Confirm what the vendor received.
- **Use handles** means the new cut uses frames inside the previous planned pull but outside the old visible cut.
- **Missing handles** measures unavailable source frames for the new request, independently of the previous plan.

All source outs are exclusive. No AAF, variable-speed effects, automated NLE changes, approvals or vendor messages.

## Look preview

Open Color match in either toolkit. Load a 3D .cube with domain 0–1 (2–65 samples per axis, up to 16 MB) or choose a built-in look. The right side of the anchor wipe uses trilinear interpolation in the browser on the 8-bit sRGB preview. Compare with Bypass, adjust Mix and export the blended display transform. The export excludes the underlying grade, spatial masks and temporal trims. Sequence video, EXRs and measurements stay unchanged. Range counts refer to the preview only.

## Editorial workbench

Launch `./go cutting-demo` or choose **Editorial** from a current desk. Import local metadata-only AAF (128 MiB limit) or tab-separated ALE (8 MiB limit, UTF-8 or UTF-16 BOM). Click a registered name to inspect it. The AAF reader lists top-level composition components, edit units and source references. Inspect fillers, nested effects and mixed rates manually. It does not open linked media. ALE checks names, exclusive NDF ranges and durations. Both reports stop at 5,000 rows.

Speed ramp uses record frames and signed speed percentages, e.g. `0:100,24:25,72:100` for 72 frames. The final point is exclusive. Speed is linear between points. Each frame samples the integrated position at its start, rounded to the nearest frame with ties up. Equal rates assumed. The pull is an estimate with handles. Verify actual media length and editor interpolation independently.

Drag the task to Local or use `./go CASE cutting brief`. Select a saved report for CSV and JSON. Local reports never authorize release.

**Check all** or `./go CASE cutting audit 72 100 0:100,24:25,72:100 8` produces a combined report. Drag reuses a completed matching audit when sources and parameters match. The ZIP includes per-source JSON and the full ramp map. Inspect flagged metadata separately from retime sampling.

**Drag summary** prepares a text-only prompt for Perplexity Local from the selected matching audit with at most 25 entries and 8,000 JSON characters. Findings can contain clip names and reel metadata. Only use Local. **Drag to Perplexity** keeps the command workflow for tool-based review.
