def extract_video_props(probe_data):
    """Extract video stream properties."""
    streams = probe_data.get("streams", [])
    for s in streams:
        if s.get("codec_type") == "video":
            w = s.get("width", 0)
            h = s.get("height", 0)
            fps = s.get("r_frame_rate", "0/1")
            codec = s.get("codec_name", "unknown")
            # Parse fps fraction
            try:
                num, den = fps.split("/")
                fps_val = int(num) / int(den) if int(den) != 0 else 0
            except (ValueError, ZeroDivisionError):
                fps_val = 0
            return {
                "width": w,
                "height": h,
                "r_frame_rate": fps,
                "fps_decimal": round(fps_val, 4),
                "codec_name": codec,
            }
    return None


def extract_audio_props(probe_data):
    """Extract audio stream properties. Returns list of audio streams."""
    streams = probe_data.get("streams", [])
    audio_streams = []
    for s in streams:
        if s.get("codec_type") == "audio":
            sr = s.get("sample_rate", 0)
            ch = s.get("channels", 0)
            try:
                sr_int = int(sr)
            except (ValueError, TypeError):
                sr_int = 0
            audio_streams.append({
                "sample_rate": sr_int,
                "channels": ch,
                "codec_name": s.get("codec_name", "unknown"),
            })
    return audio_streams


def check_platform(metric: dict, plat: dict) -> bool:
    """Return True if file passes a single platform's checks."""
    i = metric["input_i"]
    tp = metric["input_tp"]
    return abs(i - plat["target"]) <= plat["tol"] and tp <= plat["max_tp"]

