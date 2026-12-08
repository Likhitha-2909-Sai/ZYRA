import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Loader2,
  Play,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import type { UploadPreview, UploadRecord } from "@/types";
import { AnalysisVisualizer } from "@/components/upload/AnalysisVisualizer";

const ACCEPTED_EXTS = [".csv", ".xls", ".xlsx", ".pdf", ".docx"];
const ACTIVE_UPLOAD_KEY = "zyra_active_upload";

export const UploadPage: React.FC = () => {
  const { notify } = useToast();
  const { language, t } = useAuth();
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [eventName, setEventName] = useState("");
  const [phaseName, setPhaseName] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadStatusText, setUploadStatusText] = useState("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);

  const mountedRef = useRef(true);
  const [activeMeta, setActiveMeta] = useState<{ eventName: string; fileName: string } | null>(null);

  // Only shown if auto-detected column mapping is ambiguous and needs user confirmation
  const [ambiguousPreview, setAmbiguousPreview] = useState<UploadPreview | null>(null);
  const [mapping, setMapping] = useState<Record<string, string | boolean>>({});

  const pollUploadUntilDone = async (uploadId: string, meta?: { eventName: string; fileName: string }) => {
    if (meta) {
      sessionStorage.setItem(ACTIVE_UPLOAD_KEY, JSON.stringify({ uploadId, ...meta }));
      setActiveMeta(meta);
    }
    let pollFailures = 0;
    while (mountedRef.current) {
      await new Promise((r) => setTimeout(r, 2000));
      if (!mountedRef.current) return;
      let up: UploadRecord;
      try {
        const statusRes = await api.get<UploadPreview>(`/uploads/${uploadId}?include_preview=false`);
        up = statusRes.data.upload;
        pollFailures = 0;
      } catch (err) {
        pollFailures += 1;
        if (pollFailures >= 5) {
          throw err;
        }
        setUploadStatusText("Reconnecting to ZYRA analysis worker...");
        continue;
      }
      if (up.processing_status === "completed" && up.latest_analysis_id) {
        sessionStorage.removeItem(ACTIVE_UPLOAD_KEY);
        notify("AI Analysis Complete!", "Opening ZYRA Analysis Dashboard.", "success");
        navigate(`/dashboard/analysis?id=${up.latest_analysis_id}`);
        return;
      }
      if (up.processing_status === "failed") {
        sessionStorage.removeItem(ACTIVE_UPLOAD_KEY);
        throw new Error(up.error_message || "Analysis failed during background processing.");
      }
      setUploadStatusText(up.progress_message || `Analyzing ${up.valid_count} responses with ZYRA AI...`);
    }
  };

  useEffect(() => {
    mountedRef.current = true;
    const resumeActive = async () => {
      try {
        const savedRaw = sessionStorage.getItem(ACTIVE_UPLOAD_KEY);
        let resumeId = savedRaw ? (JSON.parse(savedRaw) as { uploadId: string; eventName: string; fileName: string }) : null;
        if (!resumeId) {
          const listRes = await api.get<UploadRecord[]>("/uploads");
          const active = listRes.data.find((u) => u.processing_status === "processing");
          if (active) {
            resumeId = {
              uploadId: active.upload_id,
              eventName: active.event_title || "Workshop Feedback",
              fileName: active.filename,
            };
          }
        }
        if (resumeId && mountedRef.current) {
          setBusy(true);
          setUploadStatusText("Resuming active background analysis...");
          await pollUploadUntilDone(resumeId.uploadId, {
            eventName: resumeId.eventName,
            fileName: resumeId.fileName,
          });
        }
      } catch (err) {
        sessionStorage.removeItem(ACTIVE_UPLOAD_KEY);
        if (mountedRef.current) {
          notify("Analysis update", extractApiError(err), "info");
        }
      } finally {
        if (mountedRef.current) setBusy(false);
      }
    };
    resumeActive();
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const selectSingleFile = (incoming: FileList | File[]) => {
    const list = Array.from(incoming);
    if (list.length === 0) return;
    if (list.length > 1) {
      notify(
        "Single file only",
        "Upload Feedback accepts only ONE file at a time. To upload multiple files, use Comparison Reports.",
        "error"
      );
      return;
    }
    const f = list[0];
    const lower = f.name.toLowerCase();
    if (!ACCEPTED_EXTS.some((ext) => lower.endsWith(ext))) {
      notify("Unsupported file type", `${f.name} is not CSV, XLS, XLSX, PDF, or DOCX.`, "error");
      return;
    }
    setSelectedFile(f);
    setUploadStatusText("Ready");
    setAmbiguousPreview(null);
  };

  const confirmAndRun = async (uploadId: string, mapPayload: Record<string, string | boolean>) => {
    const meta = {
      eventName: eventName.trim() || "Workshop Feedback",
      fileName: selectedFile?.name || "feedback_dataset",
    };
    setActiveMeta(meta);
    sessionStorage.setItem(ACTIVE_UPLOAD_KEY, JSON.stringify({ uploadId, ...meta }));

    const confirmRes = await api.post(`/uploads/${uploadId}/confirm`, {
      response_column: mapPayload.response_column,
      question_column: mapPayload.question_column || null,
      participant_name_column: mapPayload.participant_name_column || null,
      participant_email_column: mapPayload.participant_email_column || null,
      language_column: mapPayload.language_column || null,
      date_column: mapPayload.date_column || null,
      deduplicate_exact: true,
    });

    setUploadStatusText(`${confirmRes.data.valid_count} valid responses preprocessed. Starting AI pipeline...`);
    const runRes = await api.post(`/analysis/${uploadId}/run?async_mode=true`, {
      target_language: language || "en",
    });

    if (runRes.data.analysis_id) {
      sessionStorage.removeItem(ACTIVE_UPLOAD_KEY);
      notify("AI Analysis Complete!", "Opening ZYRA Analysis Dashboard.", "success");
      navigate(`/dashboard/analysis?id=${runRes.data.analysis_id}`);
      return;
    }

    await pollUploadUntilDone(uploadId, meta);
  };

  const handleAnalyzeFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!eventName.trim()) {
      notify("Event name required", "Please enter an event or workshop name first.", "error");
      return;
    }
    if (!selectedFile) {
      notify("File required", "Please select one feedback file.", "error");
      return;
    }

    const form = new FormData();
    form.append("files", selectedFile);
    form.append("new_event_title", eventName.trim());
    form.append("new_event_type", "Workshop");
    if (phaseName.trim()) {
      form.append("new_phase_name", phaseName.trim());
    }

    setBusy(true);
    setActiveMeta({
      eventName: eventName.trim() || "Workshop Feedback",
      fileName: selectedFile.name,
    });
    setUploadStatusText("Uploading & parsing dataset...");
    try {
      const res = await api.post<UploadPreview[]>("/uploads", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const first = res.data[0];
      const suggested: Record<string, string | boolean> = {
        response_column: String(first.suggested_mapping.response_column || ""),
        question_column: String(first.suggested_mapping.question_column || ""),
        participant_name_column: String(first.suggested_mapping.participant_name_column || ""),
        participant_email_column: String(first.suggested_mapping.participant_email_column || ""),
        language_column: String(first.suggested_mapping.language_column || ""),
        date_column: String(first.suggested_mapping.date_column || ""),
        deduplicate_exact: true,
      };

      if (first.mapping_ambiguous || !suggested.response_column) {
        setAmbiguousPreview(first);
        setMapping(suggested);
        setUploadStatusText("Please select the feedback column below");
        notify("Verify column", "Could not auto-detect the feedback column—please select it below.", "info");
        setBusy(false);
        return;
      }

      await confirmAndRun(first.upload.upload_id, suggested);
    } catch (err) {
      setUploadStatusText("Analysis failed");
      notify("Analysis failed", extractApiError(err), "error");
    } finally {
      setBusy(false);
    }
  };

  const handleAmbiguousConfirm = async () => {
    if (!ambiguousPreview || !mapping.response_column) return;
    setBusy(true);
    try {
      await confirmAndRun(ambiguousPreview.upload.upload_id, mapping);
    } catch (err) {
      notify("Analysis failed", extractApiError(err), "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl font-extrabold">{t("upload_title")}</h1>
        <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-1">
          {t("upload_subtitle")}
        </p>
      </div>

      {busy && (
        <AnalysisVisualizer
          eventName={activeMeta?.eventName || eventName || "Workshop Feedback"}
          fileName={activeMeta?.fileName || selectedFile?.name || "Uploaded Dataset"}
          statusText={uploadStatusText}
        />
      )}

      <form onSubmit={handleAnalyzeFeedback} className={`dashboard-card p-6 sm:p-8 space-y-6 ${busy ? "hidden" : ""}`}>
        {/* 1) Enter Event Name */}
        <div className="space-y-3">
          <label className="block text-sm font-bold text-[#0F172A] dark:text-white">
            {t("step_event_name")} <span className="text-[#E35D6A]">*</span>
          </label>
          <div className="grid sm:grid-cols-3 gap-3">
            <input
              type="text"
              required
              value={eventName}
              onChange={(e) => setEventName(e.target.value)}
              placeholder={t("event_name_placeholder")}
              className="sm:col-span-2 px-4 py-3 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm focus:outline-none focus:ring-2 focus:ring-[#0D9488]"
            />
            <input
              type="text"
              value={phaseName}
              onChange={(e) => setPhaseName(e.target.value)}
              placeholder="Phase (Optional, e.g., Phase 1)"
              className="px-4 py-3 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm focus:outline-none focus:ring-2 focus:ring-[#0D9488]"
            />
          </div>
        </div>

        {/* 2) Upload File (Single File Only) */}
        <div className="space-y-3">
          <label className="block text-sm font-bold text-[#0F172A] dark:text-white">
            {t("step_upload_file")} <span className="text-[#E35D6A]">*</span>
          </label>
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              selectSingleFile(e.dataTransfer.files);
            }}
            className={`p-8 rounded-2xl border-2 border-dashed transition text-center ${
              dragging ? "border-[#0D9488] bg-[#0D9488]/5" : "border-[#CBE7E1] dark:border-[#1B423F] bg-[#F4FCFA]/60 dark:bg-[#071615]/60"
            }`}
          >
            <div className="w-12 h-12 rounded-2xl bg-[#DDF7F2] text-[#0D7A72] flex items-center justify-center mx-auto mb-3">
              <UploadCloud className="w-6 h-6" />
            </div>
            <p className="text-sm font-bold">Drag &amp; drop ONE feedback file here</p>
            <p className="text-xs text-[#5B7083] mt-1">CSV, XLS, XLSX, PDF, DOCX • Any dataset size accepted</p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xls,.xlsx,.pdf,.docx"
              onChange={(e) => e.target.files && selectSingleFile(e.target.files)}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="mt-4 px-5 py-2.5 rounded-xl bg-[#0B5550] text-white text-xs font-semibold hover:bg-[#0D7A72] transition"
            >
              {t("browse_single_file")}
            </button>

            {selectedFile && (
              <div className="mt-5 max-w-lg mx-auto flex items-center justify-between px-4 py-3 rounded-xl bg-white dark:bg-[#0C2220] border border-[#D4EDE8] dark:border-[#1B423F] text-xs">
                <div className="flex items-center gap-2.5 truncate">
                  <FileText className="w-4 h-4 text-[#0D9488] shrink-0" />
                  <span className="font-semibold truncate">{selectedFile.name}</span>
                  <span className="text-[#5B7083]">({(selectedFile.size / 1024).toFixed(1)} KB)</span>
                  {uploadStatusText && (
                    <span className="px-2 py-0.5 rounded-full bg-[#DDF7F2] text-[#0D7A72] font-semibold">
                      {uploadStatusText}
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedFile(null);
                    setUploadStatusText("");
                    setAmbiguousPreview(null);
                    if (fileInputRef.current) fileInputRef.current.value = "";
                  }}
                  className="text-[#5B7083] hover:text-[#E35D6A]"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
        </div>

        {/* 3) Analysis Button */}
        <div className="pt-2">
          <button
            type="submit"
            disabled={busy || !eventName.trim() || !selectedFile}
            className="w-full py-3.5 rounded-2xl bg-electric-gradient text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-teal-600/25 disabled:opacity-45"
          >
            {busy ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> {t("analyzing_progress")}
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" /> {t("analyze_button")} <Play className="w-3.5 h-3.5" />
              </>
            )}
          </button>
        </div>
      </form>

      {/* Ambiguous Column Fallback (Only shown when automatic column detection needs confirmation) */}
      {ambiguousPreview && (
        <div className="dashboard-card p-6 space-y-4">
          <div className="flex items-center gap-2 text-amber-600 text-xs font-semibold">
            <AlertTriangle className="w-4 h-4" />
            Please select which column contains the open-ended feedback responses:
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">Feedback / Response Column *</label>
              <select
                value={String(mapping.response_column || "")}
                onChange={(e) => setMapping((p) => ({ ...p, response_column: e.target.value }))}
                className="w-full px-3 py-2 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-xs"
              >
                {ambiguousPreview.columns.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5">Question Column (Optional)</label>
              <select
                value={String(mapping.question_column || "")}
                onChange={(e) => setMapping((p) => ({ ...p, question_column: e.target.value }))}
                className="w-full px-3 py-2 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-xs"
              >
                <option value="">-- Optional --</option>
                {ambiguousPreview.columns.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={handleAmbiguousConfirm}
            className="px-6 py-2.5 rounded-xl bg-electric-gradient text-white text-xs font-semibold flex items-center gap-2"
          >
            <CheckCircle2 className="w-4 h-4" /> Confirm &amp; {t("analyze_button")}
          </button>
        </div>
      )}
    </div>
  );
};
