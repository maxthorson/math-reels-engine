import json
import math
import re
import sys
import wave
from pathlib import Path

from .errors import ReelError
from .io import canonical, read_json, write_json
from .local_models import ROOT

FONT = Path("/System/Library/Fonts/Supplemental/Arial.ttf")


def spoken_text(text):
    """Verbalize the small, supported notation vocabulary before TTS/chunking."""
    text = text.replace("’", "'").replace("′", "'").replace("−", "-")
    text = re.sub(r"(?<=\))\s*-\s*(?=f\s*\()", " minus ", text)
    text = re.sub(r"\s+-\s+", " minus ", text)
    for symbol, words in [("!=", " is not equal to "), ("≠", " is not equal to "), ("→", " approaches "), ("≤", " is at most "), ("≥", " is at least ")]:
        text = text.replace(symbol, words)
    text = re.sub(r"\bf\s*'\s*\(\s*([^()]+)\s*\)", r"f prime of \1", text)
    text = re.sub(r"\bf\s*\(\s*([^()]+)\s*\)", r"f of \1", text)
    text = re.sub(r"\bd([a-z])/d([a-z])\b", r"the derivative of \1 with respect to \2", text)
    text = text.replace("²", " squared").replace("³", " cubed")
    text = re.sub(r"\^\s*2\b", " squared", text)
    text = re.sub(r"\^\s*3\b", " cubed", text)
    text = re.sub(r"\^\s*(\d+)\b", r" to the power \1", text)
    text = re.sub(r"(?<=\d)([a-z])\b", r" times \1", text)
    for symbol, word in [("=", " equals "), ("+", " plus "), ("*", " times "), ("×", " times "), ("/", " over ")]:
        text = text.replace(symbol, word)
    text = re.sub(r"(?<![a-zA-Z])-(?=\s*\d)|(?<=[\dx])\s*-\s*(?=[\dx])", " minus ", text)
    return " ".join(text.split())


def wrap_caption(text, width=780, size=52):
    from PIL import ImageFont
    font = ImageFont.truetype(str(FONT), size)
    lines, current = [], ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if font.getlength(candidate) > width:
            if not current:
                raise ReelError("caption_word_too_wide", "A caption word exceeds readable width", 4)
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def speech_segments(storyboard, work: Path, lesson=None):
    if any(s.beats for s in storyboard.scenes):
        if not all(s.beats for s in storyboard.scenes):
            raise ReelError("mixed_narration_modes","Every scene in a connected story must provide its narrative beats",4)
        from .narrative_timing import speech_request
        return speech_request(storyboard, work, lesson)
    result = []
    for scene in storyboard.scenes:
        current = ""
        chunks = []
        for sentence in re.split(r"(?<=[.!?])\s+", spoken_text(scene.narration)):
            current = ""
            for word in sentence.split():
                candidate = (current + " " + word).strip()
                if len(wrap_caption(candidate)) > 2 or len(candidate) > 85:
                    if current:
                        chunks.append(current)
                    current = word
                else:
                    current = candidate
            if current:
                chunks.append(current)
        for index, text in enumerate(chunks):
            sid = f"{scene.scene_id}.{index}"
            result.append({"segment_id": sid, "scene_id": scene.scene_id, "caption_text": text, "text": text, "output": str((work / f"{sid}.wav").resolve())})
    return result


def resolve_timeline(storyboard, requested, speech, work: Path):
    if requested and requested[0]["segment_id"] == "continuous":
        from .narrative_timing import timeline
        return timeline(storyboard,requested,speech,work)
    import numpy as np
    from scipy.signal import resample_poly

    by_id = {s["segment_id"]: s for s in speech["segments"]}
    arrays, captions, scenes, frame = [], [], [], 0

    def silence(frames):
        arrays.append(np.zeros(frames * 1600, dtype=np.int16))

    for scene in storyboard.scenes:
        start = frame
        silence(24)
        frame += 24
        for item in [s for s in requested if s["scene_id"] == scene.scene_id]:
            data = by_id[item["segment_id"]]
            with wave.open(data["output"], "rb") as wav:
                if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                    raise ReelError("speech_format", "Expected mono PCM16 speech", 4)
                audio = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32)
                rate = wav.getframerate()
            divisor = math.gcd(rate, 48000)
            resampled = resample_poly(audio, 48000 // divisor, rate // divisor)
            frames = math.ceil(len(resampled) / 1600)
            padded = np.zeros(frames * 1600, dtype=np.int16)
            padded[:len(resampled)] = np.clip(resampled, -32768, 32767).astype(np.int16)
            arrays.append(padded)
            captions.append({"segment_id": item["segment_id"], "scene_id": scene.scene_id, "text": item["caption_text"], "start_frame": frame, "end_frame_exclusive": frame + frames})
            frame += frames
            silence(2)
            frame += 2
        tail = max(8, round(scene.pause_after_ms * 30 / 1000))
        silence(tail)
        frame += tail
        scenes.append({"scene_id": scene.scene_id, "start_frame": start, "end_frame_exclusive": frame, "frame_count": frame - start})
    seconds = frame / 30
    if not 15 <= seconds <= 60:
        raise ReelError("duration_out_of_range", f"Measured narration/timing is {seconds:.2f}s; revise toward35–55seconds", 4)
    work.mkdir(parents=True, exist_ok=True)
    master = work / "narration.wav"
    samples = np.concatenate(arrays)
    with wave.open(str(master), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(48000)
        wav.writeframes(samples.tobytes())
    timeline = {"frame_rate": 30, "total_frames": frame, "duration_s": seconds, "audio_sample_rate_hz": 48000, "audio_sample_count": len(samples), "scenes": scenes, "captions": captions, "narration": str(master)}
    write_json(work / "timeline.json", timeline)
    return timeline


def render(lesson, storyboard, timeline, work, isolation, preview=False):
    work.mkdir(parents=True, exist_ok=True)
    output = work / ("preview.mp4" if preview else "clean.mp4")
    request = {"lesson": lesson.model_dump(mode="json"), "storyboard": storyboard.model_dump(mode="json"), "scene_frames": {s["scene_id"]: s["frame_count"] for s in timeline["scenes"]}, "timeline": timeline, "width": 540 if preview else 1080, "height": 960 if preview else 1920, "output": str(output.resolve()), "layout_output": str((work / "layout.json").resolve())}
    write_json(work / "request.json", request)
    tex = ROOT / "vendor/tinytex/bin/universal-darwin"
    result = isolation.run([sys.executable, "-m", "math_reels.render_worker"], work, reads=[ROOT / "vendor/tinytex"], executables=[tex / "latex", tex / "dvisvgm"], path_entries=[tex], extra_env={"TEXMFVAR": str(work / "tex-cache"), "TEXMFCACHE": str(work / "tex-cache"), "openin_any": "p", "openout_any": "p", "shell_escape": "f"}, timeout=180 if preview else 600, stdin=canonical(request))
    write_json(work / "execution.json", result)
    if result["returncode"] or not output.is_file():
        raise ReelError("render_failed", (result["stderr"] + result["stdout"])[-4000:], 7)
    return {"video": str(output), "layout": read_json(work / "layout.json"), "elapsed_s": result["elapsed_s"]}


def _ffmpeg(args, work, isolation, reads, timeout=180):
    result = isolation.run(["/opt/homebrew/bin/ffmpeg", "-nostdin", "-hide_banner", "-y", *args], work, reads=reads, timeout=timeout)
    if result["returncode"]:
        raise ReelError("ffmpeg_failed", result["stderr"][-3000:], 7)
    return result


def caption_track(timeline, work, isolation):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(FONT), 52)
    work.mkdir(parents=True, exist_ok=True)
    blank = work / "blank.png"
    Image.new("RGBA", (1080, 1920)).save(blank)
    sequence = []
    cursor = 0
    for index, caption in enumerate(timeline["captions"]):
        start, end = caption["start_frame"], caption["end_frame_exclusive"]
        if start > cursor:
            sequence.append((blank, start - cursor))
        image = Image.new("RGBA", (1080, 1920))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((90, 1240, 900, 1480), radius=20, fill=(17, 24, 34, 245))
        lines = wrap_caption(caption["text"])
        if len(lines) > 2:
            raise ReelError("caption_overflow", "Caption exceeds two readable lines", 4)
        for i, line in enumerate(lines):
            draw.text((495, 1315 + (i - (len(lines) - 1) / 2) * 66), line, font=font, fill=(245, 242, 233, 255), anchor="mm")
        target = work / f"caption-{index:03d}.png"
        image.save(target)
        sequence.append((target, end - start))
        cursor = end
    if cursor < timeline["total_frames"]:
        sequence.append((blank, timeline["total_frames"] - cursor))
    concat = work / "captions.ffconcat"
    # Filenames are generated by trusted code and relative to this workspace.
    # Close concat with the final intended image, so a blank sentinel cannot
    # leak into the last encoded frame and erase the final reading caption.
    concat.write_text("ffconcat version 1.0\n" + "".join(f"file '{p.name}'\noption framerate 30\nduration {frames / 30:.9f}\n" for p, frames in sequence) + f"file '{sequence[-1][0].name}'\noption framerate 30\n")
    output = work / "captions.mov"
    _ffmpeg(["-protocol_whitelist", "file,pipe", "-f", "concat", "-safe", "0", "-i", str(concat), "-r", "30", "-frames:v", str(timeline["total_frames"]), "-c:v", "qtrle", "-pix_fmt", "argb", str(output)], work, isolation, [work])
    return output


def _loudness(stderr):
    chunks = re.findall(r'\{\s*"input_i".*?\}', stderr, re.S)
    if not chunks:
        raise ReelError("loudness_missing", "Loudness measurement did not return evidence", 4)
    return json.loads(chunks[-1])


def assemble(clean, timeline, work, isolation):
    work.mkdir(parents=True, exist_ok=True)
    audio = Path(timeline["narration"])
    read_paths = [Path(clean).parent, audio.parent, work]
    first = _ffmpeg(["-i", str(audio), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], work, isolation, read_paths)
    measured = _loudness(first["stderr"])
    normalizer = "loudnorm=I=-16:TP=-1.5:LRA=11:" + ":".join([f"measured_I={measured['input_i']}", f"measured_TP={measured['input_tp']}", f"measured_LRA={measured['input_lra']}", f"measured_thresh={measured['input_thresh']}", f"offset={measured['target_offset']}", "linear=true"])
    normalized = work / "normalized.wav"
    _ffmpeg(["-i", str(audio), "-af", normalizer, "-ar", "48000", "-c:a", "pcm_s16le", str(normalized)], work, isolation, read_paths)
    captions = caption_track(timeline, work / "captions", isolation)
    export = work / "instagram.mp4"
    _ffmpeg(["-i", str(clean), "-i", str(captions), "-i", str(normalized), "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[v]", "-map", "[v]", "-map", "2:a:0", "-t", str(timeline["duration_s"]), "-r", "30", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(export)], work, isolation, [*read_paths, captions.parent])
    master = work / "clean-master.mp4"
    _ffmpeg(["-i", str(clean), "-i", str(normalized), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", str(timeline["duration_s"]), "-movflags", "+faststart", str(master)], work, isolation, read_paths)
    for index, fraction in enumerate([0.08, 0.28, 0.5, 0.7, 0.91]):
        _ffmpeg(["-ss", str(timeline["duration_s"] * fraction), "-i", str(export), "-frames:v", "1", str(work / f"frame-{index}.png")], work, isolation, [work])
    cover = work / "cover.png"
    trace = next((e for e in timeline.get("events", []) if e["action"] == "trace"), None)
    cover_time = 1.2
    if trace:
        later = [e["start_frame"] for e in timeline["events"] if e["start_frame"] > trace["start_frame"]]
        cover_frame = min(trace["start_frame"] + 33, min(later + [timeline["total_frames"]]) - 1)
        cover_time = cover_frame / 30
    _ffmpeg(["-ss", str(cover_time), "-i", str(clean), "-frames:v", "1", str(cover)], work, isolation, read_paths)
    return {"instagram": str(export), "clean_master": str(master), "cover": str(cover), "normalized_audio": str(normalized), "loudness_input": measured}


def qc(export, timeline, work, isolation):
    probe = isolation.run(["/opt/homebrew/bin/ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(export)], work, reads=[Path(export).parent], timeout=90)
    if probe["returncode"]:
        raise ReelError("probe_failed", probe["stderr"], 4)
    data = json.loads(probe["stdout"])
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    audio = next(s for s in data["streams"] if s["codec_type"] == "audio")
    decode = _ffmpeg(["-v", "error", "-i", str(export), "-f", "null", "-"], work, isolation, [Path(export).parent], timeout=90)
    level = _ffmpeg(["-i", str(export), "-af", "loudnorm=I=-16:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], work, isolation, [Path(export).parent], timeout=90)
    loudness = _loudness(level["stderr"])
    timestamps = isolation.run(["/opt/homebrew/bin/ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=best_effort_timestamp_time", "-of", "csv=p=0", str(export)], work, reads=[Path(export).parent], timeout=90)
    pts = [float(line.strip().rstrip(',')) for line in timestamps["stdout"].splitlines() if line.strip().rstrip(',')]
    cfr = timestamps["returncode"] == 0 and len(pts) == timeline["total_frames"] and all(abs(t - i / 30) <= 0.0001 for i, t in enumerate(pts))
    atoms = []
    import struct
    with Path(export).open("rb") as stream:
        size = Path(export).stat().st_size
        while stream.tell() < size:
            start = stream.tell()
            header = stream.read(8)
            if len(header) != 8:
                break
            length, kind = struct.unpack(">I4s", header)
            if length == 1:
                length = struct.unpack(">Q", stream.read(8))[0]
            if length == 0:
                length = size - start
            if length < 8 or start + length > size:
                break
            atoms.append(kind.decode("ascii", errors="replace"))
            stream.seek(start + length)
    captions = timeline["captions"]
    caption_ok = bool(captions) and all(0 <= c["start_frame"] < c["end_frame_exclusive"] <= timeline["total_frames"] and len(wrap_caption(c["text"])) <= 2 for c in captions) and all(a["end_frame_exclusive"] <= b["start_frame"] for a, b in zip(captions, captions[1:], strict=False))
    checks = {"dimensions": (video["width"], video["height"]) == (1080, 1920), "codec": video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p", "frame_rate": video["r_frame_rate"] == "30/1" and video["avg_frame_rate"] == "30/1", "audio": audio["codec_name"] == "aac" and audio["sample_rate"] == "48000", "duration": 15 <= float(data["format"]["duration"]) <= 60.1, "sync": abs(float(audio["duration"]) - float(video["duration"])) <= 0.1, "timeline": abs(float(video["duration"]) - timeline["duration_s"]) <= 1 / 30 + 0.001, "loudness": -17 <= float(loudness["input_i"]) <= -15, "true_peak": float(loudness["input_tp"]) <= -1, "full_decode": decode["returncode"] == 0 and not decode["stderr"].strip()}
    checks.update(cfr_decoded_frames=cfr, faststart="moov" in atoms and "mdat" in atoms and atoms.index("moov") < atoms.index("mdat"), captions=caption_ok, sample_timeline=timeline["audio_sample_count"] == timeline["total_frames"] * 1600)
    report = {"passed": all(checks.values()), "checks": checks, "loudness": loudness, "probe": data, "decoded_frames": len(pts), "mp4_atoms": atoms, "warnings": [] if 35 <= timeline["duration_s"] <= 55 else ["Duration outside preferred35–55seconds"], "human_review_pending": True}
    write_json(work / "qc.json", report)
    return report


def sidecars(timeline, storyboard, folder):
    def stamp(frame, vtt=False):
        ms = round(frame * 1000 / 30)
        hours, rem = divmod(ms, 3600000)
        minutes, rem = divmod(rem, 60000)
        seconds, millis = divmod(rem, 1000)
        return f"{hours:02}:{minutes:02}:{seconds:02}{'.' if vtt else ','}{millis:03}"
    srt, vtt = [], ["WEBVTT\n"]
    for index, cue in enumerate(timeline["captions"], 1):
        lines = "\n".join(wrap_caption(cue["text"]))
        srt.append(f"{index}\n{stamp(cue['start_frame'])} --> {stamp(cue['end_frame_exclusive'])}\n{lines}\n")
        vtt.append(f"{stamp(cue['start_frame'],True)} --> {stamp(cue['end_frame_exclusive'],True)}\n{lines}\n")
    (folder / "captions.srt").write_text("\n".join(srt))
    (folder / "captions.vtt").write_text("\n".join(vtt))
    (folder / "transcript.txt").write_text("\n\n".join(" ".join(c["text"] for c in timeline["captions"] if c["scene_id"] == s.scene_id) for s in storyboard.scenes))
    (folder / "script.txt").write_text("\n\n".join(s.narration for s in storyboard.scenes))
    (folder / "instagram-caption.txt").write_text(storyboard.social_caption + "\n\nNext concept: " + storyboard.next_concept + "\n")


def title_cover(path, title):
    from PIL import Image, ImageDraw, ImageFont
    source = Image.open(path).convert("RGB")
    if source.size != (1080, 1920):
        raise ReelError("cover_size", "Cover source must use the final vertical dimensions", 4)
    image = Image.new("RGB", source.size, (17, 24, 34))
    # Keep the entire readable diagram at its original size, below a separate
    # title region. Painting over the source frame clipped upper axis labels.
    image.paste(source.crop((72, 240, 900, 1235)), (72, 500))
    draw = ImageDraw.Draw(image)
    lines = wrap_caption(title, width=780, size=62)
    if len(lines) > 3:
        lines = wrap_caption(title, width=780, size=52)
        size = 52
    else:
        size = 62
    if len(lines) > 3:
        raise ReelError("cover_title", "Cover title cannot fit at readable size", 4)
    font = ImageFont.truetype(str(FONT), size)
    for i, line in enumerate(lines):
        draw.text((495, 270+i*(size+10)), line, font=font, fill=(245,242,233), anchor="mt")
    image.save(path)
