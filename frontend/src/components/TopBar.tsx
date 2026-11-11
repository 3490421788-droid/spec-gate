import { BrandLogo } from "./BrandLogo";

interface TopBarProps {
  isLanding: boolean;
  loading?: boolean;
  onReset: () => void;
  onQuickDemo?: () => void;
}

export function TopBar({
  isLanding,
  loading = false,
  onReset,
  onQuickDemo,
}: TopBarProps) {
  return (
    <header className={`topbar ${isLanding ? "topbar-dark" : "topbar-light"}`}>
      <div className="container topbar-inner">
        <button
          type="button"
          className="brand-button"
          onClick={onReset}
          aria-label="返回收料门 SpecGate 首页"
        >
          <BrandLogo compact={!isLanding} />
        </button>

        <nav aria-label="主导航" className="topbar-actions">
          {isLanding && (
            <div className="nav-links">
              <a href="#gate-contrast" className="nav-anchor">为什么选收料门</a>
              <a href="#create-portal" className="nav-anchor">创建验收门户</a>
              <a href="#specgate-pricing" className="nav-anchor">定价与交付</a>
            </div>
          )}
          <span className="track-pill">D09 · 建站收料门 | 402 就绪</span>
          {isLanding && onQuickDemo ? (
            <button
              type="button"
              className="btn-nav-cta"
              disabled={loading}
              onClick={onQuickDemo}
            >
              {loading ? "正在加载..." : "15 秒体验 SaaS 门户"}
            </button>
          ) : (
            <button type="button" className="btn-secondary" onClick={onReset}>
              返回首页 / 新建门户
            </button>
          )}
        </nav>
      </div>
    </header>
  );
}
