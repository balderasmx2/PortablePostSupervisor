# Provenance

This integration reuses the owner's Conductor functions extract_video_props, extract_audio_props and check_platform from conductor_scan.py and conductor_audio.py. It replaces fixed output paths, static delivery rules and ambiguous meter fallbacks. Guardian informs the risk and review workflow. No legacy Guardian service, NemoClaw, OpenShell or vLLM installation is performed.

Portable Frame Aligner provides align.py. The optical flow midpoint comes from Portable Motion. Draft extraction and the training PDF builder are adapted from Portable Broadcast. Wrap supplies the optional external speech worker. DIT-style hashing, sampled face screening, same-index continuity flags and the handoff report are implemented here. Original applications and input files remain separate.
