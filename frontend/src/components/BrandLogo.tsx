import { useId } from "react";

interface BrandLogoProps {
  compact?: boolean;
}

export function BrandLogo({ compact = false }: BrandLogoProps) {
  const uid = useId().replace(/:/g, "");
  const bgId = `sg-bg-${uid}`;
  const accId = `sg-acc-${uid}`;

  return (
    <span className="brand-lockup">
      <svg
        width={compact ? 34 : 40}
        height={compact ? 34 : 40}
        viewBox="0 0 40 40"
        fill="none"
        aria-hidden="true"
        className="brand-mark"
      >
        <defs>
          <linearGradient id={bgId} x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#090f17" />
            <stop offset="100%" stopColor="#115e59" />
          </linearGradient>
          <linearGradient id={accId} x1="8" y1="8" x2="34" y2="34" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#2dd4bf" />
            <stop offset="100%" stopColor="#10b981" />
          </linearGradient>
        </defs>
        <rect
          x="1.5"
          y="1.5"
          width="37"
          height="37"
          rx="10"
          fill={`url(#${bgId})`}
          stroke={`url(#${accId})`}
          strokeWidth="1.5"
        />
        <path
          d="M11 16V11h5M24 11h5v5M29 24v5h-5M16 29h-5v-5"
          stroke="#5eead4"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <rect
          x="14"
          y="14"
          width="12"
          height="12"
          rx="2.5"
          fill="#f8fafc"
          fillOpacity="0.14"
          stroke="#99f6e4"
          strokeWidth="1.2"
        />
        <path
          d="M16.5 20.2l2.3 2.3 4.8-5"
          stroke="#2dd4bf"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span className="brand-words">
        <span className="brand-zh">收料门</span>
        <span className="brand-sep" aria-hidden="true" />
        <span className="brand-en">SpecGate</span>
      </span>
    </span>
  );
}
