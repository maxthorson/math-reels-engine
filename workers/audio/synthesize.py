"""Pinned local Kokoro/voice synthesis; no model installation path exists here."""

import contextlib
import json
import sys
import time
from pathlib import Path


def main():
    request = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        import numpy as np
        import soundfile as sf
        import spacy
        from mlx_audio.tts.utils import load_model
        from mlx_audio.tts.models.kokoro.pipeline import KokoroPipeline

        if not spacy.util.is_package("en_core_web_sm"):
            raise RuntimeError(
                "English pronunciation assets missing; explicit provisioning required"
            )
        model_path = Path(request["model_path"])
        voice = model_path / "voices/af_heart.safetensors"
        if not voice.is_file():
            raise RuntimeError("Pinned local safetensors voice missing")
        started = time.monotonic()
        model = load_model(model_path, model_type="kokoro")
        pipeline = KokoroPipeline(
            lang_code="a",
            model=model,
            repo_id="mlx-community/Kokoro-82M-bf16",
            model_path=model_path,
        )
        outputs = []
        speed = float(request.get("speed", 1.0))
        if not 0.75 <= speed <= 1.1:
            raise RuntimeError("Speech speed outside the configured local profile bounds")
        for segment in request["segments"]:
            chunks = []
            words, chunk_records, cursor, sample_offset = [], [], 0, 0
            rate = int(model.sample_rate)
            # Use the pinned pipeline Result API: the model's convenience
            # generate() wrapper discards its predicted token timestamps.
            for result in pipeline(
                segment["text"], voice=str(voice), speed=speed, split_pattern=None
            ):
                samples = np.asarray(result.audio).reshape(-1)
                duration = len(samples) / rate
                chunk_start = cursor
                for token in result.tokens or []:
                    token_text = token.text
                    at = segment["text"].find(token_text, cursor)
                    if at < 0:
                        raise RuntimeError(
                            f"Speech token cannot be aligned to source text: {token_text!r}"
                        )
                    cursor = at + len(token_text)
                    if token.start_ts is None or token.end_ts is None:
                        if any(c.isalnum() for c in token_text):
                            raise RuntimeError(
                                f"Speech word lacks a phoneme timestamp: {token_text!r}"
                            )
                        continue
                    start = max(0, float(token.start_ts))
                    end = min(duration, float(token.end_ts))
                    if not 0 <= start < end <= duration or float(token.end_ts) > duration + 0.15:
                        raise RuntimeError("Invalid predicted word timing")
                    words.append(
                        {
                            "text": token_text,
                            "char_start": at,
                            "char_end": cursor,
                            "start_s": sample_offset / rate + start,
                            "end_s": sample_offset / rate + end,
                        }
                    )
                chunk_records.append(
                    {
                        "char_start": chunk_start,
                        "char_end": cursor,
                        "sample_start": sample_offset,
                        "sample_count": len(samples),
                        "phonemes": len(result.phonemes),
                    }
                )
                chunks.append(samples)
                sample_offset += len(samples)
            if not chunks:
                raise RuntimeError("Speech worker returned no audio")
            audio = np.concatenate(chunks)
            if len(audio) == 0 or not np.isfinite(audio).all():
                raise RuntimeError("Invalid speech samples")
            target = Path(segment["output"])
            sf.write(target, audio, rate, subtype="PCM_16")
            outputs.append(
                {
                    "segment_id": segment["segment_id"],
                    "text": segment["text"],
                    "output": str(target),
                    "sample_rate_hz": rate,
                    "sample_count": len(audio),
                    "duration_s": len(audio) / rate,
                    "words": words,
                    "chunks": chunk_records,
                    "alignment": "kokoro_predicted_phoneme_durations",
                }
            )
    print(
        json.dumps(
            {
                "segments": outputs,
                "elapsed_s": time.monotonic() - started,
                "backend": "mlx-audio-kokoro",
                "voice": "af_heart",
                "speed": speed,
            }
        )
    )


if __name__ == "__main__":
    main()
