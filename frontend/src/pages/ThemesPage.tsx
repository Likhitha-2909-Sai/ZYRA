import React, { useEffect, useState } from "react";
import { ChevronDown, ChevronUp, Edit3, GitMerge, Layers } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, extractApiError } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import type { AnalysisData } from "@/types";
import { EmptyState } from "@/components/common/EmptyState";

export const ThemesPage: React.FC = () => {
  const { notify } = useToast();
  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [renameTarget, setRenameTarget] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [mergeSelected, setMergeSelected] = useState<string[]>([]);
  const [mergeTargetName, setMergeTargetName] = useState("");
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .get<AnalysisData[]>("/analysis")
      .then((res) => {
        setAnalyses(res.data);
        if (!selectedId && res.data.length > 0) setSelectedId(res.data[0].analysis_id);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const current = analyses.find((a) => a.analysis_id === selectedId);

  const handleRename = async (oldName: string) => {
    if (!current || !renameValue.trim()) return;
    try {
      const res = await api.post<AnalysisData>(`/analysis/${current.analysis_id}/themes/rename`, {
        old_name: oldName,
        new_name: renameValue.trim(),
      });
      setAnalyses((prev) => prev.map((a) => (a.analysis_id === res.data.analysis_id ? res.data : a)));
      setRenameTarget(null);
      setRenameValue("");
      notify("Theme renamed", `"${oldName}" updated to "${res.data.theme_results.find((t) => t.theme_name === renameValue.trim())?.theme_name || renameValue}"`, "success");
    } catch (err) {
      notify("Rename failed", extractApiError(err), "error");
    }
  };

  const handleMerge = async () => {
    if (!current || mergeSelected.length < 2 || !mergeTargetName.trim()) {
      notify("Select 2+ themes", "Choose at least two themes and enter a consolidated theme name.", "error");
      return;
    }
    try {
      const res = await api.post<AnalysisData>(`/analysis/${current.analysis_id}/themes/merge`, {
        source_themes: mergeSelected,
        target_name: mergeTargetName.trim(),
      });
      setAnalyses((prev) => prev.map((a) => (a.analysis_id === res.data.analysis_id ? res.data : a)));
      setMergeSelected([]);
      setMergeTargetName("");
      notify("Themes merged", `Consolidated into "${mergeTargetName.trim()}"`, "success");
    } catch (err) {
      notify("Merge failed", extractApiError(err), "error");
    }
  };

  if (!loading && analyses.length === 0) {
    return (
      <EmptyState
        icon={Layers}
        title="No Themes Discovered Yet"
        description="Run an analysis on your uploaded feedback dataset to explore semantic themes, representative quotes, and sentiment breakdowns."
      />
    );
  }

  const chartData = (current?.theme_results || []).map((t) => ({
    name: t.theme_name,
    Positive: t.sentiment_distribution?.positive || 0,
    Negative: t.sentiment_distribution?.negative || 0,
    Neutral: t.sentiment_distribution?.neutral || 0,
    Mixed: t.sentiment_distribution?.mixed || 0,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">Semantic Theme Explorer</h1>
          <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
            Inspect dynamically discovered themes, rename labels, or merge overlapping clusters.
          </p>
        </div>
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
      </div>

      {/* Merge Controls */}
      {current && (
        <div className="dashboard-card p-4 flex flex-wrap items-center gap-3 text-xs">
          <span className="font-bold flex items-center gap-1.5 text-[#0D9488]">
            <GitMerge className="w-4 h-4" /> Merge Selected Themes ({mergeSelected.length}):
          </span>
          <input
            type="text"
            value={mergeTargetName}
            onChange={(e) => setMergeTargetName(e.target.value)}
            placeholder="New merged theme name..."
            className="px-3 py-1.5 rounded-lg border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] min-w-[220px]"
          />
          <button
            onClick={handleMerge}
            disabled={mergeSelected.length < 2 || !mergeTargetName.trim()}
            className="px-4 py-1.5 rounded-lg bg-[#0B5550] text-white font-semibold disabled:opacity-40"
          >
            Merge Themes
          </button>
        </div>
      )}

      {/* Comparison Chart */}
      {chartData.length > 0 && (
        <div className="dashboard-card p-5">
          <h3 className="font-bold text-base mb-3">Theme Sentiment Comparison</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="Positive" stackId="a" fill="#22A06B" />
              <Bar dataKey="Negative" stackId="a" fill="#E35D6A" />
              <Bar dataKey="Neutral" stackId="a" fill="#8B8BA7" />
              <Bar dataKey="Mixed" stackId="a" fill="#E59838" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Expandable Theme Cards */}
      <div className="space-y-4">
        {(current?.theme_results || []).map((t) => {
          const isOpen = Boolean(expanded[t.theme_name]);
          const isChecked = mergeSelected.includes(t.theme_name);
          return (
            <div key={t.theme_name} className="dashboard-card p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <input
                    type="checkbox"
                    checked={isChecked}
                    onChange={(e) =>
                      setMergeSelected((prev) =>
                        e.target.checked ? [...prev, t.theme_name] : prev.filter((x) => x !== t.theme_name)
                      )
                    }
                    title="Select for merging"
                    className="accent-[#0D9488]"
                  />
                  <div>
                    <h3 className="font-bold text-base">{t.theme_name}</h3>
                    <p className="text-xs text-[#5B7083] mt-0.5">
                      {t.frequency} mentions ({t.percentage}% of valid feedback)
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2 text-xs">
                  <span className="px-2.5 py-1 rounded-full bg-[#22A06B]/15 text-[#22A06B] font-semibold">
                    +{t.sentiment_distribution?.positive || 0}
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-[#E35D6A]/15 text-[#E35D6A] font-semibold">
                    -{t.sentiment_distribution?.negative || 0}
                  </span>
                  <button
                    onClick={() => {
                      setRenameTarget(t.theme_name);
                      setRenameValue(t.theme_name);
                    }}
                    className="p-1.5 rounded-lg hover:bg-[#F4FCFA] dark:hover:bg-[#0B5550]"
                    title="Rename theme"
                  >
                    <Edit3 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setExpanded((p) => ({ ...p, [t.theme_name]: !isOpen }))}
                    className="p-1.5 rounded-lg hover:bg-[#F4FCFA] dark:hover:bg-[#0B5550]"
                  >
                    {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {renameTarget === t.theme_name && (
                <div className="mt-3 flex gap-2">
                  <input
                    type="text"
                    value={renameValue}
                    onChange={(e) => setRenameValue(e.target.value)}
                    className="px-3 py-1.5 rounded-lg border border-[#0D9488] bg-[#F4FCFA] dark:bg-[#071615] text-xs flex-1 max-w-sm"
                  />
                  <button
                    onClick={() => handleRename(t.theme_name)}
                    className="px-3 py-1.5 rounded-lg bg-[#0D9488] text-white text-xs font-semibold"
                  >
                    Save
                  </button>
                  <button
                    onClick={() => setRenameTarget(null)}
                    className="px-3 py-1.5 rounded-lg text-xs text-[#5B7083]"
                  >
                    Cancel
                  </button>
                </div>
              )}

              {isOpen && (
                <div className="mt-4 pt-4 border-t border-[#D4EDE8] dark:border-[#1B423F] grid md:grid-cols-2 gap-4 text-xs">
                  <div>
                    <p className="font-bold text-[#0D7A72] dark:text-[#5EEAD4] mb-2">Key Insights</p>
                    {t.description && <p className="text-[#5B7083] mb-2">{t.description}</p>}
                    <ul className="list-disc pl-4 space-y-1">
                      {(t.main_insights || []).map((ins, i) => (
                        <li key={i}>{ins}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="font-bold text-[#0D7A72] dark:text-[#5EEAD4] mb-2">Representative Participant Quotes</p>
                    <div className="space-y-2">
                      {(t.representative_feedback || []).map((rf, i) => (
                        <div key={i} className="p-2.5 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F]">
                          <span className="text-[10px] font-bold uppercase text-[#0D9488]">
                            {rf.sentiment} • {rf.language}
                          </span>
                          <p className="mt-0.5">&ldquo;{rf.text}&rdquo;</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
