import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))


def test_every_picture_gets_the_photo_style():
    from config import STYLE_PREFIX
    from image_provider import house_style
    from thumbnail import THUMB_STYLE
    for p in ("Grandfather with two kids under a banyan tree. viral YouTube thumbnail art, cinematic "
              "semi-realistic digital painting like a Tamil TV serial poster",
              "A cartoon of a village, watercolor illustration",
              "Two faces in close-up. " + THUMB_STYLE):
        out = house_style(p)
        assert out.startswith(STYLE_PREFIX)
        low = out.lower()
        for bad in ("painting", "cartoon", "illustration", "watercolor", "thumbnail art"):
            assert bad not in low, (bad, out)


def test_thumbnail_style_has_no_own_look():
    from config import IMAGE_STYLE
    from thumbnail import THUMB_STYLE
    assert THUMB_STYLE.endswith(IMAGE_STYLE)
