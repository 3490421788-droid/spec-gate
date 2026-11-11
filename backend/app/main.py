from __future__ import annotations

import copy
import secrets
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .config import PROJECT_ROOT, Settings, get_settings
from .db import Database, utc_now_iso
from .engine.packager import (
    build_project_delivery_zip,
    compute_project_summary,
    compute_spec_hash,
)
from .engine.presets import (
    PRESET_SLOTS,
    get_compliant_sample_file,
    get_demo_seed_submissions,
)
from .engine.spec_validator import validate_copy_asset, validate_image_asset
from .models import CheckoutRequest, CopySubmitRequest, CreateProjectRequest, UpdateSlotsRequest
from .payment.alipay_gateway import AlipaySpecGateProvider
from .payment.base import SpecGatePaymentProvider, sign_proof
from .payment.sandbox import SandboxSpecGateProvider


def _make_provider(settings: Settings, db: Database) -> SpecGatePaymentProvider:
    if settings.payment_provider == "alipay":
        return AlipaySpecGateProvider(settings, db)
    return SandboxSpecGateProvider(settings, db)


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    settings = custom_settings or get_settings()
    db = Database(settings.data_dir / "specgate.sqlite")
    provider = _make_provider(settings, db)

    app = FastAPI(
        title="收料门 · SpecGate — D09 建站素材硬校验与交付工作台",
        version="1.0.0",
        description="按页面区块校验像素、比例、格式魔数、SVG 安全与字数门禁",
    )
    app.state.settings = settings
    app.state.db = db
    app.state.provider = provider

    assets_root = settings.data_dir / "assets"
    assets_root.mkdir(parents=True, exist_ok=True)

    def _hydrate_state(proj: dict[str, Any]) -> dict[str, Any]:
        summary = compute_project_summary(proj["slots"], proj["submissions"])
        paid = db.get_paid_order_for_project(proj["project_id"], proj["spec_hash"])
        return {
            **proj,
            "summary": summary,
            "is_unlocked": bool(paid),
            "unlocked_order_no": paid["order_no"] if paid else None,
            "unlocked_plan": paid["plan_type"] if paid else None,
            "price_project_pack_fen": settings.price_project_pack_fen,
            "price_studio_pass_fen": settings.price_studio_pass_fen,
        }

    def _apply_image_submission(
        proj: dict[str, Any], slot_id: str, raw_bytes: bytes, filename: str
    ) -> dict[str, Any]:
        slot_rule = next((s for s in proj["slots"] if s["slot_id"] == slot_id), None)
        if not slot_rule or slot_rule["kind"] != "image":
            raise HTTPException(status_code=404, detail="图片区块不存在")

        existing_hashes = {
            sub["sha256"]: sid
            for sid, sub in proj["submissions"].items()
            if sub.get("status") == "passed" and sub.get("sha256")
        }
        result = validate_image_asset(
            raw_bytes=raw_bytes,
            filename=filename,
            rule=slot_rule,
            existing_hashes=existing_hashes,
        )
        now_iso = utc_now_iso()
        proj["submissions"][slot_id] = {
            "slot_id": slot_id,
            "submitted_at": now_iso,
            **result,
        }

        proj_dir = assets_root / proj["project_id"]
        proj_dir.mkdir(parents=True, exist_ok=True)
        if result["status"] == "passed":
            ext = result["actual_format"] or "png"
            for old in proj_dir.glob(f"{slot_id}.*"):
                old.unlink(missing_ok=True)
            (proj_dir / f"{slot_id}.{ext}").write_bytes(raw_bytes)
        else:
            proj["rejection_history"].insert(
                0,
                {
                    "timestamp": now_iso,
                    "slot_id": slot_id,
                    "slot_title": slot_rule["title"],
                    "submitted_name": filename,
                    "reasons": result["issues"],
                },
            )
            proj["rejection_history"] = proj["rejection_history"][:50]

        db.save_project(proj)
        return _hydrate_state(proj)

    def _apply_copy_submission(
        proj: dict[str, Any], slot_id: str, text: str
    ) -> dict[str, Any]:
        slot_rule = next((s for s in proj["slots"] if s["slot_id"] == slot_id), None)
        if not slot_rule or slot_rule["kind"] != "copy":
            raise HTTPException(status_code=404, detail="文案区块不存在")

        result = validate_copy_asset(text=text, rule=slot_rule)
        now_iso = utc_now_iso()
        proj["submissions"][slot_id] = {
            "slot_id": slot_id,
            "submitted_at": now_iso,
            **result,
        }
        if result["status"] == "rejected":
            proj["rejection_history"].insert(
                0,
                {
                    "timestamp": now_iso,
                    "slot_id": slot_id,
                    "slot_title": slot_rule["title"],
                    "submitted_name": f"{text.strip()[:24]}..." if len(text.strip()) > 24 else text.strip(),
                    "reasons": result["issues"],
                },
            )
            proj["rejection_history"] = proj["rejection_history"][:50]

        db.save_project(proj)
        return _hydrate_state(proj)

    def _create_project(
        *, title: str, client_name: str, preset: str, seed_demo: bool
    ) -> dict[str, Any]:
        slots = copy.deepcopy(PRESET_SLOTS.get(preset, PRESET_SLOTS["saas_landing"]))
        project_id = f"sg_{secrets.token_hex(5)}"
        access_code = secrets.token_hex(3).upper()
        submissions = {s["slot_id"]: {"slot_id": s["slot_id"], "status": "missing"} for s in slots}
        proj = {
            "project_id": project_id,
            "title": title,
            "client_name": client_name,
            "template_type": preset,
            "access_code": access_code,
            "created_at": utc_now_iso(),
            "spec_hash": compute_spec_hash(slots),
            "slots": slots,
            "submissions": submissions,
            "rejection_history": [],
        }
        db.save_project(proj)

        if seed_demo:
            for item in get_demo_seed_submissions(preset):
                if item["kind"] == "image":
                    _apply_image_submission(
                        proj, item["slot_id"], item["raw_bytes"], item["filename"]
                    )
                else:
                    _apply_copy_submission(proj, item["slot_id"], item["text"])
                proj = db.get_project(project_id) or proj

        return _hydrate_state(proj)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "收料门 · SpecGate",
            "payment_provider": settings.payment_provider,
            "protocol": "alipay-machine-pay-402/v1",
        }

    @app.post("/api/projects/demo/{preset}")
    def create_demo_project(preset: str) -> dict[str, Any]:
        if preset not in PRESET_SLOTS:
            raise HTTPException(status_code=404, detail="预设模板不存在")
        titles = {
            "saas_landing": ("云析 AI 官网改版 · 客户素材验收门户", "云析智能科技"),
            "ecommerce_brand": ("青岚新茶饮独立站 · 上新素材门户", "青岚茶研社"),
            "minimal_portfolio": ("独立建筑设计师个人作品集站点", "周亦安工作室"),
        }
        title, client = titles[preset]
        return _create_project(
            title=title, client_name=client, preset=preset, seed_demo=True
        )

    @app.post("/api/projects")
    def create_project(req: CreateProjectRequest) -> dict[str, Any]:
        return _create_project(
            title=req.title,
            client_name=req.client_name,
            preset=req.preset,
            seed_demo=False,
        )

    @app.get("/api/projects/{project_id}")
    def get_project(project_id: str) -> dict[str, Any]:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        return _hydrate_state(proj)

    @app.put("/api/projects/{project_id}/slots")
    def update_project_slots(project_id: str, req: UpdateSlotsRequest) -> dict[str, Any]:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        new_slots = [s.model_dump() for s in req.slots]
        proj["slots"] = new_slots
        proj["spec_hash"] = compute_spec_hash(new_slots)
        for s in new_slots:
            if s["slot_id"] not in proj["submissions"]:
                proj["submissions"][s["slot_id"]] = {
                    "slot_id": s["slot_id"],
                    "status": "missing",
                }
        db.save_project(proj)
        return _hydrate_state(proj)

    @app.post("/api/projects/{project_id}/slots/{slot_id}/image")
    async def submit_slot_image(
        project_id: str,
        slot_id: str,
        file: UploadFile = File(...),
        access_code: str | None = Form(default=None),
    ) -> dict[str, Any]:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        if access_code is not None and access_code.strip().upper() != proj["access_code"]:
            raise HTTPException(status_code=403, detail="客户交料访问口令错误")
        raw = await file.read()
        return _apply_image_submission(
            proj, slot_id, raw, file.filename or "upload.png"
        )

    @app.post("/api/projects/{project_id}/slots/{slot_id}/copy")
    def submit_slot_copy(
        project_id: str, slot_id: str, req: CopySubmitRequest
    ) -> dict[str, Any]:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        if req.access_code is not None and req.access_code.strip().upper() != proj["access_code"]:
            raise HTTPException(status_code=403, detail="客户交料访问口令错误")
        return _apply_copy_submission(proj, slot_id, req.text)

    @app.post("/api/projects/{project_id}/slots/{slot_id}/demo-fix")
    def submit_demo_compliant_fix(project_id: str, slot_id: str) -> dict[str, Any]:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        slot_rule = next((s for s in proj["slots"] if s["slot_id"] == slot_id), None)
        if not slot_rule:
            raise HTTPException(status_code=404, detail="区块不存在")
        if slot_rule["kind"] == "image":
            fname, raw, _ = get_compliant_sample_file(slot_id)
            return _apply_image_submission(proj, slot_id, raw, fname)
        sample_copy = {
            "hero_headline": "10分钟搞定企业级智能数据分析",
            "footer_copyright": "© 2026 云析智能科技 · 沪ICP备2026008812号",
            "brand_slogan": "鲜萃原叶，现泡零负担",
            "brand_story": "青岚茶研社坚持严选高山原叶与当日鲜奶现萃，以极简透明配料表为都市青年打造每日轻松饮用的新式现泡好茶。",
            "bio_tagline": "专注极简空间与可持续商业建筑设计",
        }.get(slot_id, "符合规格要求的标准正式发布文案内容")
        return _apply_copy_submission(proj, slot_id, sample_copy)

    @app.get("/api/projects/{project_id}/slots/{slot_id}/sample-asset")
    def download_sample_asset(project_id: str, slot_id: str) -> Response:
        fname, raw, mime = get_compliant_sample_file(slot_id)
        return Response(
            content=raw,
            media_type=mime,
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    @app.get("/api/projects/{project_id}/slots/{slot_id}/preview")
    def get_slot_preview_image(project_id: str, slot_id: str) -> Response:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        sub = proj["submissions"].get(slot_id, {})
        ext = sub.get("actual_format")
        if sub.get("status") != "passed" or not ext:
            raise HTTPException(status_code=404, detail="暂无已通过验收的图片文件")
        img_path = assets_root / project_id / f"{slot_id}.{ext}"
        if not img_path.is_file():
            raise HTTPException(status_code=404, detail="图片文件未找到")
        mime_map = {
            "png": "image/png",
            "jpg": "image/jpeg",
            "webp": "image/webp",
            "svg": "image/svg+xml",
            "gif": "image/gif",
        }
        return FileResponse(str(img_path), media_type=mime_map.get(ext, "application/octet-stream"))

    @app.post("/api/v1/machine/pack")
    def machine_pack_export(
        req: CheckoutRequest,
        request: Request,
        x_payment_proof: str | None = Header(default=None),
    ) -> Response:
        proj = db.get_project(req.project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")

        paid_order = provider.authorize_export(
            project_id=req.project_id,
            spec_hash=proj["spec_hash"],
            payment_proof=x_payment_proof,
        )
        if not paid_order:
            subject = f"收料门SpecGate-{proj['title']}"
            pending = provider.get_or_create_pending_order(
                project_id=req.project_id,
                spec_hash=proj["spec_hash"],
                plan_type=req.plan_type,
                subject=subject,
            )
            payload_402 = provider.build_402_payload(pending)
            return JSONResponse(
                status_code=402,
                content=payload_402,
                headers={
                    "Payment-Needed": payload_402["payment_needed_header"],
                    "X-Payment-Order": payload_402["order_no"],
                    "Cache-Control": "no-store",
                },
            )

        if "application/zip" in request.headers.get("accept", ""):
            zip_bytes = build_project_delivery_zip(
                project=proj,
                assets_dir=assets_root / proj["project_id"],
                order_no=paid_order["order_no"],
            )
            return Response(
                content=zip_bytes,
                media_type="application/zip",
                headers={
                    "Content-Disposition": f'attachment; filename="SpecGate_{req.project_id}.zip"',
                    "X-Fulfilled-Order": paid_order["order_no"],
                },
            )

        return JSONResponse(
            status_code=200,
            content={
                "status": "fulfilled",
                "order_no": paid_order["order_no"],
                "project_id": req.project_id,
                "spec_hash": proj["spec_hash"],
                "plan_type": paid_order["plan_type"],
                "payment_proof": paid_order["payment_proof"],
                "download_url": f"/api/projects/{req.project_id}/download",
            },
        )

    @app.get("/api/projects/{project_id}/download")
    def download_project_zip(
        project_id: str, x_payment_proof: str | None = Header(default=None)
    ) -> Response:
        proj = db.get_project(project_id)
        if not proj:
            raise HTTPException(status_code=404, detail="项目不存在")
        paid_order = provider.authorize_export(
            project_id=project_id,
            spec_hash=proj["spec_hash"],
            payment_proof=x_payment_proof,
        )
        if not paid_order:
            raise HTTPException(status_code=402, detail="当前规格版本尚未解锁支付")
        zip_bytes = build_project_delivery_zip(
            project=proj,
            assets_dir=assets_root / project_id,
            order_no=paid_order["order_no"],
        )
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="SpecGate_{project_id}.zip"',
                "X-Fulfilled-Order": paid_order["order_no"],
            },
        )

    @app.get("/api/payments/orders/{order_no}")
    def get_order_status(order_no: str) -> dict[str, Any]:
        order = db.get_order(order_no)
        if not order:
            raise HTTPException(status_code=404, detail="订单不存在")
        return order

    @app.post("/api/payments/orders/{order_no}/sandbox-confirm")
    def sandbox_confirm_order(order_no: str) -> dict[str, Any]:
        if settings.payment_provider != "sandbox":
            raise HTTPException(status_code=403, detail="非沙箱模式不允许模拟确认")
        order = db.get_order(order_no)
        if not order:
            raise HTTPException(status_code=404, detail="订单不存在")
        assert isinstance(provider, SandboxSpecGateProvider)
        newly_paid, updated = provider.confirm_sandbox_payment(order)
        assert updated is not None
        return {
            "newly_paid": newly_paid,
            "order_no": updated["order_no"],
            "status": updated["status"],
            "trade_no": updated["trade_no"],
            "payment_proof": updated["payment_proof"],
            "download_url": f"/api/projects/{updated['project_id']}/download",
        }

    @app.post("/api/payments/alipay/notify")
    async def alipay_notify(request: Request) -> PlainTextResponse:
        form = await request.form()
        form_data = {str(k): str(v) for k, v in form.items()}
        valid, reason = provider.verify_async_notify(form_data)
        if not valid:
            return PlainTextResponse(f"failure:{reason}", status_code=400)
        order_no = form_data.get("out_trade_no", "")
        order = db.get_order(order_no)
        if not order:
            return PlainTextResponse("failure:order_not_found", status_code=404)
        expected_yuan = f"{int(order['amount_fen']) / 100:.2f}"
        if form_data.get("total_amount", "") != expected_yuan:
            return PlainTextResponse("failure:amount_mismatch", status_code=400)
        if form_data.get("trade_status") in ("TRADE_SUCCESS", "TRADE_FINISHED"):
            proof = sign_proof(
                order_no=order["order_no"],
                project_id=order["project_id"],
                spec_hash=order["spec_hash"],
                amount_fen=int(order["amount_fen"]),
                secret=settings.gateway_hmac_secret,
            )
            db.mark_order_paid(
                order_no=order_no,
                trade_no=form_data.get("trade_no", f"ALI_{order_no}"),
                payment_proof=proof,
                event_id=form_data.get("notify_id", f"notify_{order_no}"),
                provider=provider.provider_name,
                raw_payload=form_data,
            )
        return PlainTextResponse("success", status_code=200)

    @app.get("/pay/short/{short_code}")
    def short_link_cashier(short_code: str) -> HTMLResponse:
        order = db.get_order_by_short_code(short_code)
        if not order:
            return HTMLResponse("<h1>支付短链无效或已过期</h1>", status_code=404)
        amount_yuan = f"{int(order['amount_fen']) / 100:.2f}"
        return HTMLResponse(
            f"<!DOCTYPE html><html lang='zh-CN'><meta charset='utf-8'><title>收料门 SpecGate 收银台</title>"
            f"<body style='font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:2rem;'>"
            f"<h1>收料门 · SpecGate 沙箱收银台</h1><p>订单：{order['order_no']} · 金额：¥{amount_yuan} · 状态：{order['status']}</p>"
            f"<button onclick=\"fetch('/api/payments/orders/{order['order_no']}/sandbox-confirm',{{method:'POST'}}).then(()=>location.reload())\">模拟确认付款</button>"
            f"</body></html>"
        )

    frontend_dist = PROJECT_ROOT / "frontend" / "dist"
    assets_dir = frontend_dist / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/favicon.svg")
    def favicon() -> Response:
        fav = frontend_dist / "favicon.svg"
        if fav.is_file():
            return FileResponse(str(fav), media_type="image/svg+xml")
        return Response(status_code=404)

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str) -> Response:
        if full_path.startswith("api/") or full_path.startswith("pay/"):
            raise HTTPException(status_code=404, detail="Not Found")
        index_html = frontend_dist / "index.html"
        if index_html.is_file():
            return FileResponse(str(index_html), media_type="text/html")
        return JSONResponse({"service": "收料门 · SpecGate API"})

    return app


app = create_app()
