from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        app_host="127.0.0.1",
        app_port=8020,
        data_dir=tmp_path / "data",
        base_url="http://127.0.0.1:8020",
        price_project_pack_fen=1990,
        price_studio_pass_fen=4990,
        payment_provider="sandbox",
        gateway_hmac_secret="specgate-test-secret",
        alipay_app_id="",
        alipay_private_key="",
        alipay_public_key="",
        alipay_gateway="",
        alipay_notify_url="",
        llm_api_key="",
        llm_base_url="",
        llm_model="gpt-4o-mini",
    )
    return TestClient(create_app(settings))


def test_specgate_demo_fix_402_checkout_and_zip(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # 1. Demo project starts with 1 passed, 3 rejected, 2 missing
    demo = client.post("/api/projects/demo/saas_landing")
    assert demo.status_code == 200
    proj = demo.json()
    pid = proj["project_id"]
    assert proj["summary"]["total_slots"] == 6
    assert proj["summary"]["passed_slots"] == 1
    assert proj["summary"]["rejected_slots"] == 3
    assert proj["summary"]["missing_slots"] == 2
    assert proj["summary"]["balanced"] is True
    assert len(proj["rejection_history"]) == 3

    # 2. Wrong client access code rejected with 403
    bad_code = client.post(
        f"/api/projects/{pid}/slots/hero_headline/copy",
        json={"text": "10分钟搞定数据分析", "access_code": "WRONG1"},
    )
    assert bad_code.status_code == 403

    # 3. Client fixes rejected slots using correct access code & demo-fix
    ok_copy = client.post(
        f"/api/projects/{pid}/slots/hero_headline/copy",
        json={"text": "10分钟搞定智能数据分析", "access_code": proj["access_code"]},
    )
    assert ok_copy.status_code == 200
    assert ok_copy.json()["submissions"]["hero_headline"]["status"] == "passed"

    fix_hero = client.post(f"/api/projects/{pid}/slots/hero_banner/demo-fix")
    assert fix_hero.status_code == 200
    assert fix_hero.json()["submissions"]["hero_banner"]["status"] == "passed"

    # 4. Trigger Machine/Vibe 402 pack export
    r402 = client.post(
        "/api/v1/machine/pack",
        json={"project_id": pid, "plan_type": "project_pack"},
    )
    assert r402.status_code == 402
    assert r402.headers.get("Payment-Needed")
    order_no = r402.json()["order_no"]

    # 5. Tampered amount notify rejected
    tamper = client.post(
        "/api/payments/alipay/notify",
        data={
            "sandbox_secret": "specgate-test-secret",
            "out_trade_no": order_no,
            "total_amount": "0.01",
            "trade_status": "TRADE_SUCCESS",
            "trade_no": "BAD",
            "notify_id": "evt_bad",
        },
    )
    assert tamper.status_code == 400

    # 6. Sandbox confirm + idempotent retry + download structured ZIP
    conf = client.post(f"/api/payments/orders/{order_no}/sandbox-confirm")
    assert conf.status_code == 200
    proof = conf.json()["payment_proof"]

    r200 = client.post(
        "/api/v1/machine/pack",
        headers={"X-Payment-Proof": proof, "Accept": "application/zip"},
        json={"project_id": pid, "plan_type": "project_pack"},
    )
    assert r200.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r200.content)) as zf:
        names = zf.namelist()
        assert "assets/01_Hero主视觉区/hero-banner.png" in names
        assert "assets/01_Hero主视觉区/hero-headline.txt" in names
        assert "assets/04_SEO与社交分享/og-cover.png" in names
        assert "00_项目文案与区块清单.json" in names
        assert "00_规格验收与缺项报告.md" in names
        assert "00_历史拒收拦截记录.xlsx" in names
