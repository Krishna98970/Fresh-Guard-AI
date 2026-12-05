"use client";

import { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { downloadInspectionCsv, fetchReportSummary } from "@/lib/workflow-api";

export default function ReportsPage() {
  const [summary, setSummary] = useState<Record<string, number>>({});
  const [error, setError] = useState("");
  useEffect(() => { fetchReportSummary().then(setSummary).catch((e) => setError(e instanceof Error ? e.message : "Could not load report summary.")); }, []);
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Operational exports</p><h1>Inspection reports</h1><p className="page-subtitle">Values come directly from persisted warehouse inspection records.</p></div><button className="button button-primary" onClick={() => void downloadInspectionCsv()}><Download size={16} /> Export CSV</button></section>{error && <div className="inline-error">{error}</div>}<section className="panel report-card"><div className="report-card-top"><span className="report-icon"><FileText size={20} /></span></div><h2>Inspection summary</h2><div className="report-metrics"><div><span>Total inspections</span><strong>{summary.total_inspections || 0}</strong></div><div><span>Fresh / Accepted</span><strong className="green-text">{summary.fresh || 0}</strong></div><div><span>Review</span><strong className="amber-text">{summary.review || 0}</strong></div><div><span>Rejected</span><strong className="red-text">{summary.rejected || 0}</strong></div><div><span>Average score</span><strong>{summary.average_score || 0}</strong></div></div></section></div>;
}
