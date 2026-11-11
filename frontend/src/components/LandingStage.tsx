import { FormEvent, useState } from "react";

interface LandingStageProps {
  loading: boolean;
  onStartDemo: (preset: "saas_landing" | "ecommerce_brand" | "minimal_portfolio") => Promise<void>;
  onCreateProject: (params: {
    title: string;
    client_name: string;
    preset: "saas_landing" | "ecommerce_brand" | "minimal_portfolio";
  }) => Promise<void>;
}

const GATE_SIM_CASES = [
  {
    id: "hero",
    label: "Hero 横图传成竖图",
    slot: "首屏主视觉横幅图（要求 16:9 · ≥1600×900）",
    badFile: "微信截图_竖屏主图.png（600×900 · 比例 0.67）",
    badReasons: [
      "宽度仅 600px，低于最低要求 1600px（易造成高清屏模糊）",
      "宽高比 0.67 偏离要求 16:9 横图 超过 ±12% 容差",
    ],
    goodFile: "hero-banner.png（1920×1080 · PNG · 48 KB）",
  },
  {
    id: "svg",
    label: "SVG Logo 含恶意脚本",
    slot: "导航栏品牌矢量 Logo（仅安全 SVG / PNG）",
    badFile: "unsafe_logo.svg（内含 <script> 标签）",
    badReasons: [
      "SVG 内含可执行脚本、事件属性或外部实体声明，存在 XSS 风险，已安全拦截",
    ],
    goodFile: "brand-logo.svg（viewBox 300×100 · 安全洁净）",
  },
  {
    id: "copy",
    label: "主标题超字数 / TBD",
    slot: "首屏主标题文案（要求 6～24 字）",
    badFile: "“我们致力于打造全球领先的企业级全链路智能自动化...”（39 字）",
    badReasons: [
      "有效字数 39 超出上限 24 字（将撑破页面布局）",
    ],
    goodFile: "“10分钟搞定企业级智能数据分析”（14 字 · 通过）",
  },
];

export function LandingStage({
  loading,
  onStartDemo,
  onCreateProject,
}: LandingStageProps) {
  const [simIdx, setSimIdx] = useState(0);
  const [simFixed, setSimFixed] = useState(false);

  const [title, setTitle] = useState("");
  const [clientName, setClientName] = useState("");
  const [preset, setPreset] = useState<
    "saas_landing" | "ecommerce_brand" | "minimal_portfolio"
  >("saas_landing");
  const [formErr, setFormErr] = useState<string | null>(null);

  const activeCase = GATE_SIM_CASES[simIdx];

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !clientName.trim()) {
      setFormErr("请填写项目名称与委托客户名称");
      return;
    }
    setFormErr(null);
    await onCreateProject({
      title: title.trim(),
      client_name: clientName.trim(),
      preset,
    });
  };

  return (
    <div className="landing-page">
      <section className="hero-section">
        <div className="hero-glow" aria-hidden="true" />
        <div className="container hero-layout">
          <div className="hero-left">
            <div className="hero-badges">
              <span className="pill-spotlight">D09 · 建站收料硬门禁</span>
              <span className="pill-outline">告别微信群发糊图 5 轮返工</span>
            </div>

            <h1>
              客户传来的糊图、竖图与超长文案
              <span className="hero-gradient-text">
                在门口当场拦截，只收齐合格工程包
              </span>
            </h1>

            <p className="hero-lead">
              建站师设定每个页面区块的像素、宽高比、格式魔数与字数红线，生成带口令的客户交料入口。
              <strong>不合格根本交不上来</strong>，收齐后一键导出按区块目录归档、可直接丢进代码的干净素材包。
            </p>

            <div className="hero-cta-row">
              <button
                type="button"
                className="btn-hero-primary"
                disabled={loading}
                onClick={() => onStartDemo("saas_landing")}
              >
                {loading ? "正在加载验收门户..." : "⚡ 15 秒体验 SaaS 官网验收门户"}
              </button>
              <a href="#create-portal" className="btn-hero-secondary">
                新建建站验收单 →
              </a>
            </div>

            <dl className="hero-trust-strip">
              <div>
                <dt>魔数防伪装校验</dt>
                <dd>txt 改名 .png 当场识破</dd>
              </div>
              <div>
                <dt>SVG XSS 安全拦截</dt>
                <dd>扫描 script 与实体注入</dd>
              </div>
              <div>
                <dt>双视角实时协同</dt>
                <dd>建站控制台 ⇄ 客户入口</dd>
              </div>
            </dl>
          </div>

          <aside className="gate-sim-card" aria-label="规格拦截模拟器">
            <div className="sim-header">
              <span>实时规格门禁拦截演示</span>
              <div className="sim-tabs" role="tablist">
                {GATE_SIM_CASES.map((c, idx) => (
                  <button
                    key={c.id}
                    type="button"
                    role="tab"
                    aria-selected={simIdx === idx}
                    className={`sim-tab ${simIdx === idx ? "is-active" : ""}`}
                    onClick={() => {
                      setSimIdx(idx);
                      setSimFixed(false);
                    }}
                  >
                    {c.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="sim-slot-meta">
              <strong>{activeCase.slot}</strong>
            </div>

            {!simFixed ? (
              <div className="sim-result sim-rejected">
                <div className="sim-badge-row">
                  <span className="sim-status status-bad">✕ 已在门禁当场拒收</span>
                  <code>{activeCase.badFile}</code>
                </div>
                <ul>
                  {activeCase.badReasons.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="sim-result sim-passed">
                <div className="sim-badge-row">
                  <span className="sim-status status-ok">✓ 校验通过 · 已按区块重命名归档</span>
                  <code>{activeCase.goodFile}</code>
                </div>
                <p>已计算 SHA-256 去重指纹并放入标准目录，齐套率实时 +1。</p>
              </div>
            )}

            <div className="sim-actions">
              <button
                type="button"
                className="btn-sim-toggle"
                onClick={() => setSimFixed((v) => !v)}
              >
                {simFixed ? "↺ 还原违规拦截状态" : "模拟客户重传合规素材 →"}
              </button>
              <button
                type="button"
                className="btn-sim-launch"
                disabled={loading}
                onClick={() => onStartDemo("saas_landing")}
              >
                进入完整双视角工作台
              </button>
            </div>
          </aside>
        </div>
      </section>

      <section id="gate-contrast" className="container section-block" aria-labelledby="sg-contrast-h">
        <div className="section-center-head">
          <span className="section-eyebrow">为什么 Google Drive 和普通表单不够用？</span>
          <h2 id="sg-contrast-h">文件夹只能“堆文件”，收料门帮你“收对文件”</h2>
        </div>

        <div className="contrast-grid">
          <article className="contrast-card">
            <h3>微信群 / 共享网盘</h3>
            <p className="contrast-verdict verdict-bad">返工率极高</p>
            <ul>
              <li>微信自动压缩图片清晰度，下载后才发现只有 400px 宽</li>
              <li>客户把文件命名为 <code>最终版222.jpg</code>，建站师逐个重命名</li>
              <li>到底还缺哪几张图，靠群聊天记录翻半天</li>
            </ul>
          </article>

          <article className="contrast-card">
            <h3>普通问卷表单 / 邮件</h3>
            <p className="contrast-verdict verdict-warn">只收不管校</p>
            <ul>
              <li>只限制文件大小，不校验 16:9 宽高比与最低分辨率</li>
              <li>无法识破把 <code>.psd</code> 或文本硬改后缀成 <code>.png</code> 的文件</li>
              <li>客户反复补发新版本，无法区分哪份是最终合格版</li>
            </ul>
          </article>

          <article className="contrast-card contrast-card-featured">
            <h3>收料门 · SpecGate</h3>
            <p className="contrast-verdict verdict-good">入口硬校验 + 一键工程包</p>
            <ul>
              <li>按页面区块锁死像素、宽高比容差、魔数格式、SVG XSS 与字数</li>
              <li>带访问口令保护客户素材隐私，建站端与客户端视角随时切换</li>
              <li>付费直接导出标准英文命名目录 ZIP + JSON 文案清单 + 拒收记录</li>
            </ul>
          </article>
        </div>
      </section>

      <section id="create-portal" className="container section-block" aria-labelledby="create-h">
        <div className="studio-shell">
          <div className="studio-header">
            <div>
              <span className="section-eyebrow">30 秒发给客户的专属交料链接</span>
              <h2 id="create-h">新建一个建站客户素材验收门户</h2>
            </div>
            <div className="studio-demo-shortcuts">
              <span>或快速载入预置演示：</span>
              <button
                type="button"
                className="shortcut-pill"
                disabled={loading}
                onClick={() => onStartDemo("saas_landing")}
              >
                SaaS 官网（6 区块）
              </button>
              <button
                type="button"
                className="shortcut-pill"
                disabled={loading}
                onClick={() => onStartDemo("ecommerce_brand")}
              >
                电商独立站（4 区块）
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="create-form" noValidate>
            <div className="create-grid">
              <div className="field-group">
                <label htmlFor="proj-title">
                  建站项目名称 <span aria-hidden="true">*</span>
                </label>
                <input
                  id="proj-title"
                  type="text"
                  required
                  placeholder="例如：星海科技官网 2.0 改版项目"
                  value={title}
                  onChange={(e) => {
                    setTitle(e.target.value);
                    setFormErr(null);
                  }}
                />
              </div>

              <div className="field-group">
                <label htmlFor="client-name">
                  委托客户 / 品牌名称 <span aria-hidden="true">*</span>
                </label>
                <input
                  id="client-name"
                  type="text"
                  required
                  placeholder="例如：星海智能科技有限公司"
                  value={clientName}
                  onChange={(e) => {
                    setClientName(e.target.value);
                    setFormErr(null);
                  }}
                />
              </div>
            </div>

            <fieldset className="policy-fieldset">
              <legend>选择页面区块规格模板（创建后可自由增改参数）</legend>
              <div className="radio-row">
                <label className="radio-option">
                  <input
                    type="radio"
                    name="preset_type"
                    value="saas_landing"
                    checked={preset === "saas_landing"}
                    onChange={() => setPreset("saas_landing")}
                  />
                  <span>SaaS 产品落地页（Hero 16:9 + SVG Logo + 功能图 + OG + 文案，6 项）</span>
                </label>
                <label className="radio-option">
                  <input
                    type="radio"
                    name="preset_type"
                    value="ecommerce_brand"
                    checked={preset === "ecommerce_brand"}
                    onChange={() => setPreset("ecommerce_brand")}
                  />
                  <span>品牌电商独立站（PC 超宽屏 + H5 竖图 + Slogan + 故事，4 项）</span>
                </label>
                <label className="radio-option">
                  <input
                    type="radio"
                    name="preset_type"
                    value="minimal_portfolio"
                    checked={preset === "minimal_portfolio"}
                    onChange={() => setPreset("minimal_portfolio")}
                  />
                  <span>个人工作室/作品集（1:1 头像 + 定位标语，2 项）</span>
                </label>
              </div>
            </fieldset>

            {formErr && (
              <div className="alert-error" role="alert">
                {formErr}
              </div>
            )}

            <div className="studio-submit-row">
              <span className="privacy-note">
                创建后自动生成 6 位客户访问口令 · 客户交料实时拦截与建站端审核完全免费
              </span>
              <button type="submit" className="btn-primary btn-large" disabled={loading}>
                {loading ? "正在生成交料门户..." : "创建门户并进入工作台 →"}
              </button>
            </div>
          </form>
        </div>
      </section>

      <section id="specgate-pricing" className="container section-block" aria-labelledby="sg-price-h">
        <div className="section-center-head">
          <span className="section-eyebrow">免费收齐与拦截，按需解锁整洁工程目录包</span>
          <h2 id="sg-price-h">透明定价与 4 件套工程交付包</h2>
        </div>

        <div className="pricing-grid">
          <article className="tier-card">
            <span className="tier-tag">免费门禁层</span>
            <h3>客户交料与实时硬校验</h3>
            <div className="tier-price">¥ 0</div>
            <ul>
              <li>无限次客户上传图片与文案硬规则校验</li>
              <li>自动拦截糊图、竖横错位、伪装格式与 SVG 脚本</li>
              <li>实时展示齐套率进度与仍缺项明细</li>
            </ul>
            <button
              type="button"
              className="btn-secondary tier-btn"
              disabled={loading}
              onClick={() => onStartDemo("saas_landing")}
            >
              立即免费体验
            </button>
          </article>

          <article className="tier-card tier-card-popular">
            <span className="tier-tag tag-popular">按单项目解锁 · 最受欢迎</span>
            <h3>单项目工程素材归档包</h3>
            <div className="tier-price">¥ 19.90 <span>/ 项目</span></div>
            <ul>
              <li>导出按区块分目录并自动重命名的干净素材 ZIP</li>
              <li>附带前端开发可直接读取的 <code>00_项目文案与区块清单.json</code></li>
              <li>附带 <code>00_历史拒收拦截记录.xlsx</code>（留存返工证据）</li>
            </ul>
            <a href="#create-portal" className="btn-primary tier-btn">
              创建我的项目门户
            </a>
          </article>

          <article className="tier-card">
            <span className="tier-tag">建站工作室 / 高频外包</span>
            <h3>工作室不限次重检通行证</h3>
            <div className="tier-price">¥ 49.90 <span>/ 项目全周期</span></div>
            <ul>
              <li>客户中途改需求调整规格参数后，无限次免费重新打包下载</li>
              <li>支持 HTTP 402 Machine Pay 接口供自动化建站管线拉取</li>
              <li>含完整 SHA-256 验收报告与重复图片去重告警</li>
            </ul>
            <button
              type="button"
              className="btn-secondary tier-btn"
              disabled={loading}
              onClick={() => onStartDemo("ecommerce_brand")}
            >
              体验电商独立站样本
            </button>
          </article>
        </div>
      </section>
    </div>
  );
}
