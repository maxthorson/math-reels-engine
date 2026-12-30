"""Small file fixtures; no model weights, loading or host claims."""

import pytest

from math_reels.errors import ReelError
from math_reels.local_models import verify_asset_inventory


def test_an_unlisted_template_cannot_change_a_frozen_model_profile(tmp_path):
    model, audio = tmp_path / "model", tmp_path / "audio"
    model.mkdir()
    audio.mkdir()
    config, voice = model / "config.json", audio / "voice.safetensors"
    config.write_text("{}")
    voice.write_bytes(b"fixture")
    profile = {"model_path": str(model), "audio_path": str(audio), "assets": [{"path": str(p)} for p in [config, voice]]}
    verify_asset_inventory(profile)
    template = model / "chat_template.jinja"
    template.write_text("{{ messages }}")
    with pytest.raises(ReelError) as error:
        verify_asset_inventory(profile)
    assert error.value.code == "untracked_model_assets"
    profile["assets"].append({"path": str(template)})
    verify_asset_inventory(profile)
    (model / "untrusted.pt").write_bytes(b"fixture")
    with pytest.raises(ReelError) as error:
        verify_asset_inventory(profile)
    assert error.value.code == "unsafe_model_asset"
