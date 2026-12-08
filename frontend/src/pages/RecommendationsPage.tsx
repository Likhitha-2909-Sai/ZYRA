import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Lightbulb, Loader2, RefreshCw, Sparkles, ThumbsUp } from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import type { AnalysisData } from "@/types";
import { EmptyState } from "@/components/common/EmptyState";

function toStringList(val: unknown): string[] {
  if (Array.isArray(val)) return val.map((v) => String(v || "").trim()).filter(Boolean);
  if (typeof val === "string" && val.trim()) return [val.trim()];
  return [];
}

export const RecommendationsPage: React.FC = () => {
  const { notify } = useToast();
  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [regenerating, setRegenerating] = useState(false);

  const loadAnalyses = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<AnalysisData[]>("/analysis");
      setAnalyses(res.data);
      if (res.data.length > 0 && !res.data.some((a) => a.analysis_id === selectedId)) {
        setSelectedId(res.data[0].analysis_id);
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [selectedId]);

  useEffect(() => {
    loadAnalyses();
  }, []);

  const handleRegenerate = async () => {
    if (!selectedId) return;
    setRegenerating(true);
    try {
      const res = await api.post<AnalysisData>(`/analysis/${selectedId}/recommendations/regenerate`);
      setAnalyses((prev) => prev.map((a) => (a.analysis_id === selectedId ? res.data : a)));
      notify("Recommendations Updated", "Generated fresh prioritized actions from your analysis.", "success");
    } catch (err) {
      notify("Could not regenerate recommendations", extractApiError(err), "error");
    } finally {
      setRegenerating(false);
    }
  };

  const current = analyses.find((a) => a.analysis_id === selectedId) || analyses[0];

  if (loading) {
    return (
      <div className="dashboard-card p-10 flex flex-col items-center justify-center gap-3 text-sm text-[#5B7083]">
        <Loader2 className="w-7 h-7 animate-spin text-[#0D9488]" />
        <span>Loading AI recommendations &amp; highlights...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-card p-6 border border-[#E35D6A]/40 space-y-3">
        <div className="flex items-center gap-2 text-[#E35D6A] font-bold text-sm">
          <AlertCircle className="w-5 h-5" />
          <span>Failed to load AI Recommendations</span>
        </div>
        <p className="text-xs text-[#5B7083] dark:text-[#CCFBF1]/80">{error}</p>
        <button
          type="button"
          onClick={loadAnalyses}
          className="px-4 py-2 rounded-xl bg-electric-gradient text-white text-xs font-semibold inline-flex items-center gap-1.5"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retry
        </button>
      </div>
    );
  }

  if (analyses.length === 0) {
    return (
      <EmptyState
        icon={Lightbulb}
        title="No Recommendations Generated Yet"
        description="Recommendations are synthesized strictly from your uploaded participant responses once an analysis completes."
      />
    );
  }

  const recommendations = Array.isArray(current?.recommendations) ? current.recommendations : [];
  const highlights = Array.isArray(current?.highlight_results) ? current.highlight_results : [];
  const suggestions = Array.isArray(current?.suggestion_results) ? current.suggestion_results : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">AI Recommendations, Highlights &amp; Suggestions</h1>
          <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
            Actionable organizer steps grounded in verified themes, concerns, and participant suggestions.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="px-3 py-2 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-white dark:bg-[#0C2220] text-xs font-semibold"
          >
            {analyses.map((a) => (
              <option key={a.analysis_id} value={a.analysis_id}>
                {a.event_title} {a.phase_name ? `(${a.phase_name})` : ""} — {a.filename}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleRegenerate}
            disabled={regenerating}
            className="px-3.5 py-2 rounded-xl bg-electric-gradient text-white text-xs font-semibold inline-flex items-center gap-1.5 disabled:opacity-50 shadow-sm"
          >
            {regenerating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
            {regenerating ? "Generating..." : "Refresh AI Plan"}
          </button>
        </div>
      </div>

      {/* Recommendations */}
      <div className="space-y-4">
        <h2 className="font-bold text-lg flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-[#0D9488]" /> Prioritized Action Plan
        </h2>
        {recommendations.length === 0 ? (
          <div className="dashboard-card p-6 flex flex-wrap items-center justify-between gap-4">
            <p className="text-sm text-[#5B7083] dark:text-[#CCFBF1]/80">
              No prioritized recommendations were stored for this analysis yet. Click &ldquo;Refresh AI Plan&rdquo; to generate them now.
            </p>
          </div>
        ) : (
          recommendations.map((rec, i) => {
            const quotes = toStringList(rec.supporting_feedback).slice(0, 3);
            const priority = String(rec.priority || "medium").toLowerCase();
            return (
              <div key={i} className="dashboard-card p-6 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <span
                      className={`text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full ${
                        priority === "high"
                          ? "bg-[#E35D6A]/15 text-[#E35D6A]"
                          : priority === "medium"
                          ? "bg-amber-500/15 text-amber-600"
                          : "bg-[#22A06B]/15 text-[#22A06B]"
                      }`}
                    >
                      {priority} priority
                    </span>
                    <h3 className="font-bold text-base">{rec.title || "Recommended Action"}</h3>
                  </div>
                  <span className="text-xs font-medium text-[#5B7083]">
                    Theme: {rec.related_theme || "General"} • {rec.frequency_of_concern ?? 0} related mentions
                  </span>
                </div>
                {rec.explanation && (
                  <p className="text-sm text-[#5B7083] dark:text-[#D5CCF0]">{rec.explanation}</p>
                )}
                {rec.suggested_action && (
                  <div className="p-3.5 rounded-xl bg-[#0D9488]/10 border border-[#0D9488]/25 text-xs">
                    <span className="font-bold text-[#0D7A72] dark:text-[#5EEAD4]">Suggested Action: </span>
                    {rec.suggested_action}
                  </div>
                )}
                {quotes.length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    {quotes.map((q, idx) => (
                      <span key={idx} className="text-xs italic px-3 py-1.5 rounded-lg bg-[#F4FCFA] dark:bg-[#071615]">
                        &ldquo;{q}&rdquo;
                      </span>
                    ))}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Highlights & Participant Suggestions */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="dashboard-card p-6 space-y-3">
          <h2 className="font-bold text-lg flex items-center gap-2">
            <ThumbsUp className="w-5 h-5 text-[#22A06B]" /> Positive Highlights
          </h2>
          {highlights.length === 0 ? (
            <p className="text-xs text-[#5B7083]">No highlights recorded.</p>
          ) : (
            highlights.map((h, i) => (
              <div key={i} className="p-4 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] space-y-1">
                <div className="flex justify-between items-center">
                  <p className="font-bold text-sm">{h.title}</p>
                  <span className="text-xs font-semibold text-[#22A06B]">{h.positive_count} mentions</span>
                </div>
                <p className="text-xs text-[#5B7083]">{h.description}</p>
              </div>
            ))
          )}
        </div>

        <div className="dashboard-card p-6 space-y-3">
          <h2 className="font-bold text-lg flex items-center gap-2">
            <Lightbulb className="w-5 h-5 text-amber-500" /> Participant Suggestions
          </h2>
          {suggestions.length === 0 ? (
            <p className="text-xs text-[#5B7083]">No direct suggestions detected in participant comments.</p>
          ) : (
            suggestions.map((s, i) => (
              <div key={i} className="p-4 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] space-y-1">
                <div className="flex justify-between items-center">
                  <p className="font-bold text-sm">{s.category}</p>
                  <span className="text-xs font-semibold text-[#0D9488]">{s.frequency}x</span>
                </div>
                <p className="text-xs text-[#5B7083]">{s.summary}</p>
                {s.recommended_action && (
                  <p className="text-xs font-medium text-[#0F172A] dark:text-white pt-1">
                    Action: {s.recommended_action}
                  </p>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
