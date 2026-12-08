import React from "react";
import { Bot } from "lucide-react";
import { ZyraChatPanel } from "@/components/chatbot/ZyraChatPanel";

export const AssistantPage: React.FC = () => {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-extrabold flex items-center gap-2">
          <Bot className="w-6 h-6 text-[#0D9488]" /> Zyra AI Assistant
        </h1>
        <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
          Unified text and voice assistant for ZYRA navigation, uploads, comparisons, PDF reports, and grounded feedback insights.
        </p>
      </div>

      <div className="dashboard-card h-[600px] overflow-hidden">
        <ZyraChatPanel />
      </div>
    </div>
  );
};
