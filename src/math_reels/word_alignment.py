"""Check that generated speech says the exact script, then time each source word.

The listening model hears sound, not spelling, so both sides are reduced to the
same spoken letters first. Only spelling variants and true homophones are
merged. Anything else that differs is a missing, extra or changed word.
"""

import difflib
import re
import wave

from .errors import ReelError
from .narrative_timing import SMALL, TENS

METHOD = "whisper_large_v3_turbo_cross_attention_words"
ORDINALS = {
    "one": "first",
    "two": "second",
    "three": "third",
    "five": "fifth",
    "eight": "eighth",
    "nine": "ninth",
    "twelve": "twelfth",
}
SAME_SOUND = {
    "to": "two",
    "too": "two",
    "for": "four",
    "ate": "eight",
    "won": "one",
    "oh": "zero",
    "okay": "ok",
    "metre": "meter",
    "metres": "meters",
    "centre": "center",
    "colour": "color",
    "negative": "minus",
}
NUMBER_WORDS = {*SMALL, *TENS[2:], "hundred", "thousand"}


def integer_words(n):
    if n < 20:
        return SMALL[n]
    if n < 100:
        return TENS[n // 10] + (" " + SMALL[n % 10] if n % 10 else "")
    if n < 1000:
        return SMALL[n // 100] + " hundred" + (" " + integer_words(n % 100) if n % 100 else "")
    if n < 1_000_000:
        rest = n % 1000
        return integer_words(n // 1000) + " thousand" + (" " + integer_words(rest) if rest else "")
    return " ".join(SMALL[int(d)] for d in str(n))


def ordinal_words(n):
    head, _, last = integer_words(n).rpartition(" ")
    if last in ORDINALS:
        last = ORDINALS[last]
    else:
        last = last[:-1] + "ieth" if last.endswith("y") else last + "th"
    return (head + " " + last).strip()


def _power(exponent):
    n = int(exponent)
    return {2: " squared ", 3: " cubed "}.get(n, f" to the {ordinal_words(n)} ")


def spoken_words(text):
    """Plain lower-case words for one script passage or one heard word."""
    text = text.lower().replace("’", "'").replace("‘", "'")
    text = re.sub(
        "[⁰¹²³⁴⁵⁶⁷⁸⁹]+",
        lambda m: "^" + m[0].translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")),
        text,
    )
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    text = re.sub(r"\^\s*(\d+)", lambda m: _power(m[1]), text)
    text = re.sub(r"\b1/(\d+)(?:st|nd|rd|th)\b", lambda m: f"one {m[1]}th", text)
    # "one 100th" is spoken "one hundredth", not "one one hundredth".
    text = re.sub(
        r"(\bone\s+)?(\d+)(?:st|nd|rd|th)\b",
        lambda m: f" {m[1] or ''}{ordinal_words(int(m[2])).removeprefix('one ' if m[1] else ' ')} ",
        text,
    )
    text = re.sub(
        r"(\d*)\.(\d+)",
        lambda m: f" {integer_words(int(m[1] or 0))} point "
        + " ".join(SMALL[int(d)] for d in m[2])
        + " ",
        text,
    )
    text = re.sub(r"(?<![\w)])[-−](?=\s*\d)", " minus ", text)
    text = re.sub(r"\d+", lambda m: f" {integer_words(int(m[0]))} ", text)
    for symbol, word in {"=": "equals", "+": "plus", "×": "times", "%": "percent"}.items():
        text = text.replace(symbol, f" {word} ")
    words = re.sub(r"[^a-z' ]", " ", text).replace("'", "").split()
    return [SAME_SOUND.get(w, w) for w in words]


def _drop_number_and(items, word_of):
    """'One hundred and eight' and a heard '108' are the same number."""
    return [
        item
        for i, item in enumerate(items)
        if not (
            word_of(item) == "and"
            and 0 < i < len(items) - 1
            and word_of(items[i - 1]) == "hundred"
            and word_of(items[i + 1]) in NUMBER_WORDS
        )
    ]


def source_tokens(text):
    tokens = []
    for match in re.finditer(r"\S+", text):
        inner = re.search(r"[^\W_](?:.*[^\W_])?", match[0])
        if inner:
            start = match.start() + inner.start()
            # A leading sign or decimal point changes what is said.
            while start > match.start() and text[start - 1] in "-−.":
                start -= 1
            tokens.append((text[start : match.start() + inner.end()], start))
    return tokens


def restore_joined_s(text, heard):
    """'Others stay' is said with one long s, so a heard 'other stay' is the same sound.

    Only a script pair with nothing but a space between the two s letters counts.
    """
    pairs = {(m[1].lower(), m[2].lower()) for m in re.finditer(r"\b([A-Za-z]+s) (?=(s[A-Za-z]*))", text)}
    rows = []
    for item, after in zip(heard, [*heard[1:], None], strict=True):
        words = spoken_words(item["text"])
        following = spoken_words(after["text"])[:1] if after else []
        if len(words) == 1 and following and (words[0] + "s", following[0]) in pairs:
            item = {**item, "text": words[0] + "s"}
        rows.append(item)
    return rows


def differences(text, heard):
    """Return readable word differences; empty means the script was spoken exactly."""
    heard = restore_joined_s(text, heard)
    expected = _drop_number_and(spoken_words(text), str)
    actual = _drop_number_and(spoken_words(" ".join(w["text"] for w in heard)), str)
    if "".join(expected) == "".join(actual):
        return []
    rows = []
    matcher = difflib.SequenceMatcher(None, expected, actual, autojunk=False)
    for kind, a, b, c, d in matcher.get_opcodes():
        want, got = expected[a:b], actual[c:d]
        if kind != "equal" and "".join(want) != "".join(got):
            rows.append(f"{kind}: script {' '.join(want)!r}, heard {' '.join(got)!r}")
    return rows or ["word boundaries differ in a way that changes the script"]


def _spread(words, start, end):
    letters = "".join(words)
    step = (end - start) / max(1, len(letters))
    return [(c, start + i * step, start + (i + 1) * step) for i, c in enumerate(letters)]


def active_frames(path):
    """10 ms frames that carry speech rather than room silence."""
    import numpy as np

    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ReelError("speech_format", "Connected speech must be mono PCM16", 4)
        rate = wav.getframerate()
        raw = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2") / 32768
    size = rate // 100
    if len(raw) < size:
        raise ReelError("speech_format", "Speech audio is empty", 4)
    rows = raw[: len(raw) // size * size].reshape(-1, size)
    level = 20 * np.log10(np.sqrt((rows * rows).mean(axis=1)) + 1e-7)
    return level > np.percentile(level, 95) - 32


def align(text, heard, duration, active):
    """Exact source spans with heard times. Raises when the audio changed any word."""
    problems = differences(text, heard)
    if problems:
        raise ReelError("speech_word_check", "Spoken audio differs from the script: " + "; ".join(problems[:8]), 4)
    heard = restore_joined_s(text, heard)
    heard_words = [(w, i) for i, item in enumerate(heard) for w in spoken_words(item["text"])]
    # "one 100th" can arrive as two heard words that both spell out the "one".
    heard_words = [
        pair
        for i, pair in enumerate(heard_words)
        if not (
            pair[0] == "one"
            and i + 2 < len(heard_words)
            and heard_words[i + 1][0] == "one"
            and heard_words[i + 1][1] != pair[1]
            and re.fullmatch(r"\W*1\d+(?:st|nd|rd|th)\W*", heard[heard_words[i + 1][1]]["text"])
        )
    ]
    kept = _drop_number_and(heard_words, lambda pair: pair[0])
    letters = []
    for i, item in enumerate(heard):
        words = [w for w, at in kept if at == i]
        if words:
            letters += _spread(words, item["start_s"], item["end_s"])
    tokens = source_tokens(text)
    source = [(w, i) for i, (token, _) in enumerate(tokens) for w in spoken_words(token)]
    source = _drop_number_and(source, lambda pair: pair[0])
    # Numbers split over tokens or symbols can normalise differently in context.
    if "".join(w for w, _ in source) != "".join(c for c, _, _ in letters):
        raise ReelError("speech_word_check", "Heard words cannot be placed on the exact script", 4)
    counts = [0] * len(tokens)
    for word, i in source:
        counts[i] += len(word)
    records, cursor = [], 0
    for (token, at), count in zip(tokens, counts, strict=True):
        if count:
            start, end = letters[cursor][1], letters[cursor + count - 1][2]
            cursor += count
            first, last = int(start * 100), min(int(end * 100) + 1, len(active))
            loud = [i for i in range(first, last) if active[i]]
            if loud:
                start, end = max(start, loud[0] / 100), min(end, (loud[-1] + 1) / 100)
        else:
            # A dropped "and" inside a number: give it the start of the next word.
            start = letters[cursor][1]
            end = start + (letters[cursor][2] - start) / 2
        records.append(
            {
                "text": token,
                "char_start": at,
                "char_end": at + len(token),
                "start_s": start,
                "end_s": min(end, duration),
                **({} if count else {"shared": True}),
            }
        )
    for a, b in zip(records, records[1:], strict=False):
        b["start_s"] = max(b["start_s"], a["start_s"])
        if a.pop("shared", False):
            b["start_s"] = a["end_s"]
        elif a["end_s"] > b["start_s"]:
            a["end_s"] = b["start_s"]
    if any(not 0 <= r["start_s"] < r["end_s"] <= duration for r in records):
        raise ReelError("speech_alignment_invalid", "A spoken word has no usable time span", 4)
    return records
