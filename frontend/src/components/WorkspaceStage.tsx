import { useState } from "react";
import type { ProjectState, SlotRule } from "../types";

interface WorkspaceStageProps {
  project: ProjectState;
  busySlotId: string | null;
  savingRules: boolean;
  exporting: boolean;
  onUploadImage: (slotId: string, file: File, accessCode: string) => Promise<void>;
  onSubmitCopy: (slotId: string, text: string, accessCode: string) => Promise<void>;
  onDemoFix: (slotId: string) => Promise<void>;
  onSaveRules: (slots: SlotRule[]) => Promise<void>;
  onTriggerExport: (planType: "project_pack" | "studio_pass") => Promise<void>;
}

export function WorkspaceStage({
  project,
  busySlotId,
  savingRules,
  exporting,
  onUploadImage,
  onSubmitCopy,
  onDemoFix,
  onSaveRules,
  onTriggerExport,
}: WorkspaceStageProps) {
  const [roleView, setRoleView] = useState<"client" | "designer">("client");
  const [accessCode, setAccessCode] = useState(project.access_code);
  const [copyDrafts, setCopyDrafts] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    for (const s of project.slots) {
      init[s.slot_id] = project.submissions[s.slot_id]?.copy_text || "";
    }
    return init;
  });
  const [editableSlots, setEditableSlots] = useState<SlotRule[]>(project.slots);
  const [planType, setPlanType] = useState<"project_pack" | "studio_pass">("project_pack");

  const { summary } = project;
  const packYuan = (project.price_project_pack_fen / 100).toFixed(2);
  const passYuan = (project.price_studio_pass_fen / 100).toFixed(2);

  const handleRuleFieldChange = (
    slotId: string,
    field: "min_width" | "min_height" | "max_chars" | "required",
    val: number | boolean
  ) => {
    setEditableSlots((prev) =>
      prev.map((s) => (s.slot_id === slotId ? { ...s, [field]: val } : s))
    );
  };

  return (
    <div className="container workspace-stack">
      <section className="card-surface project-header-card" aria-labelledby="ws-proj-title">
        <div className="proj-top-row">
          <div>
            <span className="section-eyebrow">
              客户：{project.client_name} · 门户编号：<code>{project.project_id}</code> · 规格指纹：
              <code>{project.spec_hash}</code>
            </span>
            <h1 id="ws-proj-title" className="stage-h1">{project.title}</h1>
          </div>

          <div className="role-switcher" role="tablist" aria-label="切换视角">
            <button
              type="button"
              role="tab"
              aria-selected={roleView === "client"}
              className={`role-tab ${roleView === "client" ? "is-active" : ""}`}
              onClick={() => setRoleView("client")}
            >
              📤 客户交料门户视角
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={roleView === "designer"}
              className={`role-tab ${roleView === "designer" ? "is-active" : ""}`}
              onClick={() => setRoleView("designer")}
            >
              🛠️ 建站师控制台 &amp; 交付导出
            </button>
          </div>
        </div>

        <div className="readiness-bar-wrap">
          <div className="readiness-labels">
            <span>
              必交区块齐套率：<strong>{summary.passed_required} / {summary.required_slots}</strong>（{summary.readiness_percent}%）
            </span>
            <span>
              守恒核对：{summary.total_slots} 总区块 = {summary.passed_slots} 合格 +{" "}
              {summary.rejected_slots} 被拒收 + {summary.missing_slots} 待提交
            </span>
          </div>
          <div className="progress-track" aria-hidden="true">
            <div
              className="progress-fill"
              style={{ width: `${summary.readiness_percent}%` }}
            />
          </div>
        </div>
      </section>

      {roleView === "client" ? (
        <section className="workspace-stack" aria-labelledby="client-portal-h">
          <div className="card-surface access-bar">
            <div>
              <h2 id="client-portal-h">客户交料入口（所有素材必须当场通过规格校验）</h2>
              <p>
                发给客户专用交料口令：<code>{project.access_code}</code>（当前已为您自动填入以便快速体验）
              </p>
            </div>
            <div className="access-input-wrap">
              <label htmlFor="client-access-code">交料访问口令</label>
              <input
                id="client-access-code"
                type="text"
                value={accessCode}
                onChange={(e) => setAccessCode(e.target.value.toUpperCase())}
                maxLength={12}
              />
            </div>
          </div>

          <div className="slot-cards-grid">
            {project.slots.map((slot) => {
              const sub = project.submissions[slot.slot_id] || {
                slot_id: slot.slot_id,
                status: "missing",
                issues: [],
                warnings: [],
              };
              const isBusy = busySlotId === slot.slot_id;
              const draftText = copyDrafts[slot.slot_id] ?? sub.copy_text ?? "";

              return (
                <article
                  key={slot.slot_id}
                  className={`slot-card status-${sub.status}`}
                >
                  <header className="slot-card-head">
                    <div>
                      <span className="slot-section-tag">
                        {slot.section_label} · {slot.required ? "必交项" : "选填项"}
                      </span>
                      <h3>{slot.title}</h3>
                    </div>
                    {sub.status === "passed" && <span className="status-badge badge-ok">✓ 验收通过</span>}
                    {sub.status === "rejected" && <span className="status-badge badge-err">✕ 已拦截待重传</span>}
                    {sub.status === "missing" && <span className="status-badge badge-warn">○ 等待提交</span>}
                  </header>

                  <p className="slot-desc">{slot.description}</p>

                  <div className="spec-chips">
                    {slot.kind === "image" ? (
                      <>
                        <span>格式：{slot.allowed_formats.map((f) => f.toUpperCase()).join("/")}</span>
                        {slot.min_width && slot.min_height && (
                          <span>最小像素：≥{slot.min_width}×{slot.min_height}</span>
                        )}
                        {slot.ratio_label && <span>比例：{slot.ratio_label}</span>}
                        <span>上限：≤{slot.max_size_kb} KB</span>
                      </>
                    ) : (
                      <>
                        <span>字数范围：{slot.min_chars}～{slot.max_chars} 字</span>
                        <span>禁止：TBD / 待定 / 测试占位词</span>
                      </>
                    )}
                  </div>

                  {sub.status === "rejected" && sub.issues.length > 0 && (
                    <div className="rejection-box" role="alert">
                      <strong>门禁拒收原因（提交：{sub.original_filename || "文案"}）：</strong>
                      <ul>
                        {sub.issues.map((issue) => (
                          <li key={issue}>{issue}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {sub.status === "passed" && (
                    <div className="passed-box">
                      {slot.kind === "image" ? (
                        <div className="passed-image-row">
                          <img
                            src={`/api/projects/${encodeURIComponent(project.project_id)}/slots/${encodeURIComponent(slot.slot_id)}/preview?v=${encodeURIComponent(sub.submitted_at || "")}`}
                            alt={`${slot.title} 已通过缩略图`}
                            className="slot-thumb"
                            width={120}
                            height={72}
                          />
                          <div className="passed-meta">
                            <strong>归档名：<code>{slot.canonical_name}.{sub.actual_format}</code></strong>
                            <span>
                              实测：{sub.width}×{sub.height} · {((sub.size_bytes || 0) / 1024).toFixed(1)} KB
                            </span>
                            <span>SHA-256：<code>{sub.sha256?.slice(0, 14)}…</code></span>
                          </div>
                        </div>
                      ) : (
                        <div className="passed-copy-box">
                          <strong>已锁定文案（{sub.char_count} 字）：</strong>
                          <p>{sub.copy_text}</p>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="slot-actions-area">
                    {slot.kind === "image" ? (
                      <div className="image-upload-controls">
                        <label className="btn-secondary upload-btn-label">
                          <input
                            type="file"
                            accept="image/*,.svg"
                            className="visually-hidden"
                            disabled={isBusy}
                            onChange={(e) => {
                              const f = e.target.files?.[0];
                              if (f) onUploadImage(slot.slot_id, f, accessCode);
                              e.target.value = "";
                            }}
                          />
                          {isBusy ? "校验中..." : "选择图片文件上传"}
                        </label>
                        <button
                          type="button"
                          className="btn-fix-demo"
                          disabled={isBusy}
                          onClick={() => onDemoFix(slot.slot_id)}
                        >
                          ⚡ 模拟客户传合规图
                        </button>
                        <a
                          href={`/api/projects/${encodeURIComponent(project.project_id)}/slots/${encodeURIComponent(slot.slot_id)}/sample-asset`}
                          className="sample-dl-link"
                          download
                        >
                          下载合规样图
                        </a>
                      </div>
                    ) : (
                      <div className="copy-upload-controls">
                        <label htmlFor={`copy-${slot.slot_id}`} className="visually-hidden">
                          输入 {slot.title} 文案
                        </label>
                        <textarea
                          id={`copy-${slot.slot_id}`}
                          rows={2}
                          value={draftText}
                          onChange={(e) =>
                            setCopyDrafts((prev) => ({
                              ...prev,
                              [slot.slot_id]: e.target.value,
                            }))
                          }
                          placeholder={`请输入 ${slot.min_chars}～${slot.max_chars} 字的正式文案...`}
                        />
                        <div className="copy-btn-row">
                          <span className="char-counter">
                            当前：{draftText.trim().length} / {slot.max_chars} 字
                          </span>
                          <div className="copy-btn-group">
                            <button
                              type="button"
                              className="btn-fix-demo"
                              disabled={isBusy}
                              onClick={() => onDemoFix(slot.slot_id)}
                            >
                              ⚡ 填入合规示范文案
                            </button>
                            <button
                              type="button"
                              className="btn-secondary"
                              disabled={isBusy}
                              onClick={() => onSubmitCopy(slot.slot_id, draftText, accessCode)}
                            >
                              {isBusy ? "校验中..." : "提交校验"}
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      ) : (
        <section className="workspace-stack" aria-labelledby="designer-console-h">
          <div className="card-surface">
            <div className="section-head">
              <div>
                <span className="section-eyebrow">建站师工程包交付</span>
                <h2 id="designer-console-h">导出按页面区块整理好的干净素材 ZIP</h2>
                <p>
                  当前有 <strong>{summary.passed_slots}</strong> 项已通过验收并自动规范重命名；
                  {summary.missing_slots + summary.rejected_slots > 0
                    ? ` 仍有 ${summary.missing_slots + summary.rejected_slots} 项未合格，将自动写入《00_规格验收与缺项报告.md》。`
                    : " 全部区块已齐套！"}
                </p>
              </div>
            </div>

            {project.is_unlocked ? (
              <div className="unlocked-banner" role="status">
                <div>
                  <strong>已解锁完整工程交付包 ✓</strong>
                  <p>
                    订单号：<code>{project.unlocked_order_no}</code> · 规格指纹：<code>{project.spec_hash}</code>
                  </p>
                </div>
                <a
                  href={`/api/projects/${encodeURIComponent(project.project_id)}/download`}
                  className="btn-primary btn-large"
                  download
                >
                  下载 4 件套工程归档 ZIP ↓
                </a>
              </div>
            ) : (
              <div className="paywall-box">
                <fieldset className="plan-fieldset">
                  <legend>选择解锁授权档位（触发支付宝 AI 付 / HTTP 402）</legend>
                  <div className="plan-grid">
                    <label className={`plan-card ${planType === "project_pack" ? "is-selected" : ""}`}>
                      <input
                        type="radio"
                        name="sg_plan"
                        value="project_pack"
                        checked={planType === "project_pack"}
                        onChange={() => setPlanType("project_pack")}
                      />
                      <div>
                        <strong>单项目工程素材归档包</strong>
                        <span className="plan-price">¥ {packYuan}</span>
                        <small>解锁当前规格版本的目录化 ZIP 与开发 JSON</small>
                      </div>
                    </label>
                    <label className={`plan-card ${planType === "studio_pass" ? "is-selected" : ""}`}>
                      <input
                        type="radio"
                        name="sg_plan"
                        value="studio_pass"
                        checked={planType === "studio_pass"}
                        onChange={() => setPlanType("studio_pass")}
                      />
                      <div>
                        <strong>工作室全周期重检通行证</strong>
                        <span className="plan-price">¥ {passYuan}</span>
                        <small>客户中途改规格后，不限次数重新导出最新工程包</small>
                      </div>
                    </label>
                  </div>
                </fieldset>
                <div className="form-actions">
                  <button
                    type="button"
                    className="btn-primary btn-large"
                    disabled={exporting}
                    onClick={() => onTriggerExport(planType)}
                  >
                    {exporting
                      ? "正在请求 /api/v1/machine/pack ..."
                      : `付费解锁工程 ZIP（¥${planType === "studio_pass" ? passYuan : packYuan}）`}
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="card-surface">
            <div className="section-head">
              <div>
                <h2>区块规格参数微调（建站师配置）</h2>
                <p>支持随时调整像素下限、文案最大字数或必交标记。</p>
              </div>
              <button
                type="button"
                className="btn-secondary"
                disabled={savingRules}
                onClick={() => onSaveRules(editableSlots)}
              >
                {savingRules ? "保存中..." : "保存区块规格修改"}
              </button>
            </div>

            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">区块名称</th>
                    <th scope="col">归档路径</th>
                    <th scope="col">硬性限制参数</th>
                    <th scope="col">必交</th>
                  </tr>
                </thead>
                <tbody>
                  {editableSlots.map((s) => (
                    <tr key={s.slot_id}>
                      <td>
                        <strong>{s.title}</strong>
                      </td>
                      <td>
                        <code>{s.section_folder}/{s.canonical_name}</code>
                      </td>
                      <td>
                        {s.kind === "image" ? (
                          <div className="inline-num-inputs">
                            <label>
                              最小宽(px)
                              <input
                                type="number"
                                min={100}
                                value={s.min_width || 0}
                                onChange={(e) =>
                                  handleRuleFieldChange(
                                    s.slot_id,
                                    "min_width",
                                    Number(e.target.value)
                                  )
                                }
                              />
                            </label>
                            <label>
                              最小高(px)
                              <input
                                type="number"
                                min={80}
                                value={s.min_height || 0}
                                onChange={(e) =>
                                  handleRuleFieldChange(
                                    s.slot_id,
                                    "min_height",
                                    Number(e.target.value)
                                  )
                                }
                              />
                            </label>
                          </div>
                        ) : (
                          <div className="inline-num-inputs">
                            <label>
                              最大字数
                              <input
                                type="number"
                                min={5}
                                max={1000}
                                value={s.max_chars}
                                onChange={(e) =>
                                  handleRuleFieldChange(
                                    s.slot_id,
                                    "max_chars",
                                    Number(e.target.value)
                                  )
                                }
                              />
                            </label>
                          </div>
                        )}
                      </td>
                      <td>
                        <input
                          type="checkbox"
                          checked={s.required}
                          aria-label={`${s.title} 必交`}
                          onChange={(e) =>
                            handleRuleFieldChange(
                              s.slot_id,
                              "required",
                              e.target.checked
                            )
                          }
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card-surface">
            <div className="section-head">
              <div>
                <h2>历史拦截拒收记录（防客户扯皮凭证）</h2>
                <p>共拦截 {project.rejection_history.length} 次不合格提交。</p>
              </div>
            </div>
            {project.rejection_history.length === 0 ? (
              <p className="empty-note">暂无拒收记录。</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">区块</th>
                      <th scope="col">客户提交内容</th>
                      <th scope="col">拦截原因</th>
                    </tr>
                  </thead>
                  <tbody>
                    {project.rejection_history.map((r, i) => (
                      <tr key={`${r.slot_id}-${i}`}>
                        <td>{r.slot_title}</td>
                        <td><code>{r.submitted_name}</code></td>
                        <td>{r.reasons.join("；")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
