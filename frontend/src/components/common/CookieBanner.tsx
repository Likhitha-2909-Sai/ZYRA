import React, { useState } from "react";
import { Cookie, X } from "lucide-react";
import { getCookie, setCookie } from "@/utils/cookies";

const CONSENT_COOKIE = "zyra_cookie_consent";

export const CookieBanner: React.FC = () => {
  const [visible, setVisible] = useState<boolean>(() => !getCookie(CONSENT_COOKIE));

  if (!visible) return null;

  const accept = (mode: "all" | "essential") => {
    setCookie(CONSENT_COOKIE, mode, 180);
    setVisible(false);
  };

  return (
    <div className="fixed bottom-4 left-4 right-4 sm:right-auto sm:max-w-md z-50 rounded-2xl bg-white/95 dark:bg-[#0C2220]/95 backdrop-blur-md border border-[#CBE7E1] dark:border-[#1B423F] shadow-xl p-4 flex flex-col gap-3">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-bold text-[#094D48] dark:text-[#5EEAD4]">
          <Cookie className="w-4 h-4 text-[#0D9488]" />
          <span>ZYRA Session &amp; Preference Cookies</span>
        </div>
        <button
          type="button"
          onClick={() => accept("essential")}
          aria-label="Dismiss cookie notice"
          className="text-[#5B7083] hover:text-[#0F172A] dark:hover:text-white"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
      <p className="text-[11px] leading-relaxed text-[#5B7083] dark:text-[#CCFBF1]/80">
        ZYRA uses secure HTTP session cookies (<code className="font-mono">zyra_session</code>) to keep you signed in across tabs and restarts, plus language &amp; theme cookies (<code className="font-mono">zyra_lang</code>, <code className="font-mono">zyra_theme</code>).
      </p>
      <div className="flex items-center gap-2 justify-end">
        <button
          type="button"
          onClick={() => accept("essential")}
          className="px-3 py-1.5 rounded-lg border border-[#D4EDE8] dark:border-[#1B423F] text-[11px] font-semibold text-[#5B7083] hover:text-[#0F172A] dark:text-[#CCFBF1]"
        >
          Essential Only
        </button>
        <button
          type="button"
          onClick={() => accept("all")}
          className="px-3.5 py-1.5 rounded-lg bg-electric-gradient text-white text-[11px] font-semibold shadow-sm"
        >
          Accept Cookies
        </button>
      </div>
    </div>
  );
};
