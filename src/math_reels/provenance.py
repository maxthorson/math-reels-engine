import importlib.metadata
import platform
import subprocess
from pathlib import Path

from .io import file_hash


def capture(profile):
    from .local_models import ROOT
    files = [*sorted((ROOT / "src/math_reels").glob("*.py")), ROOT / "workers/text/generate.py", ROOT / "workers/audio/synthesize.py", ROOT / "uv.lock", ROOT / "workers/text/uv.lock", ROOT / "workers/audio/uv.lock", ROOT / "vendor/tinytex/tlpkg/texlive.tlpdb"]
    files.append(ROOT / "config/curriculum-support.json")
    source = {str(p.relative_to(ROOT)): file_hash(p) for p in files if p.is_file()}
    fonts = [Path("/System/Library/Fonts/Avenir Next.ttc"), Path("/System/Library/Fonts/Supplemental/Arial.ttf")]
    tools = {}
    for name, argv in {"ffmpeg": ["/opt/homebrew/bin/ffmpeg", "-version"], "ffprobe": ["/opt/homebrew/bin/ffprobe", "-version"], "latex": [str(ROOT / "vendor/tinytex/bin/universal-darwin/latex"), "--version"], "dvisvgm": [str(ROOT / "vendor/tinytex/bin/universal-darwin/dvisvgm"), "--version"]}.items():
        result = subprocess.run(argv, capture_output=True, text=True, timeout=10, check=True)
        tools[name] = {"version": result.stdout.splitlines()[0], "executable_sha256": file_hash(Path(argv[0]))}
    return {"speech_settings":{"speed":profile.get("speech_speed",0.82),"alignment":"kokoro_predicted_phoneme_durations"},"python": platform.python_version(), "architecture": platform.machine(), "macos": platform.mac_ver()[0], "os_build": platform.version(), "core_packages": {name: importlib.metadata.version(name) for name in ["pydantic", "sympy", "manim", "pillow", "numpy", "scipy", "av"]}, "text_runtime": profile["text_runtime_versions"], "audio_runtime": profile["audio_runtime_versions"], "sources_and_locks": source, "tools": tools, "fonts": [{"name": p.name, "sha256": file_hash(p)} for p in fonts], "assets": [{"name": str(Path(a["path"]).relative_to(Path(profile["model_path"]) if Path(a["path"]).is_relative_to(Path(profile["model_path"])) else Path(profile["audio_path"]))), "sha256": a["sha256"], "bytes": a["bytes"]} for a in profile["assets"]], "rights_notes": [{"asset": "Qwen3 model", "source": "https://huggingface.co/" + profile["model_repo"], "card_license": "apache-2.0"}, {"asset": "Kokoro model and preset af_heart", "source": "https://huggingface.co/" + profile["audio_repo"], "card_license": "apache-2.0", "note": "Preset voice; no user voice cloning"}, {"asset": "system fonts", "note": "Used through installed macOS fonts; font binaries are not included in media exports"}, {"asset": "lesson and visuals", "note": "Locally generated original draft; human semantic and rights review pending"}], "reproducibility": "Pinned inputs and implementation support replay; MLX/native rendering are not promised byte-identical across OS/library changes"}


def describe_visuals(lesson, storyboard, timeline):
    from .contracts import (
        Derivative,
        Equality,
        Evaluation,
        PolynomialDifferenceQuotient,
        PolynomialLimit,
    )
    from .symbolic import expression
    claims = {c.claim_id:c for c in lesson.claims}
    def expr(ref):
        return str(expression(lesson.expression_table[ref])).replace("**", "^")
    rows = []
    for scene, timing in zip(storyboard.scenes, timeline["scenes"], strict=True):
        description = f"{timing['start_frame']/30:.2f}s — {scene.heading}. "
        if scene.visual == "graph":
            description += f"Graph of f(x) = {expression(lesson.expression_table[scene.function_ref])}, horizontal range {scene.x_min} to {scene.x_max}. "
            description += "Highlighted x coordinates: " + ", ".join(str(expression(lesson.expression_table[ref])) for ref in scene.point_x_refs) + ". " if scene.point_x_refs else ""
        elif scene.visual == "checkpoint":
            description += lesson.checkpoint.prompt + f" Pause {scene.pause_after_ms/1000:g} seconds before the answer. "
        if scene.equations:
            for line in scene.equations:
                if not line.claim_ids:
                    description += f"Displayed function/expression: {expr(line.left_ref)}. "
                for cid in line.claim_ids:
                    c = claims[cid]
                    if isinstance(c, PolynomialDifferenceQuotient):
                        at=expr(c.at_ref)
                        description += f"For {c.increment} not equal to zero, (f({at}+{c.increment}) - f({at})) / {c.increment} equals {expr(c.expected_ref)}. The original quotient is undefined at zero. "
                    elif isinstance(c, PolynomialLimit):
                        description += f"The limit of {expr(c.expression_ref)} as {c.variable} approaches {expr(c.approach)} is {expr(c.expected_ref)}. "
                    elif isinstance(c, Derivative):
                        description += f"The derivative of {expr(c.expression_ref)} with respect to {c.variable} is {expr(c.expected_ref)}. "
                    elif isinstance(c, Evaluation):
                        at=", ".join(f"{name}={expr(ref)}" for name,ref in c.substitutions.items())
                        description += f"At {at}, {expr(c.expression_ref)} evaluates to {expr(c.expected_ref)}. "
                    elif isinstance(c, Equality):
                        description += f"Verified exact calculation {c.lhs_ref} = {c.rhs_ref}; result {expr(c.rhs_ref)}. Calculation structure is retained in lesson.json. "
        description += "Narration: " + " ".join(c["text"] for c in timeline["captions"] if c["scene_id"] == scene.scene_id)
        rows.append(description)
    return "\n\n".join(rows) + "\n"
