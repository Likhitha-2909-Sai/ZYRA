import React, { useEffect, useRef, useState } from "react";
import { Download, FileText, GitCompare, Loader2, Play, UploadCloud, X } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, extractApiError } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import type { AnalysisData, ComparisonData } from "@/types";
import { ChartCard } from "@/components/charts/ChartCard";
import { EmptyState } from "@/components/common/EmptyState";
import { BrandLogo } from "@/components/common/BrandLogo";
import { AnalysisVisualizer } from "@/components/upload/AnalysisVisualizer";

const ACCEPTED_EXTS = [".csv", ".xls", ".xlsx", ".pdf", ".docx"];
const ACTIVE_CMP_JOB_KEY = "zyra_active_comparison_job";

export const ComparisonPage: React.FC = () => {
  const { notify } = useToast();
  const { language, t } = useAuth();
  const multiInputRef = useRef<HTMLInputElement | null>(null);
  const mountedRef = useRef(true);

  const [mode, setMode] = useState<"upload" | "existing">("upload");
  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [comparisons, setComparisons] = useState<ComparisonData[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [uploadFiles, setUploadFiles] = useState<File[]>([]);
  const [title, setTitle] = useState("");
  const [compType, setCompType] = useState<"events" | "phases">("phases");
  const [motive, setMotive] = useState("");
  const [activeComp, setActiveComp] = useState<ComparisonData | null>(null);
  const [busy, setBusy] = useState(false);
  const [pipelineText, setPipelineText] = useState("");
  const [activeJobMeta, setActiveJobMeta] = useState<{ title: string; filesLabel: string } | null>(null);
  const [pdfBusy, setPdfBusy] = useState(false);

  const loadData = () => {
    Promise.all([
      api.get<AnalysisData[]>("/analysis"),
      api.get<ComparisonData[]>("/comparisons"),
    ]).then(([aRes, cRes]) => {
      setAnalyses(aRes.data);
      setComparisons(cRes.data);
      if (cRes.data.length > 0 && !activeComp) setActiveComp(cRes.data[0]);
    }).catch(() => {});
  };

  const pollComparisonJob = async (
    jobId: string,
    meta?: { title: string; filesLabel: string }
  ) => {
    if (meta) {
      setActiveJobMeta(meta);
      sessionStorage.setItem(ACTIVE_CMP_JOB_KEY, JSON.stringify({ jobId, ...meta }));
    }
    let failures = 0;
    while (mountedRef.current) {
      await new Promise((r) => setTimeout(r, 2000));
      if (!mountedRef.current) return;
      let job: {
        status: string;
        progress_message?: string;
        comparison?: ComparisonData | null;
        error?: string | null;
      };
      try {
        const res = await api.get(`/comparisons/jobs/${jobId}`);
        job = res.data;
        failures = 0;
      } catch (err) {
        failures += 1;
        if (failures >= 5) {
          sessionStorage.removeItem(ACTIVE_CMP_JOB_KEY);
          throw err;
        }
        setPipelineText("Reconnecting to ZYRA comparison pipeline...");
        continue;
      }
      if (job.status === "completed" && job.comparison) {
        sessionStorage.removeItem(ACTIVE_CMP_JOB_KEY);
        setComparisons((prev) => [job.comparison!, ...prev]);
        setActiveComp(job.comparison!);
        setUploadFiles([]);
        setTitle("");
        setMotive("");
        loadData();
        notify("Comparison complete!", "Datasets analyzed and compared against your stated motive.", "success");
        return;
      }
      if (job.status === "failed") {
        sessionStorage.removeItem(ACTIVE_CMP_JOB_KEY);
        throw new Error(job.error || "Comparison failed during background processing.");
      }
      setPipelineText(job.progress_message || "Comparing datasets with ZYRA AI...");
    }
  };

  useEffect(() => {
    mountedRef.current = true;
    loadData();
    const resumeJob = async () => {
      const raw = sessionStorage.getItem(ACTIVE_CMP_JOB_KEY);
      if (!raw) return;
      try {
        const parsed = JSON.parse(raw) as { jobId: string; title: string; filesLabel: string };
        if (parsed.jobId && mountedRef.current) {
          setBusy(true);
          setPipelineText("Resuming active comparison pipeline...");
          await pollComparisonJob(parsed.jobId, { title: parsed.title, filesLabel: parsed.filesLabel });
        }
      } catch (err) {
        sessionStorage.removeItem(ACTIVE_CMP_JOB_KEY);
        if (mountedRef.current) notify("Comparison failed", extractApiError(err), "error");
      } finally {
        if (mountedRef.current) setBusy(false);
      }
    };
    resumeJob();
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const addMultiFiles = (incoming: FileList | File[]) => {
    const valid: File[] = [];
    for (const f of Array.from(incoming)) {
      const lower = f.name.toLowerCase();
      if (!ACCEPTED_EXTS.some((ext) => lower.endsWith(ext))) {
        notify("Unsupported file type", `${f.name} is not CSV, XLS, XLSX, PDF, or DOCX.`, "error");
        continue;
      }
      valid.push(f);
    }
    if (valid.length) setUploadFiles((prev) => [...prev, ...valid]);
  };

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleRunComparison = async (e: React.FormEvent) => {
    e.preventDefault();
    if (motive.trim().length < 5) {
      notify(
        "Comparison motive required",
        "Please fill in 'What is the purpose of this comparison?' before starting.",
        "error"
      );
      return;
    }

    if (mode === "upload") {
      if (uploadFiles.length < 2) {
        notify("Upload 2 or more files", "Please select at least two feedback files to compare.", "error");
        return;
      }
      const meta = {
        title: title.trim() || "Multi-Dataset Comparison",
        filesLabel: uploadFiles.map((f) => f.name).join(" vs "),
      };
      setActiveJobMeta(meta);
      setPipelineText("Uploading & preprocessing multiple feedback files...");
      setBusy(true);
      try {
        const form = new FormData();
        uploadFiles.forEach((f) => form.append("files", f));
        form.append("title", meta.title);
        form.append("comparison_type", compType);
        form.append("motive", motive.trim());
        form.append("target_language", language || "en");

        const res = await api.post<{ status?: string; job_id?: string; progress_message?: string } & ComparisonData>(
          "/comparisons/upload-and-compare?async_mode=true",
          form,
          { headers: { "Content-Type": "multipart/form-data" }, timeout: 0 }
        );
        if (res.data.job_id) {
          setPipelineText(res.data.progress_message || "Analyzing datasets for comparison...");
          await pollComparisonJob(res.data.job_id, meta);
        } else {
          setComparisons((prev) => [res.data, ...prev]);
          setActiveComp(res.data);
          setUploadFiles([]);
          setTitle("");
          setMotive("");
          loadData();
          notify("Comparison complete!", "Datasets analyzed and compared against your stated motive.", "success");
        }
      } catch (err) {
        notify("Comparison failed", extractApiError(err), "error");
      } finally {
        if (mountedRef.current) setBusy(false);
      }
      return;
    }

    if (selectedIds.length < 2) {
      notify("Select at least 2 analyses", "Pick two or more completed workshop/phase analyses.", "error");
      return;
    }
    setActiveJobMeta({
      title: title.trim() || "Workshop Comparison",
      filesLabel: `${selectedIds.length} completed analyses`,
    });
    setPipelineText("Aligning cross-cohort themes, aspects & building motive-driven report...");
    setBusy(true);
    try {
      const res = await api.post<ComparisonData>("/comparisons", {
        title: title.trim() || "Workshop Comparison",
        comparison_type: compType,
        motive: motive.trim(),
        analysis_ids: selectedIds,
      });
      setComparisons((prev) => [res.data, ...prev]);
      setActiveComp(res.data);
      setTitle("");
      setMotive("");
      notify("Comparison ready!", "Motive-driven comparison generated.", "success");
    } catch (err) {
      notify("Comparison failed", extractApiError(err), "error");
    } finally {
      setBusy(false);
    }
  };

  const handleDownloadComparisonPdf = async () => {
    if (!activeComp) return;
    setPdfBusy(true);
    try {
      const gen = await api.post(`/reports/comparison/${activeComp.comparison_id}/generate`, {
        language: language || "en",
      });
      const dl = await api.get(`/reports/${gen.data.report_id}/download`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([dl.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `ZYRA_${activeComp.title.replace(/\s+/g, "_")}_comparison.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
      notify("Comparison PDF downloaded", undefined, "success");
    } catch (err) {
      notify("PDF generation failed", extractApiError(err), "error");
    } finally {
      setPdfBusy(false);
    }
  };

  const res = activeComp?.comparison_results;
  const displayMotive = activeComp?.motive || res?.motive;
  const canSubmit =
    !busy &&
    motive.trim().length >= 5 &&
    (mode === "upload" ? uploadFiles.length >= 2 : selectedIds.length >= 2);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="mb-1.5">
            <BrandLogo variant="auto" size="sm" />
          </div>
          <h1 className="text-2xl font-extrabold">{t("comparisons_title")}</h1>
          <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
            {t("comparisons_subtitle")}
          </p>
        </div>
        {activeComp && (
          <button
            onClick={handleDownloadComparisonPdf}
            disabled={pdfBusy}
            className="px-4 py-2 rounded-xl bg-electric-gradient text-white text-xs font-semibold flex items-center gap-1.5"
          >
            {pdfBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            {t("download_comparison_pdf")}
          </button>
        )}
      </div>

      {/* Mode Switcher */}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setMode("upload")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold border transition ${
            mode === "upload"
              ? "bg-[#0D9488] text-white border-[#0D9488]"
              : "bg-white dark:bg-[#0C2220] border-[#D4EDE8] dark:border-[#1B423F]"
          }`}
        >
          Upload 2+ Files Directly
        </button>
        <button
          type="button"
          onClick={() => setMode("existing")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold border transition ${
            mode === "existing"
              ? "bg-[#0D9488] text-white border-[#0D9488]"
              : "bg-white dark:bg-[#0C2220] border-[#D4EDE8] dark:border-[#1B423F]"
          }`}
        >
          Compare Existing Analyses ({analyses.length})
        </button>
      </div>

      {/* Live Line Pipeline Visualizer while Comparison runs */}
      {busy && (
        <AnalysisVisualizer
          mode="comparison"
          eventName={activeJobMeta?.title || title || "Comparison Pipeline"}
          fileName={activeJobMeta?.filesLabel || uploadFiles.map((f) => f.name).join(" vs ") || "Selected Analyses"}
          statusText={pipelineText || "Analyzing & comparing datasets..."}
        />
      )}

      {/* Comparison Form */}
      <form onSubmit={handleRunComparison} className={`dashboard-card p-6 space-y-5 ${busy ? "hidden" : ""}`}>
        <div className="grid sm:grid-cols-3 gap-4">
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold mb-1.5">Comparison Report Title *</label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., AI Workshop Phase 1 vs Phase 2"
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Comparison Mode</label>
            <select
              value={compType}
              onChange={(e) => setCompType(e.target.value as "events" | "phases")}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            >
              <option value="phases">Multiple Phases of Same Workshop</option>
              <option value="events">Different Events / Workshops</option>
            </select>
          </div>
        </div>

        {/* MANDATORY COMPARISON MOTIVE */}
        <div>
          <label htmlFor="comparison-motive" className="block text-xs font-bold mb-1.5 text-[#0F172A] dark:text-white">
            {t("motive_label")} <span className="text-[#E35D6A]">*</span>
          </label>
          <textarea
            id="comparison-motive"
            required
            rows={3}
            value={motive}
            onChange={(e) => setMotive(e.target.value)}
            placeholder="Example: Compare feedback from two workshop sessions to understand whether the changes introduced in the second session improved participant satisfaction."
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm focus:outline-none focus:ring-2 focus:ring-[#0D9488]"
          />
          {motive.trim().length > 0 && motive.trim().length < 5 && (
            <p className="text-[11px] text-[#E35D6A] mt-1">Please enter at least 5 characters describing your comparison purpose.</p>
          )}
        </div>

        {mode === "upload" ? (
          <div className="space-y-3">
            <div className="p-6 rounded-2xl border-2 border-dashed border-[#D5CCF0] dark:border-[#1B423F] text-center bg-[#F4FCFA]/60 dark:bg-[#071615]/50">
              <UploadCloud className="w-8 h-8 text-[#0D9488] mx-auto mb-2" />
              <p className="text-sm font-bold">Select TWO OR MORE feedback files to compare</p>
              <p className="text-xs text-[#5B7083] mt-1">
                Accepted: CSV, XLS, XLSX, PDF, DOCX • Multiple-file selection enabled exclusively here
              </p>
              <input
                ref={multiInputRef}
                type="file"
                multiple
                accept=".csv,.xls,.xlsx,.pdf,.docx"
                onChange={(e) => e.target.files && addMultiFiles(e.target.files)}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => multiInputRef.current?.click()}
                className="mt-4 px-4 py-2 rounded-xl bg-[#0B5550] text-white text-xs font-semibold hover:bg-[#34215d]"
              >
                Select Multiple Files
              </button>
            </div>

            {uploadFiles.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold">Selected Datasets ({uploadFiles.length}):</p>
                <div className="grid sm:grid-cols-2 gap-2">
                  {uploadFiles.map((f, i) => (
                    <div
                      key={`${f.name}-${i}`}
                      className="flex items-center justify-between px-3 py-2 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F] text-xs"
                    >
                      <div className="flex items-center gap-2 truncate">
                        <FileText className="w-4 h-4 text-[#0D9488] shrink-0" />
                        <span className="font-semibold truncate">{f.name}</span>
                        <span className="text-[#5B7083]">({(f.size / 1024).toFixed(1)} KB)</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => setUploadFiles((prev) => prev.filter((_, idx) => idx !== i))}
                        className="text-[#5B7083] hover:text-[#E35D6A]"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : analyses.length < 2 ? (
          <EmptyState
            icon={GitCompare}
            title="Fewer Than Two Completed Analyses"
            description="Switch to 'Upload 2+ Files Directly' above or analyze at least two individual datasets first."
          />
        ) : (
          <div>
            <p className="text-xs font-semibold mb-2">Select 2 or more analyses to compare:</p>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {analyses.map((a) => {
                const checked = selectedIds.includes(a.analysis_id);
                return (
                  <label
                    key={a.analysis_id}
                    className={`flex items-center gap-2.5 p-3 rounded-xl border cursor-pointer text-xs transition ${
                      checked
                        ? "border-[#0D9488] bg-[#0D9488]/10"
                        : "border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615]"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleSelect(a.analysis_id)}
                      className="accent-[#0D9488]"
                    />
                    <div className="min-w-0">
                      <p className="font-bold truncate">
                        {a.event_title} {a.phase_name ? `— ${a.phase_name}` : ""}
                      </p>
                      <p className="text-[#5B7083] truncate">
                        n = {a.sentiment_results?.total || 0} • {a.filename}
                      </p>
                    </div>
                  </label>
                );
              })}
            </div>
          </div>
        )}

        <button
          type="submit"
          disabled={!canSubmit}
          className="px-5 py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center gap-2 disabled:opacity-45"
        >
          {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          {busy ? "Analyzing & Comparing..." : "Run Comparison Analysis"}
        </button>
      </form>

      {/* Saved Comparisons */}
      {comparisons.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {comparisons.map((c) => (
            <button
              key={c.comparison_id}
              onClick={() => setActiveComp(c)}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition ${
                activeComp?.comparison_id === c.comparison_id
                  ? "bg-[#0B5550] text-white border-[#0B5550]"
                  : "bg-white dark:bg-[#0C2220] border-[#D4EDE8] dark:border-[#1B423F]"
              }`}
            >
              {c.title}
            </button>
          ))}
        </div>
      )}

      {/* Comparison Results */}
      {res && (
        <div className="space-y-6">
          <div className="dashboard-card p-6 space-y-4">
            {displayMotive && (
              <div className="p-3.5 rounded-xl bg-[#0D9488]/10 border border-[#0D9488]/25 text-xs">
                <span className="font-bold text-[#0D7A72] dark:text-[#5EEAD4] uppercase tracking-wider">
                  Comparison Motive:{" "}
                </span>
                {displayMotive}
              </div>
            )}

            <div className="flex flex-wrap gap-3">
              {res.series.map((s) => (
                <div key={s.analysis_id} className="px-3.5 py-2 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] text-xs">
                  <span className="font-bold">{s.label}</span>: n = {s.sample_size} responses
                </div>
              ))}
            </div>
            <p className="text-sm leading-relaxed">{res.written_summary}</p>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <ChartCard title="Grouped Sentiment Comparison (%)" subtitle="Normalized percentage comparison across cohorts">
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={res.series}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                  <YAxis unit="%" domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="positive_pct" name="Positive %" fill="#22A06B" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="negative_pct" name="Negative %" fill="#E35D6A" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="neutral_pct" name="Neutral %" fill="#8B8BA7" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Phase / Event Sentiment Trajectory" subtitle="Positive vs negative vs complaint rate">
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={res.series}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                  <YAxis unit="%" tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="positive_pct" name="Positive %" stroke="#22A06B" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="negative_pct" name="Negative %" stroke="#E35D6A" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="complaint_rate_pct" name="Complaint Rate %" stroke="#E59838" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="dashboard-card p-6 space-y-3">
              <h3 className="font-bold text-base text-[#22A06B]">Improvements &amp; Meaningful Differences</h3>
              <ul className="list-disc pl-5 text-xs space-y-1.5">
                {res.improvements.map((item, i) => (
                  <li key={`imp-${i}`}>{item}</li>
                ))}
                {(res.meaningful_differences || []).map((item, i) => (
                  <li key={`diff-${i}`}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="dashboard-card p-6 space-y-3">
              <h3 className="font-bold text-base text-[#E35D6A]">Declines &amp; Remaining Issues</h3>
              <ul className="list-disc pl-5 text-xs space-y-1.5">
                {(res.declines || []).map((item, i) => (
                  <li key={`dec-${i}`}>{item}</li>
                ))}
                {res.remaining_issues.map((item, i) => (
                  <li key={`rem-${i}`}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          {res.conclusion && (
            <div className="dashboard-card p-6 border-l-4 border-l-[#0D9488]">
              <p className="text-xs font-bold uppercase tracking-wider text-[#0D9488] mb-1">
                Comparison Conclusion
              </p>
              <p className="text-sm leading-relaxed">{res.conclusion}</p>
            </div>
          )}

          {/* Theme Heatmap Table */}
          <div className="dashboard-card p-6 overflow-x-auto">
            <h3 className="font-bold text-base mb-1">Theme Prevalence Heatmap (%)</h3>
            <p className="text-xs text-[#5B7083] mb-4">
              Common: {res.common_themes.join(", ") || "None"} • Emerging: {res.emerging_themes.join(", ") || "None"} • Disappearing: {res.disappearing_themes.join(", ") || "None"}
            </p>
            <table className="w-full text-xs text-left">
              <thead className="bg-[#0B5550] text-white">
                <tr>
                  <th className="px-3.5 py-2.5">Theme</th>
                  {res.series.map((s) => (
                    <th key={s.analysis_id} className="px-3.5 py-2.5">
                      {s.label} (n={s.sample_size})
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-[#D4EDE8] dark:divide-[#1B423F]">
                {res.theme_heatmap.map((row, idx) => (
                  <tr key={idx}>
                    <td className="px-3.5 py-2.5 font-semibold">{String(row.theme)}</td>
                    {res.series.map((s) => {
                      const val = Number(row[s.label] || 0);
                      const alpha = Math.min(0.85, Math.max(0.08, val / 60));
                      return (
                        <td key={s.analysis_id} className="px-3.5 py-2.5">
                          <span
                            className="inline-block px-3 py-1 rounded-lg font-bold"
                            style={{
                              backgroundColor: `rgba(139, 92, 246, ${alpha})`,
                              color: alpha > 0.45 ? "#fff" : "inherit",
                            }}
                          >
                            {val}%
                          </span>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
