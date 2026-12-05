"use client";

import { useEffect, useState } from "react";
import { BarChart3, Download, PackageCheck, ShieldCheck, Thermometer, Truck } from "lucide-react";
import DashboardCard from "@/components/DashboardCard";
import { downloadInspectionCsv, fetchAnalytics, fetchDeliveryAnalytics, fetchInspectionAnalytics } from "@/lib/workflow-api";

export default function AnalyticsPage() {
  const [metrics, setMetrics] = useState<Record<string, number>>({});
  const [inspections, setInspections] = useState<Array<{ date: string; decision: string; count: number; average_quality_score: number }>>([]);
  const [deliveries, setDeliveries] = useState<Array<{ status: string; count: number }>>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([fetchAnalytics(), fetchInspectionAnalytics(), fetchDeliveryAnalytics()])
      .then(([m, i, d]) => { setMetrics(m); setInspections(i); setDeliveries(d); })
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load analytics."));
  }, []);
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Backend performance data</p><h1>Analytics</h1><p className="page-subtitle">Metrics are computed from this warehouse&apos;s persisted records.</p></div><button className="button button-secondary" onClick={() => void downloadInspectionCsv()}><Download size={16} /> Export CSV</button></section>{error && <div className="inline-error">{error}</div>}<section className="stats-grid"><DashboardCard label="Total inspections" value={String(metrics.total_inspections || 0)} detail="Saved records" icon={BarChart3} /><DashboardCard label="Accepted" value={String(metrics.fresh_count || 0)} detail={`${metrics.fresh_rate || 0}% of inspections`} icon={ShieldCheck} tone="mint" /><DashboardCard label="Review" value={String(metrics.review_count || 0)} detail="Requires quality action" icon={PackageCheck} tone="amber" /><DashboardCard label="Rejected" value={String(metrics.rejected_count || 0)} detail={`${metrics.reject_rate || 0}% of inspections`} icon={Thermometer} tone="rose" /></section><section className="stats-grid"><DashboardCard label="Orders" value={String(metrics.total_orders || 0)} detail="Created" icon={PackageCheck} /><DashboardCard label="Packing complete" value={String(metrics.packing_completed || 0)} detail="Persisted records" icon={PackageCheck} tone="mint" /><DashboardCard label="In transit" value={String(metrics.in_transit || 0)} detail="Active dispatches" icon={Truck} tone="amber" /><DashboardCard label="Delivered" value={String(metrics.delivered || 0)} detail="Terminal deliveries" icon={ShieldCheck} tone="mint" /></section><section className="workflow-layout"><div className="panel table-panel"><div className="panel-heading"><h2>Inspection trends</h2></div><div className="table-wrap"><table><thead><tr><th>Date</th><th>Decision</th><th>Count</th><th>Average score</th></tr></thead><tbody>{inspections.map((row, i) => <tr key={`${row.date}-${row.decision}-${i}`}><td>{row.date}</td><td>{row.decision}</td><td>{row.count}</td><td>{row.average_quality_score}</td></tr>)}</tbody></table></div></div><div className="panel table-panel"><div className="panel-heading"><h2>Delivery states</h2></div><div className="table-wrap"><table><thead><tr><th>Status</th><th>Count</th></tr></thead><tbody>{deliveries.map((row) => <tr key={row.status}><td>{row.status}</td><td>{row.count}</td></tr>)}</tbody></table></div></div></section></div>;
}
