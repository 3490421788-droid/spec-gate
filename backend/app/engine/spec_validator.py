from __future__ import annotations

import hashlib
import io
import re
import xml.etree.ElementTree as ET
from typing import Any

from PIL import Image

BANNED_COPY_PHRASES = (
    "tbd",
    "todo",
    "lorem ipsum",
    "待定",
    "待补充",
    "测试文案",
    "占位符",
)

DANGEROUS_SVG_PATTERNS = (
    re.compile(r"<!DOCTYPE|<!ENTITY", re.IGNORECASE),
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
)


def _detect_magic_format(raw: bytes) -> str | None:
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "gif"
    head_text = raw[:512].lstrip().decode("utf-8", errors="ignore").lower()
    if "<svg" in head_text:
        return "svg"
    return None


def _parse_svg_dimensions(raw: bytes) -> tuple[int | None, int | None, list[str]]:
    issues: list[str] = []
    text = raw.decode("utf-8", errors="replace")
    for pat in DANGEROUS_SVG_PATTERNS:
        if pat.search(text):
            issues.append("SVG 内含可执行脚本、事件属性或外部实体声明，存在 XSS 风险，已安全拦截")
            return None, None, issues

    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        issues.append("SVG XML 结构不合法，无法解析矢量视图框")
        return None, None, issues

    if not root.tag.lower().endswith("svg"):
        issues.append("根节点非 <svg>，疑似伪装矢量文件")
        return None, None, issues

    view_box = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    if view_box:
        parts = re.split(r"[\s,]+", view_box.strip())
        if len(parts) == 4:
            try:
                vw = int(round(float(parts[2])))
                vh = int(round(float(parts[3])))
                if vw > 0 and vh > 0:
                    return vw, vh, issues
            except ValueError:
                pass

    w_attr = re.sub(r"[^0-9.]", "", root.attrib.get("width", ""))
    h_attr = re.sub(r"[^0-9.]", "", root.attrib.get("height", ""))
    if w_attr and h_attr:
        try:
            return int(round(float(w_attr))), int(round(float(h_attr))), issues
        except ValueError:
            pass
    return None, None, issues


def validate_image_asset(
    *,
    raw_bytes: bytes,
    filename: str,
    rule: dict[str, Any],
    existing_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    size_bytes = len(raw_bytes)
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()

    if size_bytes == 0:
        return {
            "status": "rejected",
            "original_filename": filename,
            "actual_format": "empty",
            "width": None,
            "height": None,
            "size_bytes": 0,
            "sha256": sha256_hex,
            "issues": ["上传文件为空（0 字节）"],
            "warnings": [],
        }

    magic_fmt = _detect_magic_format(raw_bytes)
    if magic_fmt is None:
        return {
            "status": "rejected",
            "original_filename": filename,
            "actual_format": "invalid",
            "width": None,
            "height": None,
            "size_bytes": size_bytes,
            "sha256": sha256_hex,
            "issues": ["文件头魔数验证失败：该文件不是真实有效的图片（疑似改后缀伪装或损坏）"],
            "warnings": [],
        }

    allowed = [fmt.lower().replace("jpeg", "jpg") for fmt in rule.get("allowed_formats", [])]
    if allowed and magic_fmt not in allowed:
        issues.append(
            f"实际图片格式为 {magic_fmt.upper()}，当前区块仅允许：{' / '.join(a.upper() for a in allowed)}"
        )

    max_kb = int(rule.get("max_size_kb") or 2048)
    if size_bytes > max_kb * 1024:
        issues.append(
            f"文件体积 {size_bytes / 1024:.1f} KB 超出上限 {max_kb} KB"
        )

    width: int | None = None
    height: int | None = None

    if magic_fmt == "svg":
        width, height, svg_issues = _parse_svg_dimensions(raw_bytes)
        issues.extend(svg_issues)
    else:
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.verify()
            with Image.open(io.BytesIO(raw_bytes)) as img2:
                width, height = img2.size
        except Exception:
            issues.append("图片解码失败，文件可能被截断或已损坏")

    min_w = rule.get("min_width")
    min_h = rule.get("min_height")
    if width is not None and height is not None:
        if min_w and width < int(min_w):
            issues.append(f"宽度仅 {width}px，低于最低要求 {min_w}px（易造成高清屏模糊）")
        if min_h and height < int(min_h):
            issues.append(f"高度仅 {height}px，低于最低要求 {min_h}px")

        target_ratio = rule.get("target_ratio")
        if target_ratio and height > 0:
            actual_ratio = width / height
            tol = float(rule.get("ratio_tolerance") or 0.12)
            diff_ratio = abs(actual_ratio - float(target_ratio)) / float(target_ratio)
            if diff_ratio > tol:
                ratio_label = rule.get("ratio_label") or f"{target_ratio:.2f}"
                issues.append(
                    f"宽高比 {actual_ratio:.2f}（{width}×{height}）偏离要求 {ratio_label} 超过 ±{int(tol * 100)}% 容差"
                )

    if existing_hashes:
        dup_slot = existing_hashes.get(sha256_hex)
        if dup_slot and dup_slot != rule["slot_id"]:
            warnings.append(f"注意：该图片与区块「{dup_slot}」完全重复（SHA-256 相同）")

    return {
        "status": "rejected" if issues else "passed",
        "original_filename": filename,
        "actual_format": magic_fmt,
        "width": width,
        "height": height,
        "size_bytes": size_bytes,
        "sha256": sha256_hex,
        "issues": issues,
        "warnings": warnings,
    }


def validate_copy_asset(*, text: str, rule: dict[str, Any]) -> dict[str, Any]:
    cleaned = text.strip()
    char_count = len(cleaned)
    issues: list[str] = []
    warnings: list[str] = []

    min_chars = int(rule.get("min_chars") or 1)
    max_chars = int(rule.get("max_chars") or 500)

    if not cleaned:
        issues.append("文案不能为空白")
    else:
        if char_count < min_chars:
            issues.append(f"有效字数 {char_count} 少于最低要求 {min_chars} 字")
        if char_count > max_chars:
            issues.append(f"有效字数 {char_count} 超出上限 {max_chars} 字（将撑破页面布局）")

    lowered = cleaned.lower()
    hit_banned = [p for p in BANNED_COPY_PHRASES if p in lowered]
    if hit_banned:
        issues.append(f"检测到未定占位词（{', '.join(hit_banned)}），请填写正式上线文案")

    if re.search(r"<\s*script\b", lowered):
        issues.append("文案中不允许包含 <script> 标签")

    return {
        "status": "rejected" if issues else "passed",
        "copy_text": cleaned,
        "char_count": char_count,
        "sha256": hashlib.sha256(cleaned.encode("utf-8")).hexdigest(),
        "issues": issues,
        "warnings": warnings,
    }
