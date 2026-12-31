"""Pinned local Qwen3-TTS voice plus Whisper listening pass; nothing is downloaded here."""

import contextlib
import gc
import json
import sys
import time
from pathlib import Path


def main():
    request = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        import mlx.core as mx
        import numpy as np
        import soundfile as sf
        from mlx_audio.stt import load as load_listener
        from mlx_audio.tts.utils import load_model

        root = Path(request["model_path"])
        reference = root / "reference/reference.wav"
        transcript = (root / "reference/reference.txt").read_text().strip()
        if not reference.is_file() or not transcript:
            raise RuntimeError("Pinned voice reference missing; explicit provisioning required")
        started = time.monotonic()
        model = load_model(root / "tts")
        outputs = []
        for segment in request["segments"]:
            mx.random.seed(int(request["seed"]))
            parts, rate = [], None
            for result in model.generate(
                text=segment["text"],
                ref_audio=str(reference),
                ref_text=transcript,
                lang_code="english",
                max_tokens=int(request["max_tokens"]),
            ):
                parts.append(np.asarray(result.audio, dtype=np.float32).reshape(-1))
                rate = int(result.sample_rate)
            if not parts:
                raise RuntimeError("Speech worker returned no audio")
            audio = np.concatenate(parts)
            if len(audio) == 0 or not np.isfinite(audio).all():
                raise RuntimeError("Invalid speech samples")
            peak = float(np.abs(audio).max())
            if peak > 0.98:
                audio = audio * (0.98 / peak)
            sf.write(segment["output"], audio, rate, subtype="PCM_16")
            outputs.append(
                {
                    "segment_id": segment["segment_id"],
                    "text": segment["text"],
                    "output": segment["output"],
                    "sample_rate_hz": rate,
                    "sample_count": len(audio),
                    "duration_s": len(audio) / rate,
                }
            )
        spoken = time.monotonic() - started
        del model
        gc.collect()
        mx.clear_cache()
        listener = load_listener(str(root / "aligner"))
        if getattr(listener, "_processor", None) is None:
            raise RuntimeError("Pinned listening-model tokenizer missing")
        for item in outputs:
            heard = listener.generate(
                item["output"],
                language="en",
                word_timestamps=True,
                condition_on_previous_text=False,
                temperature=0.0,
            )
            item["heard"] = []
            for w in (w for s in heard.segments for w in s["words"]):
                # Pieces such as ".32" or "-two" continue the word before them.
                if item["heard"] and not w["word"].startswith(" "):
                    item["heard"][-1]["text"] += w["word"].strip()
                    item["heard"][-1]["end_s"] = float(w["end"])
                    continue
                item["heard"].append(
                    {
                        "text": w["word"].strip(),
                        "start_s": float(w["start"]),
                        "end_s": float(w["end"]),
                    }
                )
    print(
        json.dumps(
            {
                "segments": outputs,
                "elapsed_s": time.monotonic() - started,
                "speech_elapsed_s": spoken,
                "backend": "mlx-audio-qwen3-tts-reference",
                "voice": request["voice"],
                "seed": request["seed"],
                "peak_memory_bytes": int(mx.get_peak_memory()),
            }
        )
    )


if __name__ == "__main__":
    main()
