from __future__ import annotations

import io
from PIL import Image

from app.engine.presets import PRESET_SLOTS, get_compliant_sample_file
from app.engine.spec_validator import validate_copy_asset, validate_image_asset


def _png_bytes(w: int, h: int) -> bytes:
    img = Image.new("RGB", (w, h), (30, 64, 175))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_image_magic_bytes_ratio_and_svg_xss_gate() -> None:
    hero_rule = PRESET_SLOTS["saas_landing"][0]
    logo_rule = PRESET_SLOTS["saas_landing"][2]

    # Fake PNG renamed from text file must be blocked
    fake_res = validate_image_asset(
        raw_bytes=b"hello this is not a png",
        filename="fake_hero.png",
        rule=hero_rule,
    )
    assert fake_res["status"] == "rejected"
    assert fake_res["actual_format"] == "invalid"

    # Portrait 600x900 uploaded to 16:9 >=1600x900 slot must be blocked
    bad_ratio = validate_image_asset(
        raw_bytes=_png_bytes(600, 900),
        filename="portrait.png",
        rule=hero_rule,
    )
    assert bad_ratio["status"] == "rejected"
    assert any("低于最低要求" in r for r in bad_ratio["issues"])
    assert any("偏离要求" in r for r in bad_ratio["issues"])

    # XSS SVG must be rejected
    bad_svg = validate_image_asset(
        raw_bytes=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 100"><script>alert(1)</script></svg>',
        filename="logo.svg",
        rule=logo_rule,
    )
    assert bad_svg["status"] == "rejected"
    assert any("XSS" in r for r in bad_svg["issues"])

    # Compliant sample must pass
    fname, ok_bytes, _ = get_compliant_sample_file("hero_banner")
    ok_res = validate_image_asset(raw_bytes=ok_bytes, filename=fname, rule=hero_rule)
    assert ok_res["status"] == "passed"
    assert ok_res["width"] == 1920
    assert ok_res["height"] == 1080


def test_copy_length_and_placeholder_gate() -> None:
    headline_rule = PRESET_SLOTS["saas_landing"][1]

    too_long = validate_copy_asset(text="这是一句非常非常长一定会撑破首屏标题布局的测试文案超过上限了", rule=headline_rule)
    assert too_long["status"] == "rejected"

    tbd_hit = validate_copy_asset(text="这里先填TBD待定", rule=headline_rule)
    assert tbd_hit["status"] == "rejected"

    clean_ok = validate_copy_asset(text="10分钟搞定企业智能数据分析", rule=headline_rule)
    assert clean_ok["status"] == "passed"
