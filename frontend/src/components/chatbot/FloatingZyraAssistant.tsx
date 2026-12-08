import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Bot, Minus, X } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { ZyraChatPanel } from "@/components/chatbot/ZyraChatPanel";
import { BrandLogo } from "@/components/common/BrandLogo";

export const FloatingZyraAssistant: React.FC = () => {
  const { isAuthenticated, t } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end gap-3">
      {open && (
        <div className="w-[360px] sm:w-[400px] h-[540px] max-h-[80vh] rounded-3xl shadow-2xl border border-[#CBE7E1] dark:border-[#1B423F] bg-white dark:bg-[#0C2220] overflow-hidden flex flex-col">
          {/* Ask Zyra Deep Teal Header (Matching Reference Images 3 & 4) */}
          <div
            className="px-4 py-3 text-white flex items-center justify-between"
            style={{ background: "linear-gradient(125deg, #094D48 0%, #0D7A72 65%, #14B8A6 100%)" }}
          >
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-full bg-white/15 border border-white/25 flex items-center justify-center">
                <Bot className="w-4 h-4 text-[#CCFBF1]" />
              </div>
              <div className="leading-tight">
                <p className="text-sm font-bold">{t("ask_zyra_header")}</p>
                <p className="text-[10.5px] text-[#CCFBF1] flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block" />
                  {t("ask_zyra_online")}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Minimize Ask Zyra"
                className="p-1.5 rounded-lg hover:bg-white/15"
              >
                <Minus className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close Ask Zyra"
                className="p-1.5 rounded-lg hover:bg-white/15"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {isAuthenticated ? (
            <div className="flex-1 min-h-0">
              <ZyraChatPanel compact />
            </div>
          ) : (
            <div className="p-6 flex-1 flex flex-col justify-center items-center text-center space-y-4">
              <BrandLogo variant="auto" size="md" showTagline />
              <p className="text-sm font-bold">Hi! Welcome to ZYRA AI</p>
              <p className="text-xs text-[#5B7083] dark:text-[#99F6E4]/80 leading-relaxed">
                Sign in to ask Zyra questions via text or voice about your uploaded workshop feedback, comparisons, charts, PDF reports, and troubleshooting.
              </p>
              <div className="flex gap-2.5">
                <Link
                  to="/login"
                  onClick={() => setOpen(false)}
                  className="px-4 py-2 rounded-full bg-electric-gradient text-white text-xs font-semibold"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  onClick={() => setOpen(false)}
                  className="px-4 py-2 rounded-full border border-[#CBE7E1] dark:border-[#1B423F] text-xs font-semibold"
                >
                  Get Started
                </Link>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Floating Circular Ask Zyra Launcher */}
      <button
        type="button"
        onClick={() => setOpen((p) => !p)}
        aria-label="Open Ask Zyra AI Assistant"
        className="h-14 px-4 rounded-full bg-electric-gradient text-white shadow-2xl shadow-teal-700/35 border-2 border-white/60 flex items-center gap-2 hover:scale-105 transition"
      >
        <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center">
          <Bot className="w-5 h-5" />
        </div>
        <span className="text-xs font-bold tracking-wide">{t("ask_zyra_header")}</span>
      </button>
    </div>
  );
};
