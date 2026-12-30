"""One connected utterance, word-timed visual beats, one intentional quiz pause."""

import math
import re
import wave
from fractions import Fraction

from .contracts import Equality, Evaluation, PolynomialLimit
from .errors import ReelError
from .io import write_json
from .planning import ground_value

SMALL = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def aliases(value):
    value = Fraction(value)
    out = [str(value)]
    if value.denominator != 1:
        numerators = aliases(Fraction(value.numerator))
        denominators = aliases(Fraction(value.denominator))
        out.extend(
            f"{n} {operation} {d}"
            for n in numerators
            for d in denominators
            for operation in ["over", "divided by"]
        )
        names = {
            2: ("half", "halves"),
            3: ("third", "thirds"),
            4: ("quarter", "quarters"),
            5: ("fifth", "fifths"),
            8: ("eighth", "eighths"),
        }
        if value.denominator in names:
            singular, plural = names[value.denominator]
            out.extend(
                n + " " + (singular if abs(value.numerator) == 1 else plural) for n in numerators
            )
        reduced = value.denominator
        for factor in [2, 5]:
            while reduced % factor == 0:
                reduced //= factor
        if reduced == 1:
            from decimal import Decimal

            decimal = format(Decimal(value.numerator) / Decimal(value.denominator), "f")
            out.append(decimal)
            whole, _, digits = decimal.lstrip("-").partition(".")
            if digits:
                tails = " ".join(SMALL[int(d)] for d in digits)
                prefixes = ["minus ", "negative "] if value < 0 else [""]
                out.extend(prefix + head + " point " + tails for prefix in prefixes for head in aliases(Fraction(whole)))
        return list(dict.fromkeys(out))
    n = abs(value.numerator)

    def words(k):
        if k < 20:
            return SMALL[k]
        if k < 100:
            return TENS[k // 10] + (" " + SMALL[k % 10] if k % 10 else "")
        if k < 1000:
            return SMALL[k // 100] + " hundred" + (" " + words(k % 100) if k % 100 else "")
        return str(k)

    name = words(n)
    out += (
        [name, name.replace(" ", "-")]
        if value >= 0
        else ["minus " + name, "negative " + name, "minus " + str(n)]
    )
    return out


def spoken_target(beat, lesson):
    if lesson is None:
        return []
    claims = {c.claim_id: c for c in lesson.claims}
    target = beat.target_ref
    try:
        if beat.action in {"point", "secant", "approach"} and target in lesson.expression_table:
            return aliases(ground_value(lesson.expression_table[target]))
        c = claims.get(target)
        if c is None:
            return []
        if beat.action == "calculate":
            from .narrative import EXPR_ADAPTER
            from .visual_math import ground

            step = lesson.extensions["visual_math"]["calculation_steps"][target][beat.step_index]
            return aliases(ground(EXPR_ADAPTER.validate_python(step["operation"]["after"])))
        if beat.action in {"substitute", "question"}:
            ref = (
                next(iter(c.substitutions.values()))
                if isinstance(c, Evaluation) and c.substitutions
                else c.approach
                if isinstance(c, PolynomialLimit)
                else None
            )
        else:
            ref = c.rhs_ref if isinstance(c, Equality) else c.expected_ref
        return aliases(ground_value(lesson.expression_table[ref])) if ref else []
    except ValueError:
        return []


def speech_request(storyboard, work, lesson=None):
    from .media import spoken_text

    text = ""
    beats = []
    scenes = []
    for scene in storyboard.scenes:
        scene_start = len(text) + (1 if text else 0)
        for beat in scene.beats:
            normalized = spoken_text(beat.text)
            if text:
                text += " "
            start = len(text)
            text += normalized
            beats.append(
                {
                    "beat_id": beat.beat_id,
                    "scene_id": scene.scene_id,
                    "action": beat.action,
                    "target_ref": beat.target_ref,
                    "step_index": beat.step_index,
                    "text": normalized,
                    "char_start": start,
                    "char_end": len(text),
                    "anchor_aliases": spoken_target(beat, lesson),
                }
            )
        scenes.append(
            {
                "scene_id": scene.scene_id,
                "char_start": scene_start,
                "char_end": len(text),
                "checkpoint": scene.visual == "checkpoint",
            }
        )
    return [
        {
            "segment_id": "continuous",
            "scene_id": "continuous",
            "caption_text": text,
            "text": text,
            "output": str((work / "continuous.wav").resolve()),
            "beats": beats,
            "scene_spans": scenes,
        }
    ]


def caption_word_groups(text, words, start_char, end_char):
    """Fit exact source spans, including punctuation outside timed words."""
    from .media import wrap_caption

    group = []
    for index, word in enumerate(words):
        through = words[index + 1]["char_start"] if index + 1 < len(words) else end_char
        candidate = text[start_char:through].strip()
        if group and (len(wrap_caption(candidate)) > 2 or len(candidate) > 95):
            yield group, start_char, word["char_start"]
            start_char = word["char_start"]
            group = []
            candidate = text[start_char:through].strip()
        if len(wrap_caption(candidate)) > 2:
            raise ReelError("caption_overflow", "A source span cannot fit two readable caption lines", 4)
        group.append(word)
    if group:
        yield group, start_char, end_char


def timeline(storyboard, requested, speech, work):
    import numpy as np
    from scipy.signal import resample_poly

    item = requested[0]
    result = speech["segments"][0]
    if result["text"] != item["text"] or not result.get("words"):
        raise ReelError(
            "speech_alignment_missing",
            "Connected speech must have exact source-matched word timings",
            4,
        )
    words = result["words"]
    if not all(
        0 <= w["char_start"] < w["char_end"] <= len(item["text"])
        and 0 <= w["start_s"] < w["end_s"] <= result["duration_s"]
        for w in words
    ):
        raise ReelError("speech_alignment_invalid", "Word timings leave the source/audio bounds", 4)
    if not all(
        a["start_s"] <= b["start_s"] and a["char_end"] <= b["char_start"]
        for a, b in zip(words, words[1:], strict=False)
    ):
        raise ReelError("speech_alignment_invalid", "Word timings/source spans must be ordered", 4)
    quiz = next(s for s in item["scene_spans"] if s["checkpoint"])
    before = [
        w
        for w in words
        if w["char_end"] <= quiz["char_end"] and any(c.isalnum() for c in w["text"])
    ]
    after = [
        w
        for w in words
        if w["char_start"] >= quiz["char_end"] and any(c.isalnum() for c in w["text"])
    ]
    if not before or not after:
        raise ReelError(
            "checkpoint_alignment", "Question and answer must have separate timed words", 4
        )
    cut = (before[-1]["end_s"] + after[0]["start_s"]) / 2
    lead_frames, pause_frames, tail_frames = 3, 60, 45

    def frame(t):
        return round(t * 30) + lead_frames + (pause_frames if t >= cut else 0)

    with wave.open(result["output"], "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ReelError("speech_format", "Connected speech must be mono PCM16", 4)
        raw = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32)
        rate = wav.getframerate()
    divisor = math.gcd(rate, 48000)
    audio = resample_poly(raw, 48000 // divisor, rate // divisor)
    audio = np.clip(audio, -32768, 32767).astype(np.int16)
    # Insert the thinking pause at a quiet point inside the phoneme gap,
    # never at an arbitrary caption boundary or inside a spoken word.
    lo, hi = round(before[-1]["end_s"] * 48000), round(after[0]["start_s"] * 48000)
    if hi - lo < 240:
        raise ReelError(
            "checkpoint_pause_alignment",
            "Question and answer need a clear phoneme gap for the thinking pause",
            4,
        )
    candidates = list(range(lo + 1, hi, 120))

    def energy(at):
        region = audio[max(0, at - 120) : min(len(audio), at + 120)].astype(np.float64) / 32768
        return float(np.sqrt(np.mean(region * region)))

    cut_sample = min(candidates, key=energy)
    boundary_dbfs = 20 * math.log10(max(energy(cut_sample), 1e-12))
    if boundary_dbfs > -28:
        raise ReelError(
            "checkpoint_pause_alignment",
            "No quiet question/answer boundary found for a clean thinking pause",
            4,
        )
    cut = cut_sample / 48000
    cut_sample = round(cut * 48000)
    if not 0 < cut_sample < len(audio):
        raise ReelError(
            "checkpoint_alignment", "Thinking pause cannot be inserted outside narration", 4
        )
    fade = min(120, cut_sample, len(audio) - cut_sample)
    audio[cut_sample - fade : cut_sample] = (
        audio[cut_sample - fade : cut_sample].astype(np.float32) * np.linspace(1, 0, fade)
    ).astype(np.int16)
    audio[cut_sample : cut_sample + fade] = (
        audio[cut_sample : cut_sample + fade].astype(np.float32) * np.linspace(0, 1, fade)
    ).astype(np.int16)
    samples = np.concatenate(
        [
            np.zeros(lead_frames * 1600, dtype=np.int16),
            audio[:cut_sample],
            np.zeros(pause_frames * 1600, dtype=np.int16),
            audio[cut_sample:],
            np.zeros(tail_frames * 1600, dtype=np.int16),
        ]
    )
    total_frames = math.ceil(len(samples) / 1600)
    samples = np.pad(samples, (0, total_frames * 1600 - len(samples)))
    if not 15 <= total_frames / 30 <= 60:
        raise ReelError(
            "duration_out_of_range",
            f"Connected narration produces {total_frames / 30:.2f}s; simplify the story",
            4,
        )
    captions = []
    events = []
    scene_starts = {}
    for beat in item["beats"]:
        selected = [
            w
            for w in words
            if w["char_start"] < beat["char_end"] and w["char_end"] > beat["char_start"]
        ]
        lexical = [w for w in selected if any(c.isalnum() for c in w["text"])]
        if not lexical:
            raise ReelError("beat_alignment", f"No spoken words for {beat['beat_id']}", 4)
        anchor = lexical[-1] if beat["action"] == "result" else lexical[0]
        if beat["action"] in {
            "result",
            "calculate",
            "substitute",
            "question",
            "point",
            "rise",
            "run",
        }:
            for alias in beat["anchor_aliases"]:
                match = re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", beat["text"], re.I)
                if match:
                    at = beat["char_start"] + match.start()
                    anchor = next(
                        (w for w in lexical if w["char_start"] <= at < w["char_end"]), anchor
                    )
                    break
        start = frame(lexical[0]["start_s"])
        scene_starts.setdefault(beat["scene_id"], start)
        events.append(
            {
                "beat_id": beat["beat_id"],
                "scene_id": beat["scene_id"],
                "action": beat["action"],
                "target_ref": beat["target_ref"],
                "step_index": beat["step_index"],
                "start_frame": frame(anchor["start_s"]),
                "speech_start_frame": start,
                "speech_end_frame_exclusive": frame(lexical[-1]["end_s"]),
            }
        )
        for group, group_start, group_end in caption_word_groups(
            item["text"], lexical, beat["char_start"], beat["char_end"]
        ):
            text = item["text"][group_start:group_end].strip()
            captions.append(
                {
                    "segment_id": beat["beat_id"] + f".{len(captions)}",
                    "scene_id": beat["scene_id"],
                    "text": text,
                    "start_frame": frame(group[0]["start_s"]),
                    "end_frame_exclusive": frame(group[-1]["end_s"]),
                }
            )
    for a, b in zip(captions, captions[1:], strict=False):
        a["end_frame_exclusive"] = b["start_frame"]
    captions[-1]["end_frame_exclusive"] = total_frames
    scenes = []
    for i, scene in enumerate(storyboard.scenes):
        start = 0 if i == 0 else scene_starts[scene.scene_id]
        end = (
            scene_starts[storyboard.scenes[i + 1].scene_id]
            if i + 1 < len(storyboard.scenes)
            else total_frames
        )
        scenes.append(
            {
                "scene_id": scene.scene_id,
                "start_frame": start,
                "end_frame_exclusive": end,
                "frame_count": end - start,
            }
        )
    work.mkdir(parents=True, exist_ok=True)
    master = work / "narration.wav"
    with wave.open(str(master), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(48000)
        wav.writeframes(samples.tobytes())
    output = {
        "frame_rate": 30,
        "total_frames": total_frames,
        "duration_s": total_frames / 30,
        "audio_sample_rate_hz": 48000,
        "audio_sample_count": len(samples),
        "scenes": scenes,
        "captions": captions,
        "narration": str(master),
        "events": sorted(events, key=lambda e: e["start_frame"]),
        "speech_text": item["text"],
        "alignment": result["alignment"],
        "continuous_model_chunks": len(result["chunks"]),
        "final_reading_hold": {
            "start_frame": total_frames - tail_frames,
            "end_frame_exclusive": total_frames,
            "frame_count": tail_frames,
            "audio": "silence",
        },
        "intentional_pauses": [
            {
                "kind": "checkpoint",
                "start_frame": round(cut * 30) + lead_frames,
                "frame_count": pause_frames,
                "boundary_rms_dbfs": boundary_dbfs,
            }
        ],
        "word_timings": [
            {
                **w,
                "source_start_s": w["start_s"],
                "source_end_s": w["end_s"],
                "start_s": frame(w["start_s"]) / 30,
                "end_s": frame(w["end_s"]) / 30,
                "start_frame": frame(w["start_s"]),
                "end_frame_exclusive": frame(w["end_s"]),
            }
            for w in words
        ],
    }
    write_json(work / "timeline.json", output)
    return output
