# Portable Post Supervisor

**A delivery can pass ten technical checks and still be wrong.** A red gondola turns blue for nine frames. An editor needs to catch it before release.

Portable Post Supervisor gives Perplexity Portable Computer Local a set of inspection and repair tools. The agent decides what to measure, whether to render a separate copy and what the editor needs to see. The operator keeps the originals and makes the final call.

## Import a production

Launch with `bash launch.sh`. Pick a task before choosing files.

| Task | What to bring | What to expect |
| --- | --- | --- |
| Full Video QC | One video | Decode the clip, check picture and sound, sample titles and visual continuity, then send the saved evidence to Perplexity Local. |
| Scan a folder | Independent clips or a folder | Group by frame size and average frame rate. No master or script pairing. |
| Check a delivery | Master, optional searchable PDF or TXT | Review intake, then open Video dashboard for decoded QC and repair options. |
| Compare versions | Master and reference | Compare formats, then use Video dashboard for frame checks on short shots. |
| Check audio stems | Mix or stems | Check sample rates, loudness, peaks and duration. |
| Review documents | Notes, sheets, editorial files or sequences | Identify missing information and numbering gaps. |
| Try the Summit demo | Nothing | Launch the synthetic delivery investigation. |

Choose **Add files & folders**. The native picker uses system Python 3 GTK 3 bindings on Linux. Drop local inputs there, choose **Review selection**, confirm roles and press **Start local scan**. Folders include top-level files only. Each import starts a separate case.

Studio measures the selected items locally and saves a snapshot in the case. Drag **Drag to Perplexity** to Local chat and send. Perplexity chooses which recorded evidence to inspect together, interprets it and records the next actions. Intake review needs project access only, including when originals live on removable storage. It does not recheck current media. Import again after source changes. Decoded QC, previews and repairs in Video dashboard still require access to the original files. Review ZIP contains private results including document excerpts. Keep it local.

- MOV, MP4, MKV, MXF and WebM receive a stream inventory. WAV, BWF, AIFF, MP3, FLAC, AAC and M4A receive a first-track screen up to 30 minutes, loudness when measurable, and a duration comparison when the master is measured. A shorter stem may be intentional. Matching duration does not establish sync.
- Use searchable PDF or TXT for a delivery draft. Script inputs include TXT, PDF, DOCX, MD and FDX dialogue. Notes and brand documents provide text excerpts. CSV, TSV and XLSX expose text or cached values. No macros or formulas run. Screenshots use local English Tesseract. Confirm OCR, excerpt omissions and page context manually.
- SRT/VTT text, AAF/ALE metadata, timeline registration for EDL/XML/FCPXML/OTIO, logo metadata, 3D CUBE entry counts and CDL values have distinct scopes. Numbered EXR, DPX, TIFF and PNG sequences are hashed and checked for numbering gaps only. Select up to 5,000 files, 120 grouped items and 24 videos. Unsupported files default to Skip.
- Reproduce with `./go production-demo` or reopen with `./go production-desk CASE_ID`. Summit includes a 5.5 s music stem against a 6 s master. Expect a −500 ms duration difference. Use `./go CASE_ID production brief` for the local tool contract. Source files stay read-only. No automatic clearance.

## Contest demo

On a provisioned Linux workstation with Perplexity Portable Computer Local, install the prerequisites below. Use a project folder without spaces.

```bash
bash setup.sh
bash launch.sh
```

Choose **Try the Summit demo → Open Summit demo**. Drag **Drag to Perplexity** from the Summit overview into a new Local conversation and press Send. Keep network tools and cloud fallback off. Watch the dashboard for the candidate, compare it to the plate and open **View F89**. The supplied fixture builds its own footage, script and fictional delivery sheet. A first local run may request project access.

For a separate vendor turnover exercise use **bash shot-demo.sh**. See [the guide](DEMO.md).

[Agentic Conform](CONFORM.md) · ProRes proxies, picture turnover, handled UHD selects and an external HDR queue.

See [QC suite](QC_GUIDE.md) for the six groups, sidecars, cleanup and packaging. Use the local desk to launch checks. Additional screens depend on Tesseract, Hunspell and the optional local vision model.

Can we deliver tomorrow? Hand a local case to Perplexity Portable Computer. Follow the evidence from first ingest through a separately verified candidate. The editor decides what to keep.

## Review your own footage

1. Click **Import video** at the top of Overview and pick one MOV, MP4, MXF, MKV or WebM on the workstation. This is V01. Only files you explicitly choose are included.
2. Optionally add a reference video (V02), a delivery document (PDF or TXT) and a plain text voice-over script, one phrase per line. Names can vary. A selected script requests local transcription if available.
3. Click **Start review**. When the new case opens, drag **Drag to Perplexity** into a new Local conversation and press Send. The agent chooses checks. Without delivery rules it cannot establish spec compliance.
4. For batches or timeline sidecars choose **Import folder** instead. This reads the top level, assigns video IDs in filename order and uses the exact sidecar names described below. Existing cases stay in runs. Use `./launch.sh CASE_ID` to reopen one.

## Run on Linux

Use system Python 3.12 with venv, FFmpeg and ffprobe (libx264, ProRes, libvpx, libopus, flite and loudnorm), Poppler, Firefox and Zenity. On a new machine run **bash setup.sh** to install wheels in a project environment. The demos and tools work offline after provisioning. Whisper is optional and needs separate local weights and a compatible runtime.

1. Run **./launch.sh** from this folder. First launch builds Summit and a fictional delivery PDF. Restore a case with ./launch.sh CASE_ID.
2. Use **New demo** for a fresh case or **Open folder** for local sources. Choose a trusted folder with up to 24 self-contained video files at its top level, optional script.txt (one required phrase per line), and delivery.pdf or delivery.txt. Check extracted draft rules in Evidence. Scans, negations, tables and complex exceptions require manual interpretation.
3. Drag the mint button into **Perplexity Portable Computer Local** on the same computer, then send. Only task text, a CLI path and case ID travel via drag. Keep cloud and external connectors off. If Portable Computer requests access, check the requested path and command. This desk cannot control those prompts.
4. Perplexity chooses tools, interprets findings, decides whether to create a candidate, directs follow-ups and records an English recommendation. Activity shows CLI calls without authenticating a specific model. Manual Tools are logged as editor actions.
5. In Edit desk select the candidate. Expand fixes, jump to a frame, use arrows to step and switch Split view between the original and the plate. Time is proxy-relative. Verify original resolution and sync independently. Shortlist or reject, download the MOV and export the private review ZIP separately.

## Local interface

./go demo or ./go new /absolute/source/folder prints the case ID. ./go CASE returns the brief. Use ./go CASE ACTION with these actions.

| Action | Scope |
|---|---|
| inspect V01 | Conductor metadata, first-stream loudness and peak, delivery checks, full decoded luma cadence screen |
| compare V02 V01 | Reference first. Short-shot mapping plus separate same-index region differences on equal-length equal-rate clips |
| privacy V01 | Sample every sixth frame at 480×270 for possible faces. No identity or automatic redaction |
| speech V01 | Read prepared ASR or verified PCM evidence. No model launched by the CLI |
| patch V01 both | ProRes HQ candidate with optical flow on regular isolated dips and delivery audio processing. Also supports delivery or motion separately |
| evidence C01 | Measurements and scope for one version |
| review C01 needs_review "..." | One recommendation per case. Use hold if blocked. Never grants clearance |

All raw material stays in place. SHA-256 is checked on use. Runs contain private proxies, measurements, traces, transcripts and generated outputs. Export includes textual evidence and maps. Keep those private. The loopback URL grants access to the active local desk. Do not share it. Open a new case to retry after a recorded recommendation.

## Boundaries

* Repair expects a zero-based CFR progressive 8-bit 4:2:0 video with a stereo track, no extra streams, at most 4096 pixels per dimension. Delivery mode needs matching native geometry/rate and supported ProRes HQ, PCM24 stereo 48 kHz and integrated loudness rules. Motion mode also outputs ProRes HQ and copies audio. Unsupported targets remain flagged.
* Studio peak warning at −1 dBTP. Gain is limited to 18 dB with headroom. AAC decoder padding beyond declared duration is trimmed on PCM conversion. Audio duration tolerance is 10 ms. Lip sync, grading, legal levels and active duration require manual checks. Optical flow synthesizes pixels. Inspect subject boundaries, intentional holds, color and generational loss.
* Proxies show up to 90 seconds. Comparisons support up to 600 frames. Regions come from raw 320×180 differences. Motion, retiming, framing and grade can explain alerts. The separate QC suite provides sampled AI observations, quoted interview leads, OCR and a private review package. It cannot authorize clearance, conform performances or certify delivery.
* See the optional ASR setup below. No weights included. ASR mismatch is a listening prompt.
* Use trusted inputs only. This is not a sandbox for untrusted codecs. Run .venv-local/bin/python -EsB test_system.py -v for fixtures. Optional bash check.sh CASE exercises the UI on the configured GB10 with an open, analyzed training case and C01 plate comparison.

## Voice workflow

New demo cases run local Whisper on the source during setup. For your own folders select a clip and run Tools → Whisper before the handoff if you want speech evidence. Tools can also run fresh candidate recognition. CLI speech reads only verified case evidence. Missing ASR remains unavailable. Transcript windows are approximate and unmatched lines require listening.

For a candidate the renderer compares the SHA-256 of every decoded stereo PCM24 sample with an independent decode of the source using the planned gain, sample rate and declared audio endpoint. This verifies that the planned transformation reached the output. It does not establish that the wording is correct or guarantee lip sync. A repeated patch request returns rendered_now false with the existing ID. Earlier cases keep their original logs.

### Repair choice

Review repair_options in inspect. Motion copies audio unchanged. Delivery keeps cadence. Both applies the two operations from the original in a single generation when justified. Check the remeasured output. A partial candidate may return recorded=false on review if a combined option remains. Inspect that option or deliberately defer by appending the word defer after the quoted reason. Hold is always available for blockers. The Compare color control opens a reference wipe at the first strong red/blue reversal. These medians are from the changed pixels on a downscaled frame. They cannot establish intent or identity.

## Set and compositing

[Greybox setup and synthetic rehearsal](GREYBOX.md)

[Batch standards · names, raster and cadence](STANDARD.md)

[VFX review room · LUT, difference, notes and final requests](VENDOR.md)

[Shot tools · cleanup, lens estimate and VFX turnover](SHOT_TOOLS.md)

[Color match](COLOR.md) · Run `./go color-demo` for a local single-frame ACEScg trial.

Moving-region grade demo · Run `./go sequence-demo`. See [Color match](COLOR.md) for limits and EXR export.

[Reconform and VFX lineup](RECONFORM.md) · Run `./go lineup-demo` to compare two cuts. Includes display LUT notes.

## Rehearsal and recovery

The Overview opens first. Use **Edit desk** for a folder or a new demo. Review previews are muted. The numbers compare the original with the selected version. A flagged picture can compare against a different plate, identified by the labels below each frame. Use **Next flag** and **−1 / +1** to inspect approximate positions. Open **QC** to see unavailable checks and **Delivery** for individual measurements. Reports and audit logs can include confidential data. Keep those files private.

If a review command fails after inspection, refresh Overview and drag **Resume in Perplexity** into a fresh Local chat. The plan lists missing comparisons, existing work and valid decision formats. The editor still owns the release decision. A completed review locks the main recommendation.

For optional speech, the included worker can use a separate project-local Python environment under `.speech/env` with compatible PyTorch, Transformers and NumPy, plus a local Transformers-format Whisper Small checkpoint and processor at `.speech/whisper-small`. No model files or GPU runtime are distributed. If absent, the existing PortableWrap installation under ~/Projects is tried. The demo can continue with unavailable speech. Optional local vision and interview checks use the loopback endpoint documented in QC_GUIDE.md.

Regression tests use `.venv-local/bin/python -EsB -m unittest discover`. For browser tests supply playwright-core and set CHROME_BIN to a Chromium executable. Run `node check_overview.cjs URL` on a completed Summit case with C01, prepared speech and the V02 comparison. Use a private working directory for test exports.


## Full Video QC

After Perplexity records its decision, the dashboard shows a Spanish or English visual guide based on the saved Studio findings. Select **Ver momento** to seek the muted preview. The first motion example starts the densest one-second cluster of near-repeats. The cards show selected examples and group vision leads by frame. Expand the recorded recommendation for the agent’s original wording. **Save HTML** includes locally decoded thumbnails once loaded. Treat this file as private footage. The offline HTML has no playback.

Choose **Full Video QC → Choose video & scan**. You can also start from a reviewed inventory using **Full Video QC** beside the clip selector. Keep the drive mounted through the six preparation stages. The full-length proxy is muted in the viewer. The scan can take several minutes and requires local storage.

Studio measures cadence and audio levels, checks picture and sound, and samples OCR and visual continuity. Native pixel checks sample up to 64 frames. OCR uses up to 90 frames. Local vision uses six frames for clips of at least six frames, so short-lived wardrobe and anatomy changes can go undetected. Treat model output as leads only. Missing inputs, unavailable services and failed checks never clear the clip. No lip-sync verdict without a mouth region, no comparison against a reference and no delivery certification.

Drag the task to Perplexity Local. The agent selects evidence groups, interprets results and records an editorial recommendation using saved data only. The dashboard updates automatically. Use the frame selectors to review leads and the audit ZIP for records. Review commands use `./go CASE_ID fullqc brief`, `fullqc inspect picture audio graphics ai` and one `fullqc review needs_review "REASON"`. For repairs start a separate delivery case with the relevant specs.
