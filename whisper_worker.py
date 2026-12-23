"""Offline Spanish ASR for short 16 kHz PCM inputs. No script or prompt."""
import json
from pathlib import Path
import sys
import time


def segments(audio, np):
    # 20 ms RMS windows, split after 500 ms below -40 dBFS.
    windows = np.pad(audio, (0, (-len(audio)) % 320)).reshape(-1, 320)
    active = np.flatnonzero(np.mean(windows**2, axis=1) >= 0.0001)
    if not len(active):
        return []
    groups = np.split(active, np.flatnonzero(np.diff(active) > 25) + 1)
    return [(max(0, int(g[0])*320-3200), min(len(audio), (int(g[-1])+1)*320+3200))
            for g in groups if len(g) >= 5]


def speech_windows(audio, np):
    """Group nearby activity and split long passages at a low-energy boundary."""
    groups = []
    for a, b in segments(audio, np):
        if groups and a-groups[-1][1] < 16000 and b-groups[-1][0] <= 16000*12:
            groups[-1] = (groups[-1][0], b)
        else:
            groups.append((a,b))
    for a, b in groups:
        while b-a > 16000*14:
            search = audio[a+16000*9:a+16000*13].reshape(-1, 800)
            end = a+16000*9+int(np.argmin(np.mean(search**2,axis=1)))*800+400
            yield a, end
            a = end
        yield a, b


def transcribe(path, full=False, long=False, voice_full=False):
    import numpy as np
    import torch
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    audio = np.fromfile(path, dtype="<i2").astype(np.float32) / 32768
    if not np.any(audio):
        raise ValueError("empty or digital silence")
    chunks = [(0, len(audio))] if full else segments(audio, np)
    if long:
        chunks = list(speech_windows(audio, np))
    if voice_full:
        chunks=[]
        left=0
        while len(audio)-left>24*16000:
            section=audio[left+14*16000:left+20*16000].reshape(-1,1600)
            end=left+14*16000+int(np.argmin(np.mean(section**2,axis=1)))*1600+800
            chunks.append((left,end))
            left=end
        chunks.append((left,len(audio)))
    if not chunks:
        raise ValueError("no sustained audio above threshold")
    folder = Path(__file__).resolve().parent / ".speech/whisper-small"
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        torch.set_num_threads(4)
    dtype = torch.float16 if device == "cuda" else torch.float32
    processor = WhisperProcessor.from_pretrained(folder, local_files_only=True)
    model = WhisperForConditionalGeneration.from_pretrained(
        folder, local_files_only=True, dtype=dtype).to(device).eval()
    output = []
    start = time.monotonic()
    with torch.inference_mode():
        for left, right in chunks:
            inputs = processor(audio[left:right], sampling_rate=16000,
                               return_attention_mask=True, return_tensors="pt")
            tokens = model.generate(input_features=inputs.input_features.to(device, dtype=dtype),
                                    attention_mask=inputs.attention_mask.to(device),
                                    language="en" if voice_full else None if long else "es", task="transcribe", max_new_tokens=128,
                                    do_sample=False)
            if long and tokens.shape[-1] >= 128:
                output.append(dict(start_ms=left//16, end_ms=right//16, text="", issue="token_limit"))
                continue
            if tokens.shape[-1] >= 128:
                raise ValueError("possible truncated transcript")
            text = processor.batch_decode(tokens, skip_special_tokens=True)[0].strip()
            if long and not text:
                output.append(dict(start_ms=left//16, end_ms=right//16, text="", issue="empty"))
                continue
            if not text:
                raise ValueError("empty transcript")
            output.append(dict(start_ms=left//16, end_ms=right//16, text=text))
    metrics = dict(device=str(tokens.device), model_device=str(model.device),
                   segments=output, inference_s=time.monotonic()-start)
    if device == "cuda":
        metrics.update(gpu=torch.cuda.get_device_name(), peak_allocated=torch.cuda.max_memory_allocated())
    return metrics


if __name__ == "__main__":
    print(json.dumps(transcribe(sys.argv[1], "--full" in sys.argv[2:], "--long" in sys.argv[2:], "--voice-full" in sys.argv[2:]), ensure_ascii=False))
