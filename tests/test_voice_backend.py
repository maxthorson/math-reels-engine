"""Word check, take selection and backend choice, without loading any model."""

import json
import wave
from pathlib import Path

import numpy as np
import pytest

from math_reels import local_models
from math_reels.errors import ReelError
from math_reels.word_alignment import align, differences, source_tokens, spoken_words


def heard(text, step=0.3):
    return [
        {"text": w, "start_s": i * step, "end_s": (i + 1) * step} for i, w in enumerate(text.split())
    ]


@pytest.mark.parametrize(
    "script,transcript",
    [
        ("x to the fourth is just four x's.", "x to the 4th is just 4x's."),
        ("One hundred and eight.", "108."),
        ("sixteen point three two", "16.32"),
        ("by one hundredth", "by 1/100th"),
        ("Three cubed is twenty-seven, times four.", "3 cubed is 27 times 4."),
        ("x cubed and x squared", "x³ and x²"),
        ("negative two", "-2"),
        ("a move of five metres", "a move of 5 meters"),
    ],
)
def test_spelling_variants_are_the_same_speech(script, transcript):
    assert differences(script, heard(transcript)) == []


@pytest.mark.parametrize(
    "script,transcript",
    [
        ("nudge one of them", "nudge them"),
        ("nudge one of them", "eight nudge one of them"),
        ("nudge one of them", "nudge one one of them"),
        ("three cubed is twenty seven", "three cubed is twenty eight"),
        ("by one hundredth", "by one hundred"),
        ("salt and pepper", "salt pepper"),
        ("the step is not zero", "the step is zero"),
    ],
)
def test_missing_extra_repeated_or_changed_words_fail(script, transcript):
    assert differences(script, heard(transcript))
    with pytest.raises(ReelError, match="differs from the script"):
        align(script, heard(transcript), 20, [True] * 2000)


def test_alignment_returns_exact_source_spans_and_trims_silence():
    text = "Why? One hundred and eight, then x's!"
    active = np.ones(400, bool)
    active[20:60] = False
    words = [
        {"text": "Why?", "start_s": 0.0, "end_s": 0.5},
        {"text": "108,", "start_s": 0.5, "end_s": 1.7},
        {"text": "then", "start_s": 1.7, "end_s": 2.0},
        {"text": "x's!", "start_s": 2.0, "end_s": 2.5},
    ]
    rows = align(text, words, 4.0, active)
    assert [r["text"] for r in rows] == ["Why", "One", "hundred", "and", "eight", "then", "x's"]
    assert all(text[r["char_start"] : r["char_end"]] == r["text"] for r in rows)
    assert all(a["end_s"] <= b["start_s"] for a, b in zip(rows, rows[1:], strict=False))
    assert rows[0]["end_s"] == pytest.approx(0.2) and rows[1]["start_s"] == pytest.approx(0.6)


@pytest.mark.parametrize("transcript", ["by one 100th now", "by 1/100th now", "by one hundredth now"])
def test_a_fraction_written_with_digits_can_still_be_timed(transcript):
    rows = align("by one hundredth now", heard(transcript), 20, np.ones(2000, bool))
    assert [r["text"] for r in rows] == ["by", "one", "hundredth", "now"]


def test_only_an_inaudible_joined_s_is_forgiven():
    assert differences("the others stay", heard("the other stay")) == []
    rows = align("the others stay", heard("the other stay"), 20, np.ones(2000, bool))
    assert [r["text"] for r in rows] == ["the", "others", "stay"]
    assert differences("the others move", heard("the other move"))
    assert differences("the others. So", heard("the other. So"))
    assert differences("the other stay", heard("the others stay"))


def test_signs_stay_with_their_numbers():
    assert source_tokens("at -3, (now)")[1:] == [("-3", 3), ("now", 8)]
    assert spoken_words("-3 and 1,000") == ["minus", "three", "and", "one", "thousand"]


class FakeIsolation:
    def __init__(self, transcripts):
        self.transcripts, self.seeds = list(transcripts), []

    def run(self, argv, work, reads, timeout, stdin):
        request = json.loads(stdin)
        self.seeds.append(request["seed"])
        segment = request["segments"][0]
        words = heard(self.transcripts.pop(0))
        with wave.open(segment["output"], "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(np.full(24000 * 4, 8000, "<i2").tobytes())
        row = {
            **segment, "sample_rate_hz": 24000, "sample_count": 96000, "duration_s": 4.0, "heard": words,
        }
        return {"returncode": 0, "stderr": "", "stdout": json.dumps({"segments": [row], "backend": "fixture", "seed": request["seed"]})}


PROFILE = {
    "speech_backend": "qwen3_tts_reference", "audio_path": "/models", "audio_python": "/python",
    "voice": "voice-a", "seed": 42, "speech_speed": 1.0,
}


def request(tmp_path, transcripts):
    isolation, reserved = FakeIsolation(transcripts), []
    segments = [{"segment_id": "continuous", "text": "four copies", "output": str(tmp_path / "continuous.wav")}]
    call = lambda: local_models.speech_request(PROFILE, segments, tmp_path, isolation, lambda: reserved.append(1))  # noqa: E731
    return call, isolation, reserved


def test_a_bad_take_is_kept_and_the_next_fixed_seed_is_used(tmp_path):
    call, isolation, reserved = request(tmp_path, ["eight four copies", "4 copies"])
    result = call()
    assert result["take"] == 2 and isolation.seeds == [42, 43] and len(reserved) == 1
    assert "eight" in result["rejected_takes"][0]["reason"]
    assert (tmp_path / "take-1/continuous.wav").is_file() and (tmp_path / "take-1/rejected.json").is_file()
    assert result["segments"][0]["words"][0]["text"] == "four"
    assert result["segments"][0]["alignment"].startswith("whisper")


def test_speech_fails_when_no_take_says_the_script(tmp_path):
    call, isolation, _ = request(tmp_path, ["copies"] * 3)
    with pytest.raises(ReelError, match="No take spoke"):
        call()
    assert isolation.seeds == [42, 43, 44]


def test_profiles_choose_the_backend_and_old_profiles_stay_kokoro():
    assert local_models.speech_worker({}) == "audio"
    assert local_models.speech_worker(PROFILE) == "voice"
    with pytest.raises(ReelError, match="Unknown"):
        local_models.speech_worker({"speech_backend": "cloud"})
    pinned = {**PROFILE, "network": "deny", "model_revision": "a", "audio_revision": "b"}
    assert local_models.verify_profile(pinned, verify=False)
    with pytest.raises(ReelError, match="speed"):
        local_models.verify_profile({**pinned, "speech_speed": 0.9}, verify=False)


def test_default_profile_pins_the_model_reference_and_aligner():
    root = Path(local_models.ROOT)
    spec = json.loads((root / "config/voice-a-assets.json").read_text())
    profile = json.loads(local_models.DEFAULT_PROFILE.read_text())
    pinned = {a["sha256"] for a in profile["assets"]}
    assert {f["sha256"] for f in spec["files"]} <= pinned
    assert profile["network"] == "deny" and profile["speech_backend"] == "qwen3_tts_reference"
    kokoro = json.loads((root / "config/profiles/local14.json").read_text())
    assert local_models.speech_worker(kokoro) == "audio"
