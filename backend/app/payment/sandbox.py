from __future__ import annotations

import secrets
from typing import Any

from .base import SpecGatePaymentProvider, sign_proof


class SandboxSpecGateProvider(SpecGatePaymentProvider):
    provider_name = "sandbox"

    def create_short_link(
        self, *, order_no: str, project_id: str, subject: str, amount_fen: int
    ) -> tuple[str, str, str]:
        short_code = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
        cashier_url = f"{self.settings.base_url}/pay/short/{short_code}"
        short_link = f"https://aipay-sandbox.local/sg/{short_code}"
        return short_code, short_link, cashier_url

    def verify_async_notify(self, form_data: dict[str, str]) -> tuple[bool, str]:
        if form_data.get("sandbox_secret") != self.settings.gateway_hmac_secret:
            return False, "invalid sandbox secret"
        return True, "ok"

    def confirm_sandbox_payment(
        self, order: dict[str, Any], trade_no: str | None = None
    ) -> tuple[bool, dict[str, Any] | None]:
        proof = sign_proof(
            order_no=order["order_no"],
            project_id=order["project_id"],
            spec_hash=order["spec_hash"],
            amount_fen=int(order["amount_fen"]),
            secret=self.settings.gateway_hmac_secret,
        )
        tx_id = trade_no or f"202611119900{secrets.token_hex(4).upper()}"
        return self.db.mark_order_paid(
            order_no=order["order_no"],
            trade_no=tx_id,
            payment_proof=proof,
            event_id=f"sandbox:{order['order_no']}",
            provider=self.provider_name,
            raw_payload={"mode": "sandbox", "trade_no": tx_id},
        )
