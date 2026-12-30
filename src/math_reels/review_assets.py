"""Bounded review thumbnails from the exact social export, never generated art."""

from pathlib import Path

from .errors import ReelError
from .io import write_json


def contact_frames(timeline):
    total = timeline["total_frames"]
    if timeline["frame_rate"] != 30 or not 1 <= total <= 1800:
        raise ReelError(
            "contact_timeline", "Contact sheet requires a valid bounded30fps timeline", 4
        )
    chosen = {}

    def add(frame, reason):
        if not 0 <= frame < total:
            raise ReelError("contact_timeline", "Review frame leaves the video timeline", 4)
        chosen.setdefault(frame, []).append(reason)

    add(0, "Opening frame")
    add(total - 1, "Final frame")
    for scene in timeline["scenes"]:
        start, end = scene["start_frame"], scene["end_frame_exclusive"]
        if not 0 <= start < end <= total:
            raise ReelError("contact_timeline", "Invalid review scene interval", 4)
        add(start, scene["scene_id"] + " transition")
        add(end - 1, scene["scene_id"] + " final hold")
        captions = [c for c in timeline["captions"] if c["scene_id"] == scene["scene_id"]]
        if captions:
            longest = max(captions, key=lambda c: len(c["text"]))
            add(
                (longest["start_frame"] + longest["end_frame_exclusive"] - 1) // 2,
                scene["scene_id"] + " longest caption",
            )
    events = timeline.get("events", [])
    for i, event in enumerate(events):
        start = event["start_frame"]
        next_frame = events[i + 1]["start_frame"] if i + 1 < len(events) else total
        if not 0 <= start <= next_frame <= total:
            raise ReelError("contact_timeline", "Review events must be ordered and in bounds", 4)
        # Match the trusted renderer's maximum action duration. Include a
        # representative settled frame, rather than claiming every frame is QA.
        from .flow_render import action_frames

        duration = action_frames(event["action"])
        at = min(start + duration, max(start, next_frame - 1), total - 1)
        add(at, event["beat_id"] + " " + event["action"])
    if len(chosen) > 64:
        raise ReelError("contact_density", "More than64 review frames; simplify the reel", 4)
    return [{"frame": frame, "reasons": reasons} for frame, reasons in sorted(chosen.items())]


def contact_sheet(video, timeline, work, isolation, folder):
    from PIL import Image, ImageDraw, ImageFont

    from .media import FONT, _ffmpeg

    records = contact_frames(timeline)
    work.mkdir(parents=True, exist_ok=False)
    selected = "+".join(r"eq(n\," + str(r["frame"]) + ")" for r in records)
    _ffmpeg(
        [
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(video),
            "-vf",
            f"select={selected},scale=270:480",
            "-fps_mode",
            "vfr",
            "-frames:v",
            str(len(records)),
            "-start_number",
            "0",
            str(work / "frame-%03d.png"),
        ],
        work,
        isolation,
        [Path(video).parent],
    )
    frames = sorted(work.glob("frame-*.png"))
    if len(frames) != len(records):
        raise ReelError("contact_frames_missing", "Not every selected review frame decoded", 4)
    columns = 4
    rows = (len(records) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * 270, rows * 530), "#111822")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FONT), 16)
    for index, (record, path) in enumerate(zip(records, frames, strict=True)):
        with Image.open(path) as frame:
            if frame.size != (270, 480):
                raise ReelError("contact_dimensions", "Review thumbnail dimensions changed", 4)
            sheet.paste(frame.convert("RGB"), (index % columns * 270, index // columns * 530))
        x, y = index % columns * 270, index // columns * 530 + 483
        draw.text(
            (x + 8, y),
            f"{index + 1}. {record['frame'] / 30:.2f}s / frame {record['frame']}",
            font=font,
            fill="#F5F2E9",
        )
        label = "; ".join(record["reasons"])
        draw.text(
            (x + 8, y + 21),
            label[:31] + ("…" if len(label) > 31 else ""),
            font=font,
            fill="#B9BEC9",
        )
        record.update(cell=index, seconds=record["frame"] / 30)
    output = folder / "contact-sheet.png"
    sheet.save(output)
    write_json(
        folder / "contact-sheet.json",
        {
            "schema_version": "1.0.0",
            "source": "instagram.mp4",
            "frame_rate": 30,
            "columns": columns,
            "thumbnail_width": 270,
            "thumbnail_height": 480,
            "frames": records,
            "scope": "Representative exact export frames; not an automatic semantic, all-frame or human approval verdict",
        },
    )
    return output
