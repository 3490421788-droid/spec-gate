from __future__ import annotations

import io
from typing import Any

from PIL import Image, ImageDraw


def _make_png(width: int, height: int, rgb: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (width, height), rgb)
    draw = ImageDraw.Draw(img)
    # Minimal geometric accent bands so thumbnails look clean
    accent = (min(rgb[0] + 42, 255), min(rgb[1] + 55, 255), min(rgb[2] + 75, 255))
    draw.rectangle([0, 0, width, max(12, height // 10)], fill=accent)
    draw.ellipse(
        [width // 8, height // 4, width // 2, (height * 3) // 4],
        outline=(255, 255, 255),
        width=max(2, width // 200),
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_svg(width: int, height: int, *, include_script: bool = False) -> bytes:
    script_part = "<script>alert('xss')</script>" if include_script else ""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  {script_part}
  <rect x="8" y="8" width="{width - 16}" height="{height - 16}" rx="20" fill="#0f172a" />
  <circle cx="{height // 2}" cy="{height // 2}" r="{height // 4}" fill="#38bdf8" />
  <rect x="{height - 10}" y="{height // 3}" width="{width // 2}" height="{height // 3}" rx="12" fill="#10b981" />
</svg>"""
    return svg.encode("utf-8")


PRESET_SLOTS: dict[str, list[dict[str, Any]]] = {
    "saas_landing": [
        {
            "slot_id": "hero_banner",
            "section_folder": "01_Hero主视觉区",
            "section_label": "Hero 主视觉区",
            "title": "首屏主视觉横幅图",
            "canonical_name": "hero-banner",
            "kind": "image",
            "required": True,
            "description": "PC 端首屏横幅展示，严禁传竖图或微信压缩小图。",
            "allowed_formats": ["png", "jpg", "webp"],
            "min_width": 1600,
            "min_height": 900,
            "target_ratio": 1.7778,
            "ratio_label": "16:9 横图",
            "ratio_tolerance": 0.12,
            "max_size_kb": 2048,
        },
        {
            "slot_id": "hero_headline",
            "section_folder": "01_Hero主视觉区",
            "section_label": "Hero 主视觉区",
            "title": "首屏主标题文案",
            "canonical_name": "hero-headline",
            "kind": "copy",
            "required": True,
            "description": "展示在主屏 H1 位置，超过 24 字会在小屏折行撑破版式。",
            "min_chars": 6,
            "max_chars": 24,
        },
        {
            "slot_id": "brand_logo",
            "section_folder": "02_品牌标识Logo",
            "section_label": "品牌标识区",
            "title": "导航栏品牌矢量 Logo",
            "canonical_name": "brand-logo",
            "kind": "image",
            "required": True,
            "description": "仅接收透明安全 SVG 或高清晰度 PNG，严禁内嵌脚本。",
            "allowed_formats": ["svg", "png"],
            "min_width": 240,
            "min_height": 80,
            "target_ratio": 3.0,
            "ratio_label": "3:1 横向标识",
            "ratio_tolerance": 0.25,
            "max_size_kb": 512,
        },
        {
            "slot_id": "feature_shot",
            "section_folder": "03_核心功能截图",
            "section_label": "功能特性区",
            "title": "产品工作台演示截图",
            "canonical_name": "feature-dashboard",
            "kind": "image",
            "required": True,
            "description": "用于产品特性模块展示，需高清 4:3 或 16:10 截图。",
            "allowed_formats": ["png", "webp"],
            "min_width": 1200,
            "min_height": 750,
            "target_ratio": 1.6,
            "ratio_label": "16:10 宽屏",
            "ratio_tolerance": 0.2,
            "max_size_kb": 1536,
        },
        {
            "slot_id": "og_cover",
            "section_folder": "04_SEO与社交分享",
            "section_label": "SEO 与分享区",
            "title": "微信/社交分享 OG 封面图",
            "canonical_name": "og-cover",
            "kind": "image",
            "required": True,
            "description": "社交卡片标准 1200×630（1.91:1）分享封面。",
            "allowed_formats": ["png", "jpg"],
            "min_width": 1200,
            "min_height": 630,
            "target_ratio": 1.9048,
            "ratio_label": "1200×630 (1.91:1)",
            "ratio_tolerance": 0.1,
            "max_size_kb": 1024,
        },
        {
            "slot_id": "footer_copyright",
            "section_folder": "05_页脚与合规信息",
            "section_label": "页脚合规区",
            "title": "页脚版权与备案文案",
            "canonical_name": "footer-copyright",
            "kind": "copy",
            "required": False,
            "description": "用于页面底部版权归属与 ICP 备案号展示。",
            "min_chars": 8,
            "max_chars": 80,
        },
    ],
    "ecommerce_brand": [
        {
            "slot_id": "pc_banner",
            "section_folder": "01_PC端首屏",
            "section_label": "PC 首屏横幅",
            "title": "新品发布桌面端主图",
            "canonical_name": "pc-banner",
            "kind": "image",
            "required": True,
            "description": "1920×800 超宽电商首屏海报。",
            "allowed_formats": ["jpg", "png", "webp"],
            "min_width": 1920,
            "min_height": 800,
            "target_ratio": 2.4,
            "ratio_label": "12:5 超宽横图",
            "ratio_tolerance": 0.12,
            "max_size_kb": 2048,
        },
        {
            "slot_id": "mobile_poster",
            "section_folder": "02_移动端竖屏",
            "section_label": "移动端主图",
            "title": "H5 手机端竖版海报",
            "canonical_name": "mobile-poster",
            "kind": "image",
            "required": True,
            "description": "手机首屏 3:4 竖版海报，禁止拿横图硬裁。",
            "allowed_formats": ["jpg", "png", "webp"],
            "min_width": 750,
            "min_height": 1000,
            "target_ratio": 0.75,
            "ratio_label": "3:4 竖图",
            "ratio_tolerance": 0.1,
            "max_size_kb": 1024,
        },
        {
            "slot_id": "brand_slogan",
            "section_folder": "01_PC端首屏",
            "section_label": "品牌主标语",
            "title": "品牌核心 Slogan",
            "canonical_name": "brand-slogan",
            "kind": "copy",
            "required": True,
            "description": "不超过 20 字的品牌主打卖点。",
            "min_chars": 4,
            "max_chars": 20,
        },
        {
            "slot_id": "brand_story",
            "section_folder": "03_品牌故事",
            "section_label": "品牌故事区",
            "title": "品牌介绍短文",
            "canonical_name": "brand-story",
            "kind": "copy",
            "required": True,
            "description": "控制在 40～180 字之间。",
            "min_chars": 40,
            "max_chars": 180,
        },
    ],
    "minimal_portfolio": [
        {
            "slot_id": "avatar_portrait",
            "section_folder": "01_个人简介",
            "section_label": "个人头像区",
            "title": "正方形高清头像",
            "canonical_name": "avatar",
            "kind": "image",
            "required": True,
            "description": "1:1 正方形头像，至少 512×512。",
            "allowed_formats": ["png", "jpg", "webp"],
            "min_width": 512,
            "min_height": 512,
            "target_ratio": 1.0,
            "ratio_label": "1:1 正方形",
            "ratio_tolerance": 0.05,
            "max_size_kb": 1024,
        },
        {
            "slot_id": "bio_tagline",
            "section_folder": "01_个人简介",
            "section_label": "个人简介区",
            "title": "一句话职业定位",
            "canonical_name": "tagline",
            "kind": "copy",
            "required": True,
            "description": "8～36 字。",
            "min_chars": 8,
            "max_chars": 36,
        },
    ],
}


def get_compliant_sample_file(slot_id: str) -> tuple[str, bytes, str]:
    """Generates a deterministic compliant sample asset for testing/demo recovery."""
    if slot_id == "hero_banner":
        return "compliant_hero_1920x1080.png", _make_png(1920, 1080, (15, 39, 92)), "image/png"
    if slot_id == "brand_logo":
        return "compliant_logo.svg", _make_svg(300, 100, include_script=False), "image/svg+xml"
    if slot_id == "feature_shot":
        return "compliant_feature_1600x1000.png", _make_png(1600, 1000, (14, 116, 144)), "image/png"
    if slot_id == "og_cover":
        return "compliant_og_1200x630.png", _make_png(1200, 630, (6, 78, 59)), "image/png"
    if slot_id == "pc_banner":
        return "compliant_pc_1920x800.png", _make_png(1920, 800, (30, 58, 138)), "image/png"
    if slot_id == "mobile_poster":
        return "compliant_mobile_750x1000.png", _make_png(750, 1000, (124, 45, 18)), "image/png"
    return "compliant_square_640x640.png", _make_png(640, 640, (15, 23, 42)), "image/png"


def get_demo_seed_submissions(preset: str) -> list[dict[str, Any]]:
    """Returns deliberately flawed + valid initial client submissions for 15-sec demo."""
    if preset == "saas_landing":
        return [
            {
                "slot_id": "hero_banner",
                "kind": "image",
                "filename": "微信截图_竖屏主图.png",
                "raw_bytes": _make_png(600, 900, (180, 83, 9)),
            },
            {
                "slot_id": "hero_headline",
                "kind": "copy",
                "text": "我们致力于打造全球领先的企业级全链路智能自动化数据分析协同平台助力数字化转型升级",
            },
            {
                "slot_id": "brand_logo",
                "kind": "image",
                "filename": "unsafe_logo.svg",
                "raw_bytes": _make_svg(300, 100, include_script=True),
            },
            {
                "slot_id": "og_cover",
                "kind": "image",
                "filename": "官网分享封面.png",
                "raw_bytes": _make_png(1200, 630, (6, 78, 59)),
            },
        ]
    return []
