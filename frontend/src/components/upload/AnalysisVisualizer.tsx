import React, { useEffect, useState } from "react";
import {
  Activity,
  Brain,
  CheckCircle2,
  ChevronRight,
  Cpu,
  FileSearch,
  Layers,
  Sparkles,
} from "lucide-react";

interface AnalysisVisualizerProps {
  eventName: string;
  fileName: string;
  statusText: string;
  mode?: "analysis" | "comparison";
}

const FUN_FACTS = [
  {
    title: "Hybrid 100K+ Row Engine",
    body: "ZYRA scores multilingual polarity, negation, and 7 workshop aspects in fast vectorized chunks before calibrating with AI.",
    icon: Cpu,
  },
  {
    title: "Semantic Theme Discovery",
    body: "Tf-Idf word + character n-grams and MiniBatchKMeans group thousands of open-ended comments into clear workshop themes.",
    icon: Layers,
  },
  {
    title: "Verbatim Evidence Preserved",
    body: "Every original participant quote stays 100% untouched for your interactive dashboard and final PDF table.",
    icon: FileSearch,
  },
  {
    title: "Multilingual & Code-Mixed NLP",
    body: "Detects English, Telugu, Hindi, Tamil, Kannada, Malayalam, and mixed regional phrasing simultaneously.",
    icon: Brain,
  },
];

function computeStageAndPct(statusText: string, mode: "analysis" | "comparison" = "analysis"): { stageIdx: number; pct: number } {
  const low = (statusText || "").toLowerCase();
  const ratioMatch = statusText.match(/(\d+)\s*\/\s*(\d+)/);

  if (mode === "comparison") {
    if (low.includes("uploading") || low.includes("queued")) {
      return { stageIdx: 0, pct: 15 };
    }
    if (low.includes("synthesizing") || low.includes("motive-driven")) {
      return { stageIdx: 3, pct: 88 };
    }
    if (low.includes("aligning") || low.includes("cross-cohort")) {
      return { stageIdx: 2, pct: 70 };
    }
    if (ratioMatch) {
      const done = Number(ratioMatch[1]);
      const total = Math.max(1, Number(ratioMatch[2]));
      const frac = Math.min(1, (done - 0.5) / total);
      return { stageIdx: 1, pct: Math.round(25 + frac * 40) };
    }
    if (low.includes("analyzing")) {
      return { stageIdx: 1, pct: 40 };
    }
    return { stageIdx: 0, pct: 18 };
  }

  if (low.includes("uploading") || low.includes("parsing")) {
    return { stageIdx: 0, pct: 12 };
  }
  if (low.includes("generating complaints") || low.includes("recommendations")) {
    return { stageIdx: 3, pct: 88 };
  }
  if (low.includes("extracting semantic themes") || low.includes("themes")) {
    return { stageIdx: 2, pct: 72 };
  }
  if (ratioMatch) {
    const done = Number(ratioMatch[1]);
    const total = Math.max(1, Number(ratioMatch[2]));
    const frac = Math.min(1, done / total);
    return { stageIdx: 1, pct: Math.round(22 + frac * 45) };
  }
  if (low.includes("analyzing")) {
    return { stageIdx: 1, pct: 32 };
  }
  return { stageIdx: 0, pct: 15 };
}

export const AnalysisVisualizer: React.FC<AnalysisVisualizerProps> = ({
  eventName,
  fileName,
  statusText,
  mode = "analysis",
}) => {
  const [elapsedSec, setElapsedSec] = useState(0);
  const [factIdx, setFactIdx] = useState(0);

  useEffect(() => {
    const t1 = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    const t2 = window.setInterval(() => setFactIdx((i) => (i + 1) % FUN_FACTS.length), 4500);
    return () => {
      window.clearInterval(t1);
      window.clearInterval(t2);
    };
  }, []);

  const { stageIdx, pct } = computeStageAndPct(statusText, mode);
  const fact = FUN_FACTS[factIdx];
  const FactIcon = fact.icon;

  const stages =
    mode === "comparison"
      ? [
          { label: "Multi-File Upload", sub: "Validating & cleaning cohorts" },
          { label: "Cohort NLP Scoring", sub: "Sentiment, aspects & themes" },
          { label: "Cross-Cohort Alignment", sub: "Sample-size % normalization" },
          { label: "Motive Synthesis", sub: "Deltas, trends & verdict" },
        ]
      : [
          { label: "Ingestion & Cleaning", sub: "Deduplication & language scan" },
          { label: "Sentiment & Aspects", sub: "Multilingual NLP scoring" },
          { label: "Theme Clustering", sub: "Semantic MiniBatchKMeans" },
          { label: "AI Synthesis", sub: "Complaints, Highlights & Plan" },
        ];

  const mins = String(Math.floor(elapsedSec / 60)).padStart(2, "0");
  const secs = String(elapsedSec % 60).padStart(2, "0");

  return (
    <div className="dashboard-card p-6 sm:p-8 border-2 border-[#0D9488]/35 bg-gradient-to-br from-white via-[#F4FCFA] to-[#E6FAF5] dark:from-[#0C2220] dark:via-[#081A18] dark:to-[#0B2B27] space-y-6">
      {/* Header + Live Timer */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="relative w-12 h-12 rounded-2xl bg-electric-gradient text-white flex items-center justify-center shadow-lg shadow-teal-600/25">
            <Sparkles className="w-6 h-6 animate-pulse" />
            <span className="absolute -top-1 -right-1 w-3.5 h-3.5 rounded-full bg-[#2DD4BF] animate-ping" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-[#0D9488]">
                ZYRA Live Pipeline Running
              </span>
              <span className="px-2 py-0.5 rounded-full bg-[#DDF7F2] dark:bg-[#123834] text-[#0D7A72] dark:text-[#5EEAD4] text-[11px] font-bold">
                {pct}%
              </span>
            </div>
            <h2 className="text-lg font-extrabold text-[#0F172A] dark:text-white mt-0.5">
              {eventName || "Workshop Analysis"}
            </h2>
            <p className="text-xs text-[#5B7083] dark:text-[#99F6E4]/75 truncate max-w-md">
              {fileName}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Animated spectrum equalizer */}
          <div className="flex items-end gap-1 h-7 px-3 py-1.5 rounded-xl bg-white/80 dark:bg-[#071615] border border-[#CBE7E1] dark:border-[#1B423F]">
            {[45, 85, 60, 100, 70, 50, 90].map((h, i) => (
              <span
                key={i}
                className="w-1 rounded-full bg-gradient-to-t from-[#0D7A72] to-[#2DD4BF] animate-pulse"
                style={{
                  height: `${h}%`,
                  animationDelay: `${i * 140}ms`,
                  animationDuration: "950ms",
                }}
              />
            ))}
          </div>
          <div className="px-3.5 py-2 rounded-xl bg-white dark:bg-[#071615] border border-[#CBE7E1] dark:border-[#1B423F] text-xs font-mono font-bold text-[#0D7A72] dark:text-[#5EEAD4]">
            {mins}:{secs}
          </div>
        </div>
      </div>

      {/* Smooth Progress Bar + Current Live Message */}
      <div className="space-y-2">
        <div className="flex items-center justify-between text-xs font-semibold">
          <span className="flex items-center gap-1.5 text-[#094D48] dark:text-[#CCFBF1]">
            <Activity className="w-3.5 h-3.5 text-[#0D9488]" />
            {statusText || "Analyzing feedback with ZYRA AI..."}
          </span>
          <span className="text-[#0D7A72] dark:text-[#5EEAD4] font-bold">{pct}% Complete</span>
        </div>
        <div className="h-3 w-full rounded-full bg-[#DDF7F2] dark:bg-[#11312E] overflow-hidden">
          <div
            className="h-full rounded-full bg-electric-gradient transition-all duration-700 ease-out"
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>

      {/* 4-Stage Connected Line Pipeline */}
      <div className="relative">
        <div className="hidden lg:block absolute top-6 left-8 right-8 h-0.5 bg-[#D4EDE8] dark:bg-[#1B423F]" />
        <div
          className="hidden lg:block absolute top-6 left-8 h-0.5 bg-electric-gradient transition-all duration-700"
          style={{ width: `${Math.min(100, Math.round((stageIdx / Math.max(1, stages.length - 1)) * 88))}%` }}
        />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 relative">
          {stages.map((st, idx) => {
            const done = idx < stageIdx;
            const active = idx === stageIdx;
            return (
              <div
                key={st.label}
                className={`p-3.5 rounded-2xl border transition ${
                  active
                    ? "bg-white dark:bg-[#0F2C29] border-[#0D9488] shadow-md shadow-teal-500/10"
                    : done
                    ? "bg-[#E6FAF5] dark:bg-[#0B2825] border-[#2DD4BF]/50"
                    : "bg-white/60 dark:bg-[#071615]/60 border-[#D4EDE8] dark:border-[#1B423F] opacity-65"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-[11px] font-bold text-[#0D9488]">Step {idx + 1}</span>
                  {done ? (
                    <CheckCircle2 className="w-4 h-4 text-[#16A34A]" />
                  ) : active ? (
                    <span className="w-2.5 h-2.5 rounded-full bg-[#14B8A6] animate-ping" />
                  ) : null}
                </div>
                <p className="text-xs font-bold text-[#0F172A] dark:text-white">{st.label}</p>
                <p className="text-[11px] text-[#5B7083] dark:text-[#99F6E4]/75 mt-0.5">{st.sub}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Interactive Rotating Intelligence Card */}
      <div
        onClick={() => setFactIdx((i) => (i + 1) % FUN_FACTS.length)}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") setFactIdx((i) => (i + 1) % FUN_FACTS.length);
        }}
        className="cursor-pointer rounded-2xl bg-white/90 dark:bg-[#071615] border border-[#CBE7E1] dark:border-[#1B423F] p-4 flex items-center justify-between gap-4 hover:border-[#0D9488] transition"
      >
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-[#DDF7F2] dark:bg-[#123834] text-[#0D7A72] dark:text-[#5EEAD4] flex items-center justify-center shrink-0">
            <FactIcon className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-bold text-[#094D48] dark:text-[#5EEAD4]">
              Inside ZYRA Engine: {fact.title}
            </p>
            <p className="text-xs text-[#5B7083] dark:text-[#CCFBF1]/80 mt-0.5">{fact.body}</p>
          </div>
        </div>
        <div className="flex items-center gap-1 text-[11px] font-semibold text-[#0D9488] shrink-0">
          <span>Next Tip</span>
          <ChevronRight className="w-3.5 h-3.5" />
        </div>
      </div>
    </div>
  );
};
