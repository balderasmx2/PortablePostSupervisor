# Portable Post Supervisor

**A delivery can pass ten technical checks and still be wrong.** A red gondola turns blue for nine frames. An editor needs to catch it before release.

Portable Post Supervisor gives Perplexity Portable Computer Local a set of inspection and repair tools. The agent decides what to measure, whether to render a separate copy and what the editor needs to see. The operator keeps the originals and makes the final call.

[Try Summit](#contest-demo) · [Install on Linux](#run-on-linux) · [Use your own footage](#review-your-own-footage) · [Feature list](#feature-list)

## What goes in and what comes out

| Workflow | Start with | Get back |
| --- | --- | --- |
| [Media management](STANDARD.md) | Mixed clips, stems or image sequences | Format groups, duplicate and gap flags, standardized copies |
| [Video QC](#full-video-qc) | One video | A visual report with frame jumps for motion, picture and sound issues |
| [Broadcast & delivery](#repair-choice) | Master and searchable spec sheet | Failures tied to spec pages, plus a rechecked copy for supported fixes |
| [Audio & dialogue](#voice-workflow) | Mix, stems, script or interview questions | Audio warnings, cleanup previews, unmatched lines and transcript quotes |
| [Text, graphics & continuity](QC_GUIDE.md) | Subtitles, graphics, brand rules or a shot | Reading-speed flags, text near edges and possible continuity errors |
| [Editorial intelligence](RECONFORM.md) | Timeline exports, clip logs or two cuts | Change list, source ranges, missing handles and VFX lineup |
| [Agentic conform](CONFORM.md) | Originals and a supported single-track edit | Edit proxies, UHD pulls, online XML/EDL and vendor packages |
| [VFX review & finishing](VENDOR.md) | Plate, vendor return and client notes | Wipe and difference views, annotated frames and a draft final request |
| [Color science](COLOR.md) | Aligned SDR shots and a selected region | Measured grade trials, a tracked preview and layered EXR files |
| [Reporting](#local-interface) | Case measurements and agent recommendation | Visual dashboard, offline HTML, printable report and audit trail |

### Summit demo · Before and after

Perplexity Local chose a combined delivery and motion repair, then compared the copy with the master and reference. These are measurements from the synthetic Summit rehearsal on a Dell GB10.

| Check | Original master | Repaired copy |
| --- | --- | --- |
| Delivery requirements met | 4 of 10 | **10 of 10** |
| Picture | MP4 · H.264 | MOV · ProRes 422 HQ |
| Sound | AAC · 44.1 kHz | PCM · 24-bit · 48 kHz |
| Program loudness | −9.4 LUFS | **−23.0 LUFS** |
| Near-repeats flagged | 11 of 144 frames | **0 of 144** |

**Would you ship it?** At frames 89–97 the gondola is red in the reference and blue in both the master and the copy. The transcript also misses “Book your tickets today.” Check the color, listen to the spot and inspect the rebuilt motion before release. [Replay the comparison](DEMO.md#offline-summit-comparison).

## Feature list

Expand a department for individual tools. Some checks need a reference, sidecar, local model or manual selection. An unavailable check stays unresolved. The editor makes the release decision.

<details>
<summary><strong>01 · Media management</strong></summary>

- **Media inventory** — group files by resolution, frame rate, codec and audio format.
- **Offline media detective** — compare timeline references with registered filenames and suggest possible matches.
- **Duplicate detection** — identify identical registered videos by file hash.
- **Missing frame detection** — flag gaps in numbered image sequences.
- **Naming standardization** — generate consistent project and version names.
- **Frame size and FPS standardization** — flag mismatches and convert supported copies to a common target.
- **Timecode inspection** — check source starts and identify assigned timecodes.
- **File integrity verification** — compare recorded hashes before using originals.
- **Image sequence inspection** — inventory numbered EXR, DPX, TIFF and PNG files. Pixel QC is separate.
- **Batch media processing** — scan groups and export standardized media with relink data.

[Batch standards](STANDARD.md)

</details>

<details>
<summary><strong>02 · Video quality control</strong></summary>

- **Full Video QC** — scan a single clip and send the saved findings to Perplexity Local.
- **Black frame detection** — locate near-black intervals, including heads and tails.
- **Flash frame detection** — flag isolated picture changes.
- **Dead and hot pixel detection** — sample native frames for persistent extreme pixels.
- **Flicker detection** — find oscillating brightness.
- **Focus QC** — highlight local sharpness loss.
- **Color continuity** — flag abrupt brightness and color balance changes across cuts.
- **Legal video levels** — screen nominal luma and chroma ranges. Confirm source range before correction.
- **Duplicate and near-duplicate frames** — locate possible holds in decoded picture.
- **Stutter detection** — check whether low-motion frames recur at regular intervals.
- **Timing drift detection** — compare frame mappings and timestamps against another version.
- **Optical flow repair** — rebuild eligible periodic holds in a separate repair workflow. Check for intentional holds first.
- **Visual findings** — jump from a thumbnail to the approximate frame in the muted preview.

[Full Video QC](#full-video-qc) · [Screen limits](QC_GUIDE.md)

</details>

<details>
<summary><strong>03 · Broadcast &amp; delivery</strong></summary>

- **Technical PDF reader** — extract recognized requirements from searchable PDF or TXT and cite the source page.
- **Custom delivery profiles** — derive a case-specific checklist from the supplied spec. Confirm ambiguous rules manually.
- **Codec and container verification** — compare wrapper and video encoding with the requested format.
- **Resolution and frame rate compliance** — check raster, scan type and cadence.
- **Audio format compliance** — check codec, layout, sample rate and PCM depth.
- **Loudness and true peak analysis** — measure integrated LUFS and peak headroom.
- **Automatic loudness adjustment** — apply bounded gain when headroom permits.
- **ProRes transcoding** — create supported ProRes 422 HQ delivery copies.
- **Delivery repair** — choose delivery, motion or both according to the case.
- **Before/after verification** — remeasure the candidate, verify timestamps and check audio against the planned transformation.
- **Delivery reports** — show corrected, failed and unresolved requirements.

[Repair limits](#boundaries) · [Repair choices](#repair-choice)

</details>

<details>
<summary><strong>04 · Audio &amp; dialogue</strong></summary>

- **Audio stem inspection** — compare duration, channel layout and sample rates.
- **Silence detection** — locate sustained quiet sections.
- **Hum, click and noise detection** — screen mains tones, isolated impulses and sustained noise.
- **Audio cleanup preview** — audition a separate WAV before deciding on a fix.
- **Lip sync estimation** — compare a marked mouth region with audio changes for a stationary speaker.
- **Local Whisper transcription** — create timed speech evidence on the workstation.
- **Script vs. dialogue verification** — compare required phrases with recorded speech.
- **Missing dialogue detection** — flag unmatched lines for listening. Recognition can miss words.
- **Interview question coverage** — connect questions to timed transcript quotes.

[Voice workflow](#voice-workflow)

</details>

<details>
<summary><strong>05 · Text, graphics &amp; continuity</strong></summary>

- **Subtitle QC** — inspect SRT and WebVTT timing, overlap and duration.
- **Subtitle reading speed** — check characters per second, line count and length.
- **Spelling verification** — flag possible errors using installed Hunspell dictionaries.
- **OCR text inspection** — sample on-screen words and check required names, dates and prices.
- **Title safe areas** — flag recognized text near picture edges.
- **Brand compliance** — check required words and sample colors in a defined region.
- **Logo checks** — match a supplied same-size template.
- **Face and privacy screening** — flag possible faces for human review.
- **AI hallucination screening** — compare selected frames of one shot with a local vision model.
- **Wardrobe continuity** — flag possible clothing changes.
- **Prop continuity** — flag objects that appear, disappear or change.
- **Anatomy and geometry screening** — flag unusual limbs, overlaps and spatial relationships.

Vision uses sparse samples. Changes in angle, light or visibility can trigger false alarms. Inspect adjacent original frames before calling a defect.

[Inputs and sampling limits](QC_GUIDE.md)

</details>

<details>
<summary><strong>06 · Editorial intelligence</strong></summary>

- **EDL inspector** — read simple CMX edit events and source references.
- **XML and FCPXML inspector** — inspect supported clips and source ranges.
- **OTIO inspection** — inventory timeline references for review.
- **AAF inspector** — identify component offsets and filler for review.
- **ALE inspector** — check names, tapes and declared durations against timecodes.
- **Change list** — list added, removed, moved, extended and trimmed shots.
- **Cut comparison** — compare old and new edit positions.
- **VFX shot list** — identify shots and their source ranges.
- **VFX lineup** — match shots across supported revisions and flag ambiguous matches.
- **Speed ramp calculator** — estimate source frames, holds and skips. Verify sampling in the NLE.
- **Handle calculator** — measure available head and tail frames.
- **Reconform analysis** — identify new cuts extending beyond previous pulls.
- **Source range verification** — check supported cuts against registered source limits.

[Reconform guide](RECONFORM.md)

</details>

<details>
<summary><strong>07 · Agentic conform</strong></summary>

- **Edit proxy generation** — prepare lightweight editorial copies from originals.
- **ProRes Proxy** — export 1280 × 720, 10-bit 4:2:2 MOV files.
- **Timecode assignment** — assign a provisional start when source timecode is missing.
- **Original media relinking** — match edits to registered originals and export interchange files for the editor to relink.
- **UHD selects** — pull 3840 × 2160 ProRes HQ clips from the originals.
- **Picture stringouts** — export XML and EDL stringouts for common-rate batches.
- **Automatic handles** — add requested frames up to source boundaries and flag shortages.
- **VFX pull lists** — record source IDs, edit ranges and extra frames.
- **Vendor turnover packages** — package plates and supporting shot data.
- **External HDR processing queue** — export a CSV work list for the colorist. HDR conversion happens externally.

Conform supports straight picture cuts with matching rates. Confirm the interchange in your editing application.

[Conform guide](CONFORM.md)

</details>

<details>
<summary><strong>08 · VFX review &amp; finishing</strong></summary>

- **Before/after comparison** — review the plate and vendor return at the same frame.
- **Interactive wipe** — drag the divider over the image.
- **Split screen** — view both versions side by side.
- **Onion skin** — blend versions to inspect alignment.
- **Difference matte** — visualize changed pixels.
- **Heatmap** — highlight the distribution of changes.
- **LUT preview** — audition a viewing transform during review.
- **Region comparison** — flag edits outside a marked rectangle.
- **Frame annotations** — draw notes on the submission over a frame range.
- **Client notes verification** — check structured text and change requests against the revision.
- **Human approval records** — log local operator decisions.
- **Final delivery requests** — draft a request after creative approval. Sending remains manual.

[Shot tools](SHOT_TOOLS.md) also cover wire, sensor dust, beauty and reflection cleanup, screen replacement, object lock, grain matching and focal length estimation. See [VFX review](VENDOR.md) and [Greybox prep](GREYBOX.md).

</details>

<details>
<summary><strong>09 · Color science</strong></summary>

- **OpenColorIO / ACEScg** — convert declared supported SDR inputs to floating-point ACEScg.
- **Reference color matching** — compare two aligned shots.
- **Regional color measurements** — measure a selected area and verify protected pixels on EXR export.
- **Exposure matching** — compare brightness in stops.
- **Contrast matching** — compare relative luminance variation.
- **Saturation matching** — compare channel spread.
- **Highlight clipping protection** — reject trials that increase out-of-range preview pixels.
- **Iterative agentic grading** — let Perplexity propose up to three measured trials.
- **Automatic rollback** — keep the previous result when a trial fails the improvement criteria.
- **Temporal exposure stabilization** — reduce short-term exposure variation on supported tracked or fixed regions.
- **Layered EXR export** — save result, source, reference, signed difference and matte.

[Color workflow and limits](COLOR.md)

</details>

<details>
<summary><strong>10 · Reporting</strong></summary>

- **Visual QC dashboard** — see the decision, examples and remaining uncertainties.
- **Clickable frame findings** — jump to a flagged moment in the viewer.
- **Perplexity recommendations** — read the recorded decision and next actions.
- **Executive HTML reports** — save an offline summary with loaded thumbnails for Full Video QC.
- **PDF printing** — use the browser’s print dialog.
- **CSV / JSON exports** — take supported shot lists, measurements and recipes into other tools.
- **Audit ZIP** — collect case evidence for private review.
- **Execution history** — trace tool actions, versions and results.

Reports may contain thumbnails, local paths and document excerpts. Review them before sharing.

</details>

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

After Perplexity records its decision, the dashboard shows an English visual guide based on the saved Studio findings. Select **View moment** to seek the muted preview. The first motion example starts the densest one-second cluster of near-repeats. The cards show selected examples and group vision leads by frame. Expand the recorded recommendation for the agent’s original wording. **Save HTML** includes locally decoded thumbnails once loaded. Treat this file as private footage. The offline HTML has no playback.

Choose **Full Video QC → Choose video & scan**. You can also start from a reviewed inventory using **Full Video QC** beside the clip selector. Keep the drive mounted through the six preparation stages. The full-length proxy is muted in the viewer. The scan can take several minutes and requires local storage.

Studio measures cadence and audio levels, checks picture and sound, and samples OCR and visual continuity. Native pixel checks sample up to 64 frames. OCR uses up to 90 frames. Local vision uses six frames for clips of at least six frames, so short-lived wardrobe and anatomy changes can go undetected. Treat model output as leads only. Missing inputs, unavailable services and failed checks never clear the clip. No lip-sync verdict without a mouth region, no comparison against a reference and no delivery certification.

Drag the task to Perplexity Local. The agent selects evidence groups, interprets results and records an editorial recommendation using saved data only. The dashboard updates automatically. Use the frame selectors to review leads and the audit ZIP for records. Review commands use `./go CASE_ID fullqc brief`, `fullqc inspect picture audio graphics ai` and one `fullqc review needs_review "REASON"`. For repairs start a separate delivery case with the relevant specs.
