import { useState } from "react";
import {
  createDemoProject,
  createProject,
  fetchProject,
  requestProjectPack,
  sandboxConfirmOrder,
  submitDemoFix,
  submitSlotCopy,
  submitSlotImage,
  updateSlotRules,
} from "./api";
import { CheckoutDialog } from "./components/CheckoutDialog";
import { LandingStage } from "./components/LandingStage";
import { TopBar } from "./components/TopBar";
import { WorkspaceStage } from "./components/WorkspaceStage";
import type { Pay402Payload, ProjectState, SlotRule } from "./types";

export default function App() {
  const [project, setProject] = useState<ProjectState | null>(null);
  const [loading, setLoading] = useState(false);
  const [busySlotId, setBusySlotId] = useState<string | null>(null);
  const [savingRules, setSavingRules] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusNote, setStatusNote] = useState("");
  const [bill402, setBill402] = useState<Pay402Payload | null>(null);
  const [pendingPlan, setPendingPlan] = useState<"project_pack" | "studio_pass">(
    "project_pack"
  );
  const [paymentProof, setPaymentProof] = useState<string | null>(null);

  const handleStartDemo = async (
    preset: "saas_landing" | "ecommerce_brand" | "minimal_portfolio"
  ) => {
    setLoading(true);
    setErrorMsg(null);
    setPaymentProof(null);
    try {
      const data = await createDemoProject(preset);
      setProject(data);
      setStatusNote(`已加载演示门户：${data.title}`);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "加载演示门户失败");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async (params: {
    title: string;
    client_name: string;
    preset: "saas_landing" | "ecommerce_brand" | "minimal_portfolio";
  }) => {
    setLoading(true);
    setErrorMsg(null);
    setPaymentProof(null);
    try {
      const data = await createProject(params);
      setProject(data);
      setStatusNote(`已创建建站验收门户：${data.title}`);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "创建门户失败");
    } finally {
      setLoading(false);
    }
  };

  const handleUploadImage = async (
    slotId: string,
    file: File,
    accessCode: string
  ) => {
    if (!project) return;
    setBusySlotId(slotId);
    setErrorMsg(null);
    try {
      const updated = await submitSlotImage(
        project.project_id,
        slotId,
        file,
        accessCode
      );
      setProject(updated);
      setStatusNote(`已完成图片规格校验：${file.name}`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "图片校验失败");
    } finally {
      setBusySlotId(null);
    }
  };

  const handleSubmitCopy = async (
    slotId: string,
    text: string,
    accessCode: string
  ) => {
    if (!project) return;
    setBusySlotId(slotId);
    setErrorMsg(null);
    try {
      const updated = await submitSlotCopy(
        project.project_id,
        slotId,
        text,
        accessCode
      );
      setProject(updated);
      setStatusNote("已完成文案字数与占位词校验");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "文案提交失败");
    } finally {
      setBusySlotId(null);
    }
  };

  const handleDemoFix = async (slotId: string) => {
    if (!project) return;
    setBusySlotId(slotId);
    setErrorMsg(null);
    try {
      const updated = await submitDemoFix(project.project_id, slotId);
      setProject(updated);
      setStatusNote(`已用合规样本更新区块 ${slotId}`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "示例修复失败");
    } finally {
      setBusySlotId(null);
    }
  };

  const handleSaveRules = async (slots: SlotRule[]) => {
    if (!project) return;
    setSavingRules(true);
    setErrorMsg(null);
    try {
      const updated = await updateSlotRules(project.project_id, slots);
      setProject(updated);
      setStatusNote("已更新区块规格要求");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "保存规格失败");
    } finally {
      setSavingRules(false);
    }
  };

  const handleTriggerExport = async (
    planType: "project_pack" | "studio_pass"
  ) => {
    if (!project) return;
    setExporting(true);
    setErrorMsg(null);
    setPendingPlan(planType);
    try {
      const res = await requestProjectPack({
        projectId: project.project_id,
        planType,
        paymentProof,
      });
      if (res.kind === "402") {
        setBill402(res.payload);
      } else {
        const refreshed = await fetchProject(project.project_id);
        setProject(refreshed);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "导出校验失败");
    } finally {
      setExporting(false);
    }
  };

  const handleConfirmSandboxPay = async (orderNo: string) => {
    if (!project) return;
    const conf = await sandboxConfirmOrder(orderNo);
    setPaymentProof(conf.payment_proof);
    const retry = await requestProjectPack({
      projectId: project.project_id,
      planType: pendingPlan,
      paymentProof: conf.payment_proof,
    });
    if (retry.kind === "200") {
      const refreshed = await fetchProject(project.project_id);
      setProject(refreshed);
      setBill402(null);
      setStatusNote("付款验签成功，工程素材 ZIP 已解锁");
    }
  };

  const handleReset = () => {
    setProject(null);
    setBill402(null);
    setPaymentProof(null);
    setErrorMsg(null);
    setStatusNote("");
  };

  return (
    <div className="app-shell">
      <TopBar
        isLanding={!project}
        loading={loading}
        onReset={handleReset}
        onQuickDemo={() => handleStartDemo("saas_landing")}
      />

      <main className="main-content">
        <div className="visually-hidden" role="status" aria-live="polite">
          {statusNote}
        </div>

        {errorMsg && (
          <div className="container">
            <div className="alert-error banner-error" role="alert">
              {errorMsg}
            </div>
          </div>
        )}

        {!project ? (
          <LandingStage
            loading={loading}
            onStartDemo={handleStartDemo}
            onCreateProject={handleCreateProject}
          />
        ) : (
          <WorkspaceStage
            project={project}
            busySlotId={busySlotId}
            savingRules={savingRules}
            exporting={exporting}
            onUploadImage={handleUploadImage}
            onSubmitCopy={handleSubmitCopy}
            onDemoFix={handleDemoFix}
            onSaveRules={handleSaveRules}
            onTriggerExport={handleTriggerExport}
          />
        )}
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <span>收料门 · SpecGate — PAYATHON 2026 D09 作品</span>
          <span>魔数校验 · SVG XSS 防护 · 按区块工程归档 · HTTP 402 &amp; Vibe Pay 就绪</span>
        </div>
      </footer>

      <CheckoutDialog
        open={Boolean(bill402)}
        bill={bill402}
        onClose={() => setBill402(null)}
        onConfirmSandboxPay={handleConfirmSandboxPay}
      />
    </div>
  );
}
