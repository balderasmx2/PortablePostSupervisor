# Post Supervisor | QC suite

Choose a clip in **Project media**. Select the previous cut in the comparison menu. Use **Edit brief** to enter questions, required titles, brand words and changes. Select a visible speaker's mouth in a paused frame for a fixed-camera sync estimate. Run **Whisper** in Tools for your own media before checking questions. Run **Run full QC** or choose a single group. Click a check, then a frame number. Frame numbers are zero-based. The desk plays the first 90 seconds. Use the source in an NLE for full-length and native-resolution review.

**Measured** means the particular screen found no leads. **Review** includes evidence and candidate matches requiring inspection. **Unavailable** means a required input was missing or unsupported. **Failed** means an analysis did not complete. Results belong to the selected clip, reference and run. New scans do not change signed-off recommendations. Run another pass to obtain a new agent review.

## What to supply

Place sidecars at the same folder level as the videos before registration. All are optional. Re-register when a source or sidecar changes. The included Summit training materials are automatically attached only to the synthetic case.

| Input | Purpose |
|---|---|
| delivery.pdf or delivery.txt | Draft technical delivery checks |
| script.txt | Required phrases in order |
| SRT or WebVTT | One file or names matching the clip stem. UTF-8, explicit cue times |
| EDL, XML, FCPXML, OTIO | Basic CMX source comments and record times, Premiere/Resolve FCP interchange, clips and external references |
| logo.png | Same-size template expected on sampled frames |
| qc.json | Optional settings. Use training/qc.json as a starting point |

The inspector never resolves remote links. It only compares referenced basenames against registered local videos and suggests similar names. It cannot relink projects or load proprietary project databases. Timeline markers use sequence coordinates. These may differ from exported media positions.

## Six groups and 19 screens

1. **Picture** examines near-black picture, isolated flashes, persistent extreme native pixels, luma oscillation, local sharpness loss, abrupt cut balance and nominal YUV limits. Black, flashes and focus use 320×180 proxies at every frame. Pixels use up to 64 native frames. A stable highlight can look like a hot pixel. Color is relative red/blue balance across cuts. True scene changes, fades, exposure ramps, defocus and camera motion can trigger leads. Signal extrema do not certify gamut, HDR or broadcast compliance.
2. **Sound** screens the first track for 50/60 Hz tones, isolated impulses, a sustained noise floor and quiet spans of at least 500 ms. Lip sync uses correlation between fixed mouth-region motion and envelope changes over ±300 ms. Stream offsets and mouth motion are different measurements. Use one stationary speaker in close-up, at least two seconds long. Low confidence, camera movement, music and an obscured mouth require listening. No automatic retiming.
3. **Graphics** samples up to 90 frames per clip using local English Tesseract. Validate prices, dates and names against exact strings. Position checks cover recognized words only. Title safe default is 10%. Brand checks support sampled logo matching, required words and median color within a fixed region. Compression, resize, stylization, occlusion and OCR errors can all trigger flags.
4. **Editorial** inspects the timeline, offline media and captions. Hunspell flags possible spelling errors in English or Spanish where installed. Default reading limits are two lines, 42 characters per line, 20 characters per second and 0.8–7 seconds per cue. Whisper overlap is approximate. Names and translations need a human.
5. **Revisions** compares same-index picture changes and timestamps, unpaired tails and first-track audio hashes after normalization to PCM stereo 48 kHz. The detailed export includes per-frame changed percentage and average difference. Compare locked timelines. Use the separate Frame Aligner comparison for drift. Notes use frame intervals and one of text, remove_text, changed or unchanged. An unstructured note remains unverified. Evidence does not establish creative intent.
6. **Local AI** checks interview questions against actual timed transcript quotes and samples visual consistency in anatomy, wardrobe, props and geometry. The local endpoint is fixed to 127.0.0.1 port 18080. It must support OpenAI-style chat and image inputs. No remote fallback. Choose 2–9 frames of one shot in Edit brief. Sparse panels cannot detect every temporal issue. Model responses are leads, including when the model claims stability.

## Example project rules

~~~json
{
  "language": "es",
  "mouth": [0.42, 0.48, 0.10, 0.07],
  "safe_margin": 0.1,
  "ocr_step": 12,
  "graphics": [{"text": "$249", "start": 12, "end": 90}],
  "brand": {"required": ["SUMMIT"], "region": [0.1, 0.1, 0.05, 0.05], "rgb": [220, 50, 20], "tolerance": 25},
  "questions": ["What is the ticket price?"],
  "notes": [
    {"note":"Update the price","test":"text","value":"$249","start":12,"end":90},
    {"note":"Preserve the opening","test":"unchanged","start":0,"end":11},
    {"note":"Conform audio","test":"field","field":"Sample rate","value":"48000"}
  ],
  "cleanup": ["60","clicks","noise"],
  "vision_frames": [12,24,36],
  "clips": {"interview.mov":{"language":"en"}}
}
~~~

Regions use normalized left, top, width, height. Candidate settings inherit from the source filename. Editor overrides are clip-specific. Use the time of the exported clip. A version change includes compression differences. Review flags in context.

## Two output tools

**Clean audio → WAV** processes at most five minutes of zero-based mono or stereo. Choose filters under Edit brief. Audition before and after and verify that the dialogue and transients survived. A quiet gap can use an explicitly selected short donor from the recording, for example a room_tone rule of [{"start":1.1,"end":1.9,"copy_from":0.1}] in seconds. The source and donor must be quiet. No speech is invented. Nothing is inserted into the master automatically.

**Build review package** requires a verified candidate. It creates a private working ZIP containing the ProRes MOV, an H.264/AAC MP4 review derivative and a manifest with SHA-256 values. Paths include case, version and a run suffix. Verify the master and sign off before any external delivery. Export review separately to retain the private evidence and frame maps.

## Agent and reproduction

The agent chooses the tools and reference. Only use registered IDs. For example after inspect V01 the action qc V01 all V02 requests the six groups. Individual groups are picture, audio, graphics, edit, versions and ai. The findings action takes an asset ID and a key, for example findings V01 subtitles. cleanup V01 and package C01 create derived artifacts. Local inference and OCR can take time. If sandbox permissions prevent a check, run the group from the desk and use the recorded evidence. Never authorize broader access merely to turn a missing check into a pass.

Run .venv-local/bin/python -EsB -m unittest -v test_suite test_system for local fixtures. bash test_workflow.sh exercises the actual local model when available. bash check_suite.sh CASE uses the GB10 browser test environment on the resulting demo. A model error is recorded per screen, so inspect returned statuses even when the overall command completed.
