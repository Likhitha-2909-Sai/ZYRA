import React from "react";
import { AlertTriangle } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";

export const ConfigAlert: React.FC = () => {
  const { health } = useAuth();
  if (!health || health.llm_configured) return null;

  return (
    <div className="rounded-2xl border border-amber-400/40 bg-amber-50/90 dark:bg-amber-950/30 px-4 py-3 flex items-start gap-3 text-amber-900 dark:text-amber-200 mb-6">
      <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
      <div className="text-xs sm:text-sm leading-relaxed">
        <span className="font-semibold">LLM API Key Required for AI Analysis:</span>{" "}
        The backend is running in configuration-pending mode because <code className="px-1.5 py-0.5 rounded bg-amber-200/60 dark:bg-amber-900/50 font-mono">LLM_API_KEY</code> is not set in{" "}
        <code className="px-1.5 py-0.5 rounded bg-amber-200/60 dark:bg-amber-900/50 font-mono">backend/.env</code>.
        File uploads, preprocessing, language detection, and history work now; add your Grok (or OpenAI-compatible) API key and restart the backend to execute AI sentiment, theme extraction, comparison summaries, and chatbot queries.
      </div>
    </div>
  );
};
