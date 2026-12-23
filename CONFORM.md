# Agentic Conform

Use the **Agentic Conform** panel for turnover between offline editing and finishing. This workflow reads registered originals. It never takes video pixels from a proxy to make an online plate.

## From camera to editorial

1. Choose **Open folder** with self-contained originals. Check source filenames, color and timebase. Select **Prepare edit proxies**, drag **Drag conform to Perplexity** to Local chat and send. The agent can inspect the inventory, choose supported originals and verify outputs. For a direct render use **ProRes Proxy · 720p**.
2. Download **Edit proxies**. The MOV files are 1280×720 ProRes Proxy, 10-bit 4:2:2, scaled to fit with padding, at the original frame rate. Audio, when supported, is PCM24 at 48 kHz. A missing source TC is assigned 01:00:00:00 NDF. Each filename starts with a stable reel token derived from the source SHA-256. Keep that token and do not reinterpret clip frame rate. For a full-resolution work file, select one original and use **UHD HQ**. Converting compressed footage to ProRes does not recover lost detail.
3. Import the MOVs directly into the editor. A common-rate batch also includes a picture-only Stringout.xml and Stringout.edl if it fits a 24-hour timecode day. Reconnect moved media if needed. Keep separate WAV stems in the original editing project. The generated picture sequence does not reconstruct audio edits.
4. Duplicate the edited sequence, flatten video to one track, remove speed effects and transitions from the turnover copy and retain the original edit for final assembly. Export FCP 7 XML if possible. Other options are a simple FCPXML spine or CMX EDL with non-drop timecode, reel identifiers and clip names. Ensure XML in/out values refer to local clip frames. EDL must use source timecode, not zero-relative times. Use one frame rate throughout. If using proxy attachment instead of direct import, check whether exported names and timecodes refer to the originals.

## From locked cut to finishing

1. In the same case choose **Import edit** and select the XML or EDL. A snapshot is retained for the run. Choose **Check cuts**. Confirm the number, source, timecode and duration of every cut before committing to a large render. Ambiguous names, unsupported edits or missing sources must be fixed in editorial.
2. Set handles, e.g. 8 extra source frames on each side. Choose **Conform selected shots** and drag the dedicated task into Perplexity, or press **Pull UHD selects**. Handles stop at the available source boundaries.
3. Download the shot package. Each event gets an individual 3840×2160 ProRes 422 HQ MOV with a new reel and the TC of its first handled frame. Online.xml and Online.edl point at those plates and cut off the extra handles. Conform.json records frame ranges, original hashes and output hashes. In and out ranges are zero-based and end-exclusive. Verify on the actual NLE before any approval.
4. HDR_queue.csv is a work list for an external HDR application or colorist. No HDR pixels, PQ/HLG transfer, tone mapping or external submission are produced. Validate the source color transform and creative intent with the colorist. For VFX, use these plates for a first slap comp. Preserve original timing and frame count including handles. Compare each return against its corresponding plate in Post Supervisor. This is a separate QC action. The tool does not invoke Beeble, enforce a performance match or import a final mix.

## Local tools

Run ./go CASE conform inventory, then ./go CASE conform proxies or ./go CASE conform online V01. For a registered timeline run ./go CASE conform plan T01 followed by ./go CASE conform plates T01 8. Read the returned run's Conform.json and the trace. When the panel shows existing renders, start a new demo for an independent agent test. Repeating a render creates another run.

Supported input is restricted to a single square-pixel constant-rate YUV video, non-drop source timecode and zero or more co-starting mono/stereo audio tracks with matching duration. Confirm unspecified scan and color tags manually. Sources with interlacing, rotation, HDR transfer, drop-frame TC, mixed rates, complex effects, compositing layers, multicam, unsupported tracks, retimes, gaps or transitions need manual preparation. This is a picture interchange subset. It cannot guarantee that every NLE-specific effect or metadata field will be recognized. The check reads exported XML and EDL back with the same parser. Always compare with the editor's reference movie.

The job runs entirely on the workstation. Archives may include literal local relink paths. Treat them as private. The job requires space for MOVs and their ZIP copies.

## Reproduce

Run .venv-local/bin/python -EsB -m unittest -v test_conform and bash check_conform.sh CASE on a test case with prepared edit downloads and T01. The Summit demo uses two short cuts on one original. The older edit.edl is deliberately unresolved. It exercises the offline media inspector.
