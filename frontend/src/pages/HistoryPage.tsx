import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, ExternalLink, FileClock, Search, Trash2 } from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import type { AnalysisData, GeneratedReport, UploadRecord } from "@/types";
import { EmptyState } from "@/components/common/EmptyState";

export const HistoryPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { t } = useAuth();
  const { notify } = useToast();

  const [uploads, setUploads] = useState<UploadRecord[]>([]);
  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [reports, setReports] = useState<GeneratedReport[]>([]);
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [loading, setLoading] = useState(true);

  const loadAll = () => {
    setLoading(true);
    Promise.all([
      api.get<UploadRecord[]>("/uploads"),
      api.get<AnalysisData[]>("/analysis"),
      api.get<GeneratedReport[]>("/reports"),
    ])
      .then(([uRes, aRes, rRes]) => {
        setUploads(uRes.data);
        setAnalyses(aRes.data);
        setReports(rRes.data);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const qLower = query.trim().toLowerCase();
  const filteredUploads = uploads.filter(
    (u) =>
      !qLower ||
      u.filename.toLowerCase().includes(qLower) ||
      (u.event_title || "").toLowerCase().includes(qLower)
  );
  const filteredAnalyses = analyses.filter(
    (a) =>
      !qLower ||
      a.event_title.toLowerCase().includes(qLower) ||
      a.filename.toLowerCase().includes(qLower)
  );

  const handleDownloadPdf = async (reportId: string, filename?: string) => {
    try {
      const res = await api.get(`/reports/${reportId}/download`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || `report_${reportId.slice(0, 8)}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      notify("Download failed", extractApiError(err), "error");
    }
  };

  const handleDeleteUpload = async (id: string) => {
    try {
      await api.delete(`/uploads/${id}`);
      notify("Upload deleted", "Associated feedback and analyses removed.", "info");
      loadAll();
    } catch (err) {
      notify("Delete failed", extractApiError(err), "error");
    }
  };

  const handleDeleteAnalysis = async (id: string) => {
    try {
      await api.delete(`/analysis/${id}`);
      notify("Analysis deleted", undefined, "info");
      loadAll();
    } catch (err) {
      notify("Delete failed", extractApiError(err), "error");
    }
  };

  const handleDeleteReport = async (id: string) => {
    try {
      await api.delete(`/reports/${id}`);
      notify("PDF report removed", undefined, "info");
      loadAll();
    } catch (err) {
      notify("Delete failed", extractApiError(err), "error");
    }
  };

  if (!loading && uploads.length === 0 && analyses.length === 0 && reports.length === 0) {
    return (
      <EmptyState
        icon={FileClock}
        title="No History Recorded Yet"
        description="Your uploaded files, AI analyses, and generated PDF reports will appear here with full delete and reopen controls."
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">{t("history_title")}</h1>
          <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
            Reopen past dashboards, download generated PDF reports, or securely delete uploaded files.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-[#5B7083] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("history_search_placeholder")}
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-white dark:bg-[#0C2220] text-xs"
          />
        </div>
      </div>

      {/* Generated PDF Reports */}
      <div className="dashboard-card p-6">
        <h2 className="font-bold text-base mb-4">Generated PDF Reports ({reports.length})</h2>
        {reports.length === 0 ? (
          <p className="text-xs text-[#5B7083]">No PDF reports generated yet.</p>
        ) : (
          <div className="space-y-2.5">
            {reports.map((r) => (
              <div
                key={r.report_id}
                className="flex flex-wrap items-center justify-between gap-3 p-3.5 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] text-xs"
              >
                <div>
                  <p className="font-bold">{r.filename || `Report ${r.report_id.slice(0, 8)}`}</p>
                  <p className="text-[#5B7083]">
                    Type: {r.report_type} • Lang: {r.language.toUpperCase()} • {new Date(r.generated_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleDownloadPdf(r.report_id, r.filename)}
                    className="px-3 py-1.5 rounded-lg bg-[#0D9488] text-white font-semibold flex items-center gap-1"
                  >
                    <Download className="w-3.5 h-3.5" /> Download
                  </button>
                  <button
                    onClick={() => handleDeleteReport(r.report_id)}
                    className="p-1.5 rounded-lg text-[#5B7083] hover:text-[#E35D6A]"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Completed Analyses */}
      <div className="dashboard-card p-6">
        <h2 className="font-bold text-base mb-4">Completed Analyses ({filteredAnalyses.length})</h2>
        <div className="space-y-2.5">
          {filteredAnalyses.map((a) => (
            <div
              key={a.analysis_id}
              className="flex flex-wrap items-center justify-between gap-3 p-3.5 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] text-xs"
            >
              <div>
                <p className="font-bold">
                  {a.event_title} {a.phase_name ? `— ${a.phase_name}` : ""}
                </p>
                <p className="text-[#5B7083]">
                  File: {a.filename} • {a.sentiment_results?.total || 0} responses • {new Date(a.created_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Link
                  to={`/dashboard/analysis?id=${a.analysis_id}`}
                  className="px-3 py-1.5 rounded-lg bg-[#0B5550] text-white font-semibold flex items-center gap-1"
                >
                  Open <ExternalLink className="w-3.5 h-3.5" />
                </Link>
                <button
                  onClick={() => handleDeleteAnalysis(a.analysis_id)}
                  className="p-1.5 rounded-lg text-[#5B7083] hover:text-[#E35D6A]"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Uploaded Files */}
      <div className="dashboard-card p-6">
        <h2 className="font-bold text-base mb-4">Uploaded Files ({filteredUploads.length})</h2>
        <div className="space-y-2.5">
          {filteredUploads.map((u) => (
            <div
              key={u.upload_id}
              className="flex flex-wrap items-center justify-between gap-3 p-3.5 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] text-xs"
            >
              <div>
                <p className="font-bold">
                  {u.filename} <span className="uppercase text-[#0D9488]">({u.file_type})</span>
                </p>
                <p className="text-[#5B7083]">
                  Event: {u.event_title || "—"} • Status: {u.processing_status} • Valid: {u.valid_count}/{u.row_count}
                </p>
              </div>
              <button
                onClick={() => handleDeleteUpload(u.upload_id)}
                className="p-1.5 rounded-lg text-[#5B7083] hover:text-[#E35D6A]"
                title="Delete uploaded file and its data"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
