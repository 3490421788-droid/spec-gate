from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill


def compute_spec_hash(slots: list[dict[str, Any]]) -> str:
    raw = json.dumps(slots, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def compute_project_summary(
    slots: list[dict[str, Any]], submissions: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    total = len(slots)
    required = sum(1 for s in slots if s.get("required", True))
    passed = 0
    passed_req = 0
    rejected = 0
    missing = 0

    for s in slots:
        sub = submissions.get(s["slot_id"], {})
        st = sub.get("status", "missing")
        if st == "passed":
            passed += 1
            if s.get("required", True):
                passed_req += 1
        elif st == "rejected":
            rejected += 1
        else:
            missing += 1

    readiness = int(round((passed_req / required) * 100)) if required else 100
    return {
        "total_slots": total,
        "required_slots": required,
        "passed_slots": passed,
        "passed_required": passed_req,
        "rejected_slots": rejected,
        "missing_slots": missing,
        "readiness_percent": readiness,
        "balanced": total == (passed + rejected + missing),
    }


def _build_rejections_xlsx(rejection_history: list[dict[str, Any]]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "拦截拒收记录"

    headers = ["时间", "区块ID", "区块名称", "客户提交内容", "拦截原因"]
    ws.append(headers)
    fill = PatternFill("solid", fgColor="1E293B")
    font = Font(bold=True, color="FFFFFF")
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = fill
        c.font = font
        c.alignment = Alignment(horizontal="left", vertical="center")

    for item in rejection_history:
        ws.append(
            [
                item.get("timestamp", ""),
                item.get("slot_id", ""),
                item.get("slot_title", ""),
                item.get("submitted_name", ""),
                "；".join(item.get("reasons", [])),
            ]
        )

    for col in ws.columns:
        letter = openpyxl.utils.get_column_letter(col[0].column)
        max_len = max((len(str(c.value or "")) for c in col), default=12)
        ws.column_dimensions[letter].width = min(max(max_len + 4, 14), 56)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_project_delivery_zip(
    *,
    project: dict[str, Any],
    assets_dir: Path,
    order_no: str,
) -> bytes:
    slots = project["slots"]
    submissions = project["submissions"]
    summary = compute_project_summary(slots, submissions)

    manifest_data: dict[str, Any] = {
        "project_id": project["project_id"],
        "title": project["title"],
        "client_name": project["client_name"],
        "order_no": order_no,
        "readiness_percent": summary["readiness_percent"],
        "copy_blocks": {},
        "asset_files": {},
        "missing_or_rejected": [],
    }
    report_lines = [
        "# 收料门 · SpecGate 建站素材规格验收报告",
        "",
        f"- **项目名称**：{project['title']} (`{project['project_id']}`)",
        f"- **委托客户**：{project['client_name']}",
        f"- **履约订单号**：`{order_no}`",
        f"- **必交区块齐套率**：`{summary['passed_required']} / {summary['required_slots']}`（`{summary['readiness_percent']}%`）",
        f"- **守恒核对**：`{summary['total_slots']} 总区块 == {summary['passed_slots']} 合格 + {summary['rejected_slots']} 被拒收 + {summary['missing_slots']} 待提交`",
        "",
        "## 各页面区块验收明细",
        "",
    ]

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for slot in slots:
            sid = slot["slot_id"]
            sub = submissions.get(sid, {"status": "missing"})
            st = sub.get("status", "missing")
            folder = slot["section_folder"]

            if st == "passed":
                if slot["kind"] == "image":
                    ext = sub.get("actual_format") or "png"
                    arc_path = f"assets/{folder}/{slot['canonical_name']}.{ext}"
                    stored_file = assets_dir / f"{sid}.{ext}"
                    if stored_file.is_file():
                        zf.write(stored_file, arcname=arc_path)
                    manifest_data["asset_files"][sid] = {
                        "path": arc_path,
                        "width": sub.get("width"),
                        "height": sub.get("height"),
                        "format": ext,
                        "sha256": sub.get("sha256"),
                    }
                    report_lines.append(
                        f"- **[合格] {slot['title']} (`{sid}`)**: `{arc_path}` · {sub.get('width')}×{sub.get('height')} · SHA-256 `{str(sub.get('sha256'))[:12]}`"
                    )
                else:
                    arc_path = f"assets/{folder}/{slot['canonical_name']}.txt"
                    copy_text = sub.get("copy_text") or ""
                    zf.writestr(arc_path, copy_text.encode("utf-8"))
                    manifest_data["copy_blocks"][sid] = copy_text
                    report_lines.append(
                        f"- **[合格] {slot['title']} (`{sid}`)**: `{arc_path}` · {sub.get('char_count')} 字"
                    )
            else:
                reason = (
                    "尚未提交"
                    if st == "missing"
                    else "；".join(sub.get("issues", ["规格校验未通过"]))
                )
                manifest_data["missing_or_rejected"].append(
                    {"slot_id": sid, "title": slot["title"], "status": st, "reason": reason}
                )
                report_lines.append(
                    f"- **[{'待重传' if st == 'rejected' else '缺项'}] {slot['title']} (`{sid}`)**: {reason}"
                )

        zf.writestr(
            "00_项目文案与区块清单.json",
            json.dumps(manifest_data, ensure_ascii=False, indent=2).encode("utf-8"),
        )
        zf.writestr("00_规格验收与缺项报告.md", "\n".join(report_lines).encode("utf-8"))
        zf.writestr(
            "00_历史拒收拦截记录.xlsx",
            _build_rejections_xlsx(project.get("rejection_history", [])),
        )

    return zip_buf.getvalue()
