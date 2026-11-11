import type { PackResult, ProjectState, SlotRule } from "./types";

async function parseError(resp: Response): Promise<string> {
  try {
    const data = await resp.json();
    if (typeof data?.detail === "string") return data.detail;
    if (typeof data?.message === "string") return data.message;
  } catch {
    // ignore
  }
  return `请求失败（HTTP ${resp.status}）`;
}

export async function createDemoProject(
  preset: "saas_landing" | "ecommerce_brand" | "minimal_portfolio"
): Promise<ProjectState> {
  const resp = await fetch(`/api/projects/demo/${encodeURIComponent(preset)}`, {
    method: "POST",
  });
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function createProject(params: {
  title: string;
  client_name: string;
  preset: "saas_landing" | "ecommerce_brand" | "minimal_portfolio";
}): Promise<ProjectState> {
  const resp = await fetch("/api/projects", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function fetchProject(projectId: string): Promise<ProjectState> {
  const resp = await fetch(`/api/projects/${encodeURIComponent(projectId)}`);
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function updateSlotRules(
  projectId: string,
  slots: SlotRule[]
): Promise<ProjectState> {
  const resp = await fetch(`/api/projects/${encodeURIComponent(projectId)}/slots`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ slots }),
  });
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function submitSlotImage(
  projectId: string,
  slotId: string,
  file: File,
  accessCode?: string
): Promise<ProjectState> {
  const form = new FormData();
  form.append("file", file);
  if (accessCode) form.append("access_code", accessCode);

  const resp = await fetch(
    `/api/projects/${encodeURIComponent(projectId)}/slots/${encodeURIComponent(slotId)}/image`,
    { method: "POST", body: form }
  );
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function submitSlotCopy(
  projectId: string,
  slotId: string,
  text: string,
  accessCode?: string
): Promise<ProjectState> {
  const resp = await fetch(
    `/api/projects/${encodeURIComponent(projectId)}/slots/${encodeURIComponent(slotId)}/copy`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, access_code: accessCode }),
    }
  );
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function submitDemoFix(
  projectId: string,
  slotId: string
): Promise<ProjectState> {
  const resp = await fetch(
    `/api/projects/${encodeURIComponent(projectId)}/slots/${encodeURIComponent(slotId)}/demo-fix`,
    { method: "POST" }
  );
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}

export async function requestProjectPack(params: {
  projectId: string;
  planType: "project_pack" | "studio_pass";
  paymentProof?: string | null;
}): Promise<PackResult> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (params.paymentProof) {
    headers["X-Payment-Proof"] = params.paymentProof;
  }

  const resp = await fetch("/api/v1/machine/pack", {
    method: "POST",
    headers,
    body: JSON.stringify({
      project_id: params.projectId,
      plan_type: params.planType,
    }),
  });
  if (resp.status === 402) {
    return { kind: "402", payload: await resp.json() };
  }
  if (!resp.ok) throw new Error(await parseError(resp));
  return { kind: "200", payload: await resp.json() };
}

export async function sandboxConfirmOrder(orderNo: string): Promise<{
  payment_proof: string;
}> {
  const resp = await fetch(
    `/api/payments/orders/${encodeURIComponent(orderNo)}/sandbox-confirm`,
    { method: "POST" }
  );
  if (!resp.ok) throw new Error(await parseError(resp));
  return resp.json();
}
