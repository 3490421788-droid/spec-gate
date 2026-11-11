import { useEffect, useRef, useState } from "react";
import type { Pay402Payload } from "../types";

interface CheckoutDialogProps {
  open: boolean;
  bill: Pay402Payload | null;
  onClose: () => void;
  onConfirmSandboxPay: (orderNo: string) => Promise<void>;
}

function decodeBase64Json(b64: string): string {
  try {
    const pad = "=".repeat((4 - (b64.length % 4)) % 4);
    const normalized = (b64 + pad).replace(/-/g, "+").replace(/_/g, "/");
    const bin = atob(normalized);
    const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
    return JSON.stringify(JSON.parse(new TextDecoder().decode(bytes)), null, 2);
  } catch {
    return b64;
  }
}

export function CheckoutDialog({
  open,
  bill,
  onClose,
  onConfirmSandboxPay,
}: CheckoutDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [paying, setPaying] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (open && bill && !dlg.open) {
      setError(null);
      dlg.showModal();
    } else if ((!open || !bill) && dlg.open) {
      dlg.close();
    }
  }, [open, bill]);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg || "closedBy" in HTMLDialogElement.prototype) return;

    const outside = (e: PointerEvent) => {
      const r = dlg.getBoundingClientRect();
      return (
        e.clientX < r.left ||
        e.clientX > r.right ||
        e.clientY < r.top ||
        e.clientY > r.bottom
      );
    };
    let pressedOutside = false;
    const onDown = (e: PointerEvent) => {
      pressedOutside = outside(e);
    };
    const onUp = (e: PointerEvent) => {
      if (pressedOutside && outside(e)) dlg.close("dismiss");
    };
    dlg.addEventListener("pointerdown", onDown);
    dlg.addEventListener("pointerup", onUp);
    return () => {
      dlg.removeEventListener("pointerdown", onDown);
      dlg.removeEventListener("pointerup", onUp);
    };
  }, []);

  const handleClose = () => {
    const dlg = dialogRef.current;
    if (dlg) dlg.returnValue = "";
    onClose();
  };

  const handleConfirm = async () => {
    if (!bill) return;
    setPaying(true);
    setError(null);
    try {
      await onConfirmSandboxPay(bill.order_no);
    } catch (err) {
      setError(err instanceof Error ? err.message : "沙箱确认失败");
    } finally {
      setPaying(false);
    }
  };

  return (
    <dialog
      ref={dialogRef}
      closedby="any"
      aria-labelledby="sg-checkout-title"
      className="modal-dialog"
      onClose={handleClose}
    >
      {bill && (
        <div className="dialog-body">
          <div className="dialog-header">
            <div>
              <span className="protocol-badge">HTTP 402 · 支付宝 AI 付收银台</span>
              <h2 id="sg-checkout-title">解锁建站工程素材归档包</h2>
            </div>
            <form method="dialog">
              <button
                type="submit"
                value="close"
                className="dialog-close-btn"
                aria-label="关闭收银台弹窗"
              >
                ✕
              </button>
            </form>
          </div>

          <div className="bill-amount-box">
            <div>
              <span className="muted-label">
                {bill.plan_type === "studio_pass" ? "工作室无限重检通行证" : "单项目目录化工程包"}
              </span>
              <div className="bill-price">¥ {bill.amount_yuan}</div>
            </div>
            <div className="bill-meta-right">
              <span>订单号：<code>{bill.order_no}</code></span>
              <span>规格指纹：<code>{bill.spec_hash}</code></span>
            </div>
          </div>

          <div className="shortlink-box">
            <span>支付短链：<code>{bill.payment_short_link}</code></span>
            <a href={bill.cashier_url} target="_blank" rel="noreferrer" className="inline-link">
              独立收银页 ↗
            </a>
          </div>

          <details className="raw-protocol-details">
            <summary>查看 HTTP 402 响应头（Payment-Needed）</summary>
            <pre tabIndex={0}>
              <code>{`Payment-Needed: ${bill.payment_needed_header}\n\n${decodeBase64Json(bill.payment_needed_header)}`}</code>
            </pre>
          </details>

          {error && (
            <div className="alert-error" role="alert">
              {error}
            </div>
          )}

          <div className="dialog-footer">
            <form method="dialog">
              <button type="submit" value="cancel" className="btn-secondary">
                取消
              </button>
            </form>
            <button
              type="button"
              className="btn-primary"
              disabled={paying}
              onClick={handleConfirm}
              autoFocus
            >
              {paying ? "正在验签解锁..." : `确认模拟付款 ¥${bill.amount_yuan} 并解锁下载`}
            </button>
          </div>
        </div>
      )}
    </dialog>
  );
}
