# Batch standards

Open Batch standards. Enter a project code and version. Match one registered original or choose Custom frame size & FPS. Scan originals before building. Changing settings requires a fresh scan. Drag to Perplexity delegates the same settings to the local agent. Original IDs and version labels are separate, as in SUMMIT_V02_v003.mov.

The batch includes all registered originals. Names and extensions are case sensitive. Files already at target size and rate are byte copies with their original container. Changed video is encoded to ProRes HQ MOV with PCM for audio. Resizing fits the whole frame with padding. A rate mismatch blocks the batch until conversion is enabled. This uses drop/repeat at playback speed, never interpolation. Check cadence and sync before relinking. Video length may round by up to half an output frame. Source and output timecode, ranges, hashes and duration deltas are in relink.json. Missing TC is assigned for reporting and transcoded media. Renamed byte copies retain their original metadata.

The conform input restrictions apply. Unsupported or ambiguous sources block the batch. Use a supported reference or explicit dimensions. Original edits are left untouched. This tool does not rewrite your NLE project or certify delivery.

    ./go CASE standard scan SUMMIT v001 V01 native keep
    ./go CASE standard scan SUMMIT v001 1920x1080 24000/1001 convert
    ./go CASE standard build SCAN_ID
    ./go CASE standard status
    .venv-local/bin/python -EsB -m unittest test_standard test_slap test_conform
