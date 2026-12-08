import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Bot,
  CalendarDays,
  ChevronRight,
  Database,
  FileSpreadsheet,
  GitCompare,
  Layers,
  MessageSquareText,
  UploadCloud,
} from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import type { AnalysisData, UploadRecord, WorkshopEvent } from "@/types";
import { EmptyState } from "@/components/common/EmptyState";

export const OverviewPage: React.FC = () => {
  const { profile, t } = useAuth();
  const [events, setEvents] = useState<WorkshopEvent[]>([]);
  const [uploads, setUploads] = useState<UploadRecord[]>([]);
  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<WorkshopEvent[]>("/events"),
      api.get<UploadRecord[]>("/uploads"),
      api.get<AnalysisData[]>("/analysis"),
    ])
      .then(([ev, up, an]) => {
        setEvents(ev.data);
        setUploads(up.data);
        setAnalyses(an.data);
      })
      .finally(() => setLoading(false));
  }, []);

  const totalResponses = analyses.reduce((acc, a) => acc + (a.sentiment_results?.total || 0), 0);
  const totalThemes = analyses.reduce((acc, a) => acc + (a.theme_results?.length || 0), 0);
  const displayName = profile?.display_name || profile?.email?.split("@")[0] || "Organizer";

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#0F172A] dark:text-white">
            {t("welcome_back")}, {displayName}!
          </h1>
          <p className="text-sm text-[#5B7083] dark:text-[#99F6E4]/80 mt-1">
            {t("overview_subtitle")}
          </p>
        </div>
        <Link
          to="/dashboard/upload"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-electric-gradient text-white font-semibold text-sm shadow-lg shadow-teal-600/20 hover:opacity-95 shrink-0"
        >
          <UploadCloud className="w-4 h-4" /> {t("nav_upload")}
        </Link>
      </div>

      {/* Real Workspace KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: t("total_workshops"),
            value: loading ? "…" : events.length,
            icon: CalendarDays,
            iconBg: "bg-[#DDF7F2] text-[#0D7A72]",
          },
          {
            label: t("datasets_uploaded"),
            value: loading ? "…" : uploads.length,
            icon: Database,
            iconBg: "bg-[#E0F2FE] text-[#0284C7]",
          },
          {
            label: t("responses_analyzed"),
            value: loading ? "…" : totalResponses,
            icon: MessageSquareText,
            iconBg: "bg-[#EDE9FE] text-[#6D28D9]",
          },
          {
            label: t("themes_discovered"),
            value: loading ? "…" : totalThemes,
            icon: Layers,
            iconBg: "bg-[#FEF3C7] text-[#D97706]",
          },
        ].map((stat) => (
          <div key={stat.label} className="dashboard-card p-5 flex items-center gap-4">
            <div className={`w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 ${stat.iconBg}`}>
              <stat.icon className="w-6 h-6" />
            </div>
            <div>
              <p className="text-xs font-medium text-[#5B7083] dark:text-[#99F6E4]/80">{stat.label}</p>
              <p className="text-2xl sm:text-3xl font-extrabold mt-0.5 text-[#0F172A] dark:text-white">{stat.value}</p>
            </div>
          </div>
        ))}
      </div>

      {!loading && analyses.length === 0 ? (
        <EmptyState
          icon={BarChart3}
          title="No Feedback Analyses Yet"
          description="Upload a CSV, Excel, PDF, or Word document containing open-ended workshop feedback to unlock sentiment, theme, and complaint charts."
          action={
            <Link
              to="/dashboard/upload"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm"
            >
              {t("upload_new_dataset")} <ArrowRight className="w-4 h-4" />
            </Link>
          }
        />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 dashboard-card p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">{t("recent_activity")}</h2>
              <Link to="/dashboard/analysis" className="text-xs font-semibold text-[#0D9488] hover:underline inline-flex items-center gap-1">
                {t("view_all")} <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            <div className="space-y-3">
              {analyses.slice(0, 5).map((a) => (
                <Link
                  key={a.analysis_id}
                  to={`/dashboard/analysis?id=${a.analysis_id}`}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-2xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F8FEFC] dark:bg-[#071615] hover:border-[#0D9488] transition"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-[#DDF7F2] text-[#0D7A72] flex items-center justify-center shrink-0">
                      <FileSpreadsheet className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="font-bold text-sm">
                        {a.event_title} {a.phase_name ? `— ${a.phase_name}` : ""}
                      </p>
                      <p className="text-xs text-[#5B7083] mt-0.5">
                        {a.filename} • {a.sentiment_results?.total || 0} responses • {a.theme_results?.length || 0} themes
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 text-xs font-semibold">
                    <span className="px-3 py-1 rounded-full bg-[#DDF7F2] text-[#0D7A72]">
                      {a.sentiment_results?.percentages?.positive ?? 0}% {t("positive")}
                    </span>
                    <span className="px-3 py-1 rounded-full bg-[#FFE4E6] text-[#E11D48]">
                      {a.sentiment_results?.percentages?.negative ?? 0}% {t("negative")}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          </div>

          <div className="dashboard-card p-6 space-y-3">
            <h2 className="font-bold text-lg mb-2">{t("quick_actions")}</h2>
            {[
              {
                to: "/dashboard/upload",
                icon: UploadCloud,
                iconBg: "bg-[#E0F2FE] text-[#0284C7]",
                title: t("upload_new_dataset"),
                sub: "Single CSV, Excel, PDF, or DOCX",
              },
              {
                to: "/dashboard/comparisons",
                icon: GitCompare,
                iconBg: "bg-[#EDE9FE] text-[#6D28D9]",
                title: t("compare_workshops"),
                sub: "Upload 2+ files with motive",
              },
              {
                to: "/dashboard/assistant",
                icon: Bot,
                iconBg: "bg-[#DDF7F2] text-[#0D7A72]",
                title: t("ask_zyra_ai"),
                sub: "Chat & voice exploration",
              },
            ].map((act) => (
              <Link
                key={act.to}
                to={act.to}
                className="flex items-center justify-between p-3.5 rounded-xl bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F] hover:border-[#0D9488] transition"
              >
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${act.iconBg}`}>
                    <act.icon className="w-5 h-5" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold">{act.title}</p>
                    <p className="text-xs text-[#5B7083]">{act.sub}</p>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-[#5B7083]" />
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
