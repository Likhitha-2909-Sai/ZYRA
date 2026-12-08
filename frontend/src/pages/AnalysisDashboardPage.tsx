import React, { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  BarChart3,
  Download,
  FileDown,
  Filter,
  Loader2,
  MessageSquareText,
  MinusCircle,
  Smile,
  ThumbsDown,
  UploadCloud,
} from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import type { AnalysisData } from "@/types";
import { ChartCard } from "@/components/charts/ChartCard";
import { EmptyState } from "@/components/common/EmptyState";
import { BrandLogo } from "@/components/common/BrandLogo";

const COLORS = {
  positive: "#16A34A",
  negative: "#E35D6A",
  neutral: "#F59E0B",
  teal: "#0D9488",
};

const THEME_PALETTE = ["#0D7A72", "#0D9488", "#14B8A6", "#3B82F6", "#6366F1", "#F59E0B", "#E35D6A"];

export const AnalysisDashboardPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const { language: uiLang, t } = useAuth();
  const { notify } = useToast();

  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [selectedId, setSelectedId] = useState<string>(searchParams.get("id") || "");
  const [dashboard, setDashboard] = useState<AnalysisData | null>(null);
  const [loading, setLoading] = useState(true);
  const [pdfBusy, setPdfBusy] = useState(false);

  const [filterLang, setFilterLang] = useState("");
  const [filterSentiment, setFilterSentiment] = useState("");

  useEffect(() => {
    api
      .get<AnalysisData[]>("/analysis")
      .then((res) => {
        setAnalyses(res.data);
        if (!selectedId && res.data.length > 0) {
          setSelectedId(res.data[0].analysis_id);
        }
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setSearchParams({ id: selectedId }, { replace: true });
    const params = new URLSearchParams();
    if (filterLang) params.set("language", filterLang);
    if (filterSentiment) params.set("sentiment", filterSentiment);
    api
      .get<AnalysisData>(`/analysis/${selectedId}/dashboard?${params.toString()}`)
      .then((res) => setDashboard(res.data))
      .catch((err) => notify("Could not load dashboard", extractApiError(err), "error"));
  }, [selectedId, filterLang, filterSentiment]);

  const handleGeneratePdf = async () => {
    if (!dashboard) return;
    setPdfBusy(true);
    try {
      const genRes = await api.post(`/reports/${dashboard.analysis_id}/generate`, {
        language: uiLang || "en",
      });
      const dlRes = await api.get(`/reports/${genRes.data.report_id}/download`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([dlRes.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `ZYRA_${dashboard.event_title.replace(/\s+/g, "_")}_report.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
      notify("PDF Report Downloaded", "Report saved in Report History.", "success");
    } catch (err) {
      notify("PDF generation failed", extractApiError(err), "error");
    } finally {
      setPdfBusy(false);
    }
  };

  const handleExportJson = () => {
    if (!dashboard) return;
    const blob = new Blob([JSON.stringify(dashboard, null, 2)], { type: "application/json" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `zyra_analysis_${dashboard.analysis_id.slice(0, 8)}.json`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  // Positive, Negative, Neutral sentiment data (for Pie Chart & Bar Chart)
  const sentimentChartData = useMemo(() => {
    if (!dashboard?.sentiment_results) return [];
    const { counts } = dashboard.sentiment_results;
    const pos = counts.positive || 0;
    const neg = counts.negative || 0;
    const neu = counts.neutral || 0;
    const total3 = pos + neg + neu || 1;
    return [
      { name: t("positive"), count: pos, pct: Math.round((pos / total3) * 100), color: COLORS.positive },
      { name: t("negative"), count: neg, pct: Math.round((neg / total3) * 100), color: COLORS.negative },
      { name: t("neutral"), count: neu, pct: Math.round((neu / total3) * 100), color: COLORS.neutral },
    ];
  }, [dashboard, t]);

  const themeBarData = useMemo(() => {
    return (dashboard?.theme_results || []).map((th) => ({
      name: th.theme_name.length > 20 ? `${th.theme_name.slice(0, 20)}…` : th.theme_name,
      frequency: th.frequency,
      percentage: th.percentage,
    }));
  }, [dashboard]);

  const complaintCategoriesData = useMemo(() => {
    const map: Record<string, number> = {};
    (dashboard?.complaint_results || []).forEach((c) => {
      const cat = c.category || "General";
      map[cat] = (map[cat] || 0) + (c.affected_count || 1);
    });
    return Object.entries(map).map(([name, value], i) => ({
      name,
      value,
      color: THEME_PALETTE[i % THEME_PALETTE.length],
    }));
  }, [dashboard]);

  if (!loading && analyses.length === 0) {
    return (
      <EmptyState
        icon={BarChart3}
        title="No Completed Analysis Found"
        description="Upload an open-ended workshop feedback file to view sentiment, theme, and complaint charts."
        action={
          <Link
            to="/dashboard/upload"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm"
          >
            <UploadCloud className="w-4 h-4" /> {t("nav_upload")}
          </Link>
        }
      />
    );
  }

  if (!dashboard) {
    return (
      <div className="dashboard-card p-10 text-center text-sm text-[#5B7083]">
        Loading analytics dashboard...
      </div>
    );
  }

  const counts = dashboard.sentiment_results?.counts || { positive: 0, negative: 0, neutral: 0, mixed: 0 };
  const maxKeywordCount = Math.max(...(dashboard.keyword_results?.keywords || []).map((k) => k.count), 1);

  return (
    <div className="space-y-6">
      {/* 1) Event Name Displayed + Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="mb-1.5">
            <BrandLogo variant="auto" size="sm" showTagline />
          </div>
          <h1 className="text-2xl font-extrabold">
            {dashboard.event_title} {dashboard.phase_name ? `— ${dashboard.phase_name}` : ""}
          </h1>
          <p className="text-xs text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
            {dashboard.filename}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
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
            onClick={handleExportJson}
            className="px-3.5 py-2 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-white dark:bg-[#0C2220] text-xs font-semibold flex items-center gap-1.5 hover:border-[#0D9488]"
          >
            <FileDown className="w-4 h-4" /> {t("export_json")}
          </button>

          <button
            onClick={handleGeneratePdf}
            disabled={pdfBusy}
            className="px-4 py-2 rounded-xl bg-electric-gradient text-white text-xs font-semibold flex items-center gap-1.5 shadow-lg shadow-teal-600/25 disabled:opacity-50"
          >
            {pdfBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            {t("download_pdf")}
          </button>
        </div>
      </div>

      {/* 2 & 3) Summary Cards: No. of Entries, Positive, Negative, Neutral */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: t("no_of_entries"), value: dashboard.sentiment_results?.total || 0, icon: MessageSquareText, iconBg: "bg-[#DDF7F2] text-[#0D7A72]" },
          { label: t("positive"), value: counts.positive || 0, icon: Smile, iconBg: "bg-[#DCFCE7] text-[#16A34A]" },
          { label: t("negative"), value: counts.negative || 0, icon: ThumbsDown, iconBg: "bg-[#FFE4E6] text-[#E35D6A]" },
          { label: t("neutral"), value: counts.neutral || 0, icon: MinusCircle, iconBg: "bg-[#FEF3C7] text-[#D97706]" },
        ].map((card) => (
          <div key={card.label} className="dashboard-card p-5 flex items-center gap-4">
            <div className={`w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 ${card.iconBg}`}>
              <card.icon className="w-6 h-6" />
            </div>
            <div>
              <p className="text-xs font-semibold text-[#5B7083] dark:text-[#99F6E4]/80">{card.label}</p>
              <p className="text-2xl sm:text-3xl font-extrabold mt-0.5">{card.value}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Executive Summary */}
      <div className="dashboard-card p-5 border-l-4 border-l-[#0D9488]">
        <p className="text-xs font-bold uppercase tracking-wider text-[#0D9488] mb-1">Executive Summary</p>
        <p className="text-sm leading-relaxed">{dashboard.overall_summary}</p>
      </div>

      {/* Focused Chart Suite per Handwritten Requirements */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* Pie Chart — Positive, Negative, Neutral */}
        <ChartCard title={t("pie_sentiment")} subtitle="Positive, Negative & Neutral feedback share">
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={sentimentChartData}
                dataKey="count"
                nameKey="name"
                outerRadius={95}
                label={({ name, pct }) => `${name} ${pct}%`}
              >
                {sentimentChartData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Bar Chart — Sentiment Distribution */}
        <ChartCard title={t("bar_sentiment")} subtitle="Counts across Positive, Negative & Neutral responses">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={sentimentChartData}>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                {sentimentChartData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Donut Chart — Complaint Categories */}
        <ChartCard title={t("donut_complaints")} subtitle="Share of recurring complaints by category">
          {complaintCategoriesData.length === 0 ? (
            <div className="h-[240px] flex items-center justify-center text-xs text-[#5B7083]">
              No recurring complaints detected in this dataset.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={complaintCategoriesData} dataKey="value" nameKey="name" innerRadius={58} outerRadius={92}>
                  {complaintCategoriesData.map((c) => (
                    <Cell key={c.name} fill={c.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        {/* Vertical Bar Chart — Theme Frequency */}
        <ChartCard title={t("bar_themes")} subtitle="Frequency across discovered semantic themes">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={themeBarData}>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
              <XAxis dataKey="name" tick={{ fontSize: 10 }} interval={0} angle={-15} textAnchor="end" height={55} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="frequency" fill={COLORS.teal} radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Keyword Cloud — Word Frequency */}
      <ChartCard
        title={t("word_cloud")}
        badge="Word Frequency"
        subtitle="Most frequently mentioned keywords after stop-word removal"
      >
        <div className="flex flex-wrap gap-2.5 items-center justify-center py-4 min-h-[180px]">
          {(dashboard.keyword_results?.keywords || []).map((k, idx) => {
            const scale = 12 + Math.round((k.count / maxKeywordCount) * 18);
            const color = THEME_PALETTE[idx % THEME_PALETTE.length];
            return (
              <span
                key={k.word}
                title={`${k.word}: ${k.count} occurrences`}
                style={{ fontSize: `${scale}px`, color }}
                className="font-bold px-2.5 py-1 rounded-lg bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F]"
              >
                {k.word}
              </span>
            );
          })}
        </div>
      </ChartCard>

      {/* Original Participant Responses */}
      <div className="dashboard-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="font-bold text-base">
            {t("original_responses")} ({dashboard.filtered_feedback_count ?? 0})
          </h3>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Filter className="w-4 h-4 text-[#0D9488]" />
            <select
              value={filterLang}
              onChange={(e) => setFilterLang(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615]"
            >
              <option value="">All Languages</option>
              {(dashboard.language_distribution || []).map((l) => (
                <option key={l.language} value={l.language}>
                  {l.language.toUpperCase()} ({l.count})
                </option>
              ))}
            </select>
            <select
              value={filterSentiment}
              onChange={(e) => setFilterSentiment(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615]"
            >
              <option value="">All Sentiments</option>
              <option value="positive">{t("positive")}</option>
              <option value="negative">{t("negative")}</option>
              <option value="neutral">{t("neutral")}</option>
              <option value="mixed">Mixed</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto max-h-[380px] overflow-y-auto rounded-xl border border-[#D4EDE8] dark:border-[#1B423F]">
          <table className="w-full text-xs text-left">
            <thead className="bg-[#0B5550] text-white sticky top-0">
              <tr>
                <th className="px-3.5 py-2.5">Sentiment</th>
                <th className="px-3.5 py-2.5">Theme</th>
                <th className="px-3.5 py-2.5">Lang</th>
                <th className="px-3.5 py-2.5">Original Feedback</th>
                <th className="px-3.5 py-2.5">Aspects</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#D4EDE8] dark:divide-[#1B423F]">
              {(dashboard.feedback_samples || []).map((fb) => (
                <tr key={fb.feedback_id} className="hover:bg-[#F4FCFA] dark:hover:bg-[#0B5550]/30">
                  <td className="px-3.5 py-2.5 whitespace-nowrap">
                    <span
                      className={`px-2 py-0.5 rounded-full font-semibold capitalize ${
                        fb.overall_sentiment === "positive"
                          ? "bg-[#DCFCE7] text-[#16A34A]"
                          : fb.overall_sentiment === "negative"
                          ? "bg-[#FFE4E6] text-[#E35D6A]"
                          : fb.overall_sentiment === "mixed"
                          ? "bg-amber-100 text-amber-700"
                          : "bg-amber-50 text-[#D97706]"
                      }`}
                    >
                      {fb.overall_sentiment}
                    </span>
                  </td>
                  <td className="px-3.5 py-2.5 font-medium whitespace-nowrap">{fb.assigned_theme || "—"}</td>
                  <td className="px-3.5 py-2.5 uppercase font-mono">{fb.language}</td>
                  <td className="px-3.5 py-2.5 max-w-md">
                    <p>{fb.original_response}</p>
                    {fb.translated_response && (
                      <p className="text-[11px] text-[#5B7083] italic mt-1">
                        Translation: {fb.translated_response}
                      </p>
                    )}
                  </td>
                  <td className="px-3.5 py-2.5">
                    <div className="flex flex-wrap gap-1">
                      {(fb.aspect_sentiments || []).map((asp, i) => (
                        <span
                          key={i}
                          className="text-[10px] px-2 py-0.5 rounded-md bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F]"
                        >
                          {asp.aspect}: {asp.sentiment}
                        </span>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
