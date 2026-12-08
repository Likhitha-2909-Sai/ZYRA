import React, { useEffect, useState } from "react";
import { AlertOctagon } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/services/api";
import type { AnalysisData } from "@/types";
import { ChartCard } from "@/components/charts/ChartCard";
import { EmptyState } from "@/components/common/EmptyState";

const SEV_COLOR: Record<string, string> = {
  high: "#E35D6A",
  medium: "#E59838",
  low: "#8B8BA7",
};

export const ComplaintsPage: React.FC = () => {
  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<AnalysisData[]>("/analysis")
      .then((res) => {
        setAnalyses(res.data);
        if (res.data.length > 0) setSelectedId(res.data[0].analysis_id);
      })
      .catch((err) => setError(err?.message || "Failed to load complaints"))
      .finally(() => setLoading(false));
  }, []);

  const current = analyses.find((a) => a.analysis_id === selectedId);
  const complaints = current?.complaint_results || [];

  if (loading) {
    return (
      <div className="dashboard-card p-10 text-center text-sm text-[#5B7083]">
        Loading complaint analysis...
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-card p-6 text-sm text-[#E35D6A]">
        Failed to load complaints: {error}
      </div>
    );
  }

  if (!loading && analyses.length === 0) {
    return (
      <EmptyState
        icon={AlertOctagon}
        title="No Complaint Analysis Yet"
        description="Upload feedback and run an analysis to uncover recurring participant complaints ranked by severity and frequency."
      />
    );
  }

  const severityCounts = [
    { name: "High", value: complaints.filter((c) => c.severity === "high").length, color: "#E35D6A" },
    { name: "Medium", value: complaints.filter((c) => c.severity === "medium").length, color: "#E59838" },
    { name: "Low", value: complaints.filter((c) => c.severity === "low").length, color: "#8B8BA7" },
  ].filter((x) => x.value > 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">Complaint &amp; Issue Analysis</h1>
          <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-0.5">
            Recurring dissatisfaction patterns ranked by severity and number of affected responses.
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

      {complaints.length === 0 ? (
        <EmptyState
          icon={AlertOctagon}
          title="No Recurring Complaints Identified"
          description="No recurring negative patterns were detected in this dataset."
        />
      ) : (
        <>
          <div className="grid lg:grid-cols-2 gap-6">
            <ChartCard title="Complaint Frequency" subtitle="Affected participant count per recurring issue">
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={complaints.slice(0, 8)} layout="vertical" margin={{ left: 25 }}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="title" width={155} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="affected_count" radius={[0, 8, 8, 0]}>
                    {complaints.slice(0, 8).map((c, idx) => (
                      <Cell key={idx} fill={SEV_COLOR[c.severity] || "#E35D6A"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Complaint Priority Distribution" subtitle="Breakdown by severity level">
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie data={severityCounts} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} label>
                    {severityCounts.map((s) => (
                      <Cell key={s.name} fill={s.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <div className="space-y-4">
            {complaints.map((c, idx) => (
              <div key={idx} className="dashboard-card p-5 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <span
                      className={`text-[11px] font-bold uppercase px-2.5 py-0.5 rounded-full ${
                        c.severity === "high"
                          ? "bg-[#E35D6A]/15 text-[#E35D6A]"
                          : c.severity === "medium"
                          ? "bg-amber-500/15 text-amber-600"
                          : "bg-slate-400/15 text-[#8B8BA7]"
                      }`}
                    >
                      {c.severity} severity
                    </span>
                    <h3 className="font-bold text-base">{c.title}</h3>
                  </div>
                  <span className="text-xs font-semibold text-[#5B7083]">
                    {c.affected_count} affected • {c.category}
                  </span>
                </div>
                <p className="text-sm text-[#5B7083] dark:text-[#D5CCF0]">{c.description}</p>
                {(c.supporting_feedback || []).length > 0 && (
                  <div className="pt-2 space-y-1.5">
                    {c.supporting_feedback.slice(0, 3).map((q, i) => (
                      <p key={i} className="text-xs italic px-3 py-2 rounded-xl bg-[#F4FCFA] dark:bg-[#071615]">
                        &ldquo;{q}&rdquo;
                      </p>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};
