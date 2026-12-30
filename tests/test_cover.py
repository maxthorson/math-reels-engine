"""A title must not erase or shrink the readable mathematical diagram."""

from PIL import Image, ImageChops, ImageDraw

from math_reels.media import title_cover


def test_cover_preserves_the_complete_diagram_below_its_title(tmp_path):
    source = Image.new("RGB", (1080, 1920), (17, 24, 34))
    draw = ImageDraw.Draw(source)
    draw.rectangle((90, 460, 180, 510), fill=(245, 242, 233))
    draw.line((80, 245, 890, 1225), fill=(116, 198, 231), width=5)
    path = tmp_path / "cover.png"
    source.save(path)
    title_cover(path, "The Limit of a Polynomial")
    result = Image.open(path)
    assert result.size == (1080, 1920)
    assert result.crop((72, 500, 900, 1495)).tobytes() == source.crop((72, 240, 900, 1235)).tobytes()
    title = result.crop((90, 240, 900, 480))
    assert ImageChops.difference(title, Image.new("RGB", title.size, (17, 24, 34))).getbbox()
