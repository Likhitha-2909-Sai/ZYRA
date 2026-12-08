import React from "react";

interface Props {
  variant?: "light" | "dark" | "auto";
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
}

const SIZE_MAP = {
  sm: { box: "w-8 h-8", text: "text-base", tag: "text-[10px]" },
  md: { box: "w-10 h-10", text: "text-xl", tag: "text-[10.5px]" },
  lg: { box: "w-12 h-12", text: "text-2xl", tag: "text-xs" },
};

export const BrandLogo: React.FC<Props> = ({
  variant = "light",
  size = "md",
  showTagline = true,
}) => {
  const s = SIZE_MAP[size];
  const textColor =
    variant === "dark"
      ? "text-[#0F172A]"
      : variant === "auto"
      ? "text-[#0F172A] dark:text-white"
      : "text-white";

  const subColor =
    variant === "dark"
      ? "text-[#475569]"
      : variant === "auto"
      ? "text-[#475569] dark:text-[#99F6E4]/80"
      : "text-[#CCFBF1]/85";

  return (
    <div className="inline-flex items-center gap-2.5 select-none shrink-0">
      <div className={`${s.box} shrink-0 drop-shadow-sm`}>
        <svg viewBox="0 0 64 64" className="w-full h-full" fill="none" aria-hidden="true">
          <defs>
            <linearGradient id="zyraLogoStroke" x1="8" y1="8" x2="56" y2="56" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#0F766E" />
              <stop offset="55%" stopColor="#14B8A6" />
              <stop offset="100%" stopColor="#2DD4BF" />
            </linearGradient>
          </defs>
          <path
            d="M32 8C17.64 8 6 18.04 6 30.4C6 36.7 9.02 42.38 13.9 46.44L11.2 56L21.9 51.3C25.06 52.27 28.46 52.8 32 52.8C46.36 52.8 58 42.76 58 30.4C58 18.04 46.36 8 32 8Z"
            fill="#FFFFFF"
            stroke="url(#zyraLogoStroke)"
            strokeWidth="4.5"
            strokeLinejoin="round"
          />
          <rect x="19" y="29" width="4.5" height="12" rx="2.2" fill="#0F766E" />
          <rect x="26.5" y="23" width="4.5" height="18" rx="2.2" fill="#0D9488" />
          <rect x="34" y="19" width="4.5" height="22" rx="2.2" fill="#14B8A6" />
          <rect x="41.5" y="25" width="4.5" height="16" rx="2.2" fill="#2DD4BF" />
        </svg>
      </div>
      <div className="leading-none">
        <span className={`font-display font-extrabold tracking-tight ${s.text} ${textColor}`}>
          ZYRA
        </span>
        {showTagline && (
          <p className={`${s.tag} font-medium ${subColor} mt-0.5 whitespace-nowrap`}>
            Your Response Analytics
          </p>
        )}
      </div>
    </div>
  );
};
