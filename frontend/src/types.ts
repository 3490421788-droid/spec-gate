export type SlotKind = "image" | "copy";
export type SlotStatus = "missing" | "rejected" | "passed";

export interface SlotRule {
  slot_id: string;
  section_folder: string;
  section_label: string;
  title: string;
  canonical_name: string;
  kind: SlotKind;
  required: boolean;
  description: string;
  allowed_formats: string[];
  min_width: number | null;
  min_height: number | null;
  target_ratio: number | null;
  ratio_label: string | null;
  ratio_tolerance: number;
  max_size_kb: number;
  min_chars: number;
  max_chars: number;
}

export interface SlotSubmission {
  slot_id: string;
  status: SlotStatus;
  submitted_at: string | null;
  original_filename: string | null;
  actual_format: string | null;
  width: number | null;
  height: number | null;
  size_bytes: number | null;
  sha256: string | null;
  copy_text: string | null;
  char_count: number | null;
  issues: string[];
  warnings: string[];
}

export interface RejectionLogEntry {
  timestamp: string;
  slot_id: string;
  slot_title: string;
  submitted_name: string;
  reasons: string[];
}

export interface ProjectSummary {
  total_slots: number;
  required_slots: number;
  passed_slots: number;
  passed_required: number;
  rejected_slots: number;
  missing_slots: number;
  readiness_percent: number;
  balanced: boolean;
}

export interface ProjectState {
  project_id: string;
  title: string;
  client_name: string;
  template_type: string;
  access_code: string;
  created_at: string;
  spec_hash: string;
  slots: SlotRule[];
  submissions: Record<string, SlotSubmission>;
  rejection_history: RejectionLogEntry[];
  summary: ProjectSummary;
  is_unlocked: boolean;
  unlocked_order_no: string | null;
  unlocked_plan: string | null;
  price_project_pack_fen: number;
  price_studio_pass_fen: number;
}

export interface Pay402Payload {
  code: string;
  message: string;
  order_no: string;
  project_id: string;
  spec_hash: string;
  plan_type: string;
  amount_fen: number;
  amount_yuan: string;
  currency: string;
  provider: string;
  short_code: string;
  payment_short_link: string;
  cashier_url: string;
  payment_needed_header: string;
  expires_at: string;
}

export interface CheckoutFulfillPayload {
  status: "fulfilled";
  order_no: string;
  project_id: string;
  spec_hash: string;
  plan_type: string;
  payment_proof: string | null;
  download_url: string;
}

export type PackResult =
  | { kind: "402"; payload: Pay402Payload }
  | { kind: "200"; payload: CheckoutFulfillPayload };
