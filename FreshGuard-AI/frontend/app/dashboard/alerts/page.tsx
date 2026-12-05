"use client";

import { FormEvent, useEffect, useState } from "react";
import { Bell, Check } from "lucide-react";
import { acknowledgeLifecycleAlert, fetchLifecycleAlerts, overrideInspectionDecision, resolveLifecycleAlert, type LifecycleAlert } from "@/lib/workflow-api";
import { getInspectionHistory } from "@/lib/api";
import { useAppState } from "@/components/AppProviders";
import type { Inspection } from "@/lib/types";

export default function AlertsPage() {
  const { user } = useAppState();
  const [alerts, setAlerts] = useState<LifecycleAlert[]>([]);
  const [reviews, setReviews] = useState<Inspection[]>([]);
  const [filter, setFilter] = useState("ALL");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = async () => {
    try {
      setAlerts(await fetchLifecycleAlerts());
      setReviews((await getInspectionHistory()).filter((item) => item.decision === "REVIEW"));
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load alerts."); }
  };
  // eslint-disable-next-line react-hooks/set-state-in-effect
  useEffect(() => { void load(); }, []);
  const acknowledge = async (alert: LifecycleAlert) => { if (!window.confirm("Acknowledge this alert?")) return; try { await acknowledgeLifecycleAlert(alert.alert_id); setNotice("Alert acknowledged."); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Could not acknowledge alert."); } };
  const resolve = async (alert: LifecycleAlert) => { if (!window.confirm("Resolve this alert?")) return; try { await resolveLifecycleAlert(alert.alert_id); setNotice("Alert resolved."); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Could not resolve alert."); } };
  const override = async (event: FormEvent<HTMLFormElement>, inspection: Inspection) => { event.preventDefault(); const values = new FormData(event.currentTarget); const decision = values.get("decision"); if (!window.confirm(`Record the authorized quality decision as ${decision}?`)) return; try { await overrideInspectionDecision(inspection.inspectionId, decision as "ACCEPT" | "REJECT", String(values.get("reason"))); setNotice(`Review decision recorded as ${decision}.`); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Decision override failed."); } };
  const filtered = alerts.filter((alert) => filter === "ALL" || alert.category === filter);
  const canOverride = ["ADMIN", "QUALITY_MANAGER"].includes(user.role);
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Monitoring</p><h1>Alerts</h1><p className="page-subtitle">Acknowledgement and resolution are separate from quality-review approval.</p></div></section>{error && <div className="inline-error">{error}</div>}{notice && <div className="saved-message">{notice}</div>}<section className="panel table-panel"><div className="table-toolbar"><select className="filter-select" value={filter} onChange={(e) => setFilter(e.target.value)}><option>ALL</option><option>QUALITY</option><option>TEMPERATURE</option><option>TRANSIT</option><option>DELIVERY</option></select></div><div className="table-wrap"><table><thead><tr><th>Type</th><th>Severity</th><th>Message</th><th>Time</th><th>Status</th><th>Action</th></tr></thead><tbody>{filtered.map((alert) => <tr key={alert.alert_id}><td>{alert.category}</td><td>{alert.severity}</td><td>{alert.message}</td><td>{new Date(alert.created_at).toLocaleString()}</td><td>{alert.is_resolved ? "Resolved" : alert.is_read ? "Acknowledged" : "Open"}</td><td>{!alert.is_read && <button className="table-action" onClick={() => void acknowledge(alert)}><Check size={14} /> Acknowledge</button>} {!alert.is_resolved && <button className="table-action" onClick={() => void resolve(alert)}>Resolve</button>}</td></tr>)}</tbody></table></div>{!filtered.length && <div className="empty-state"><Bell size={28} /><h3>No alerts</h3></div>}</section>{canOverride && reviews.length > 0 && <section className="panel workflow-form-wide"><h2>Quality review decisions</h2>{reviews.map((review) => <form key={review.inspectionId} onSubmit={(event) => void override(event, review)}><strong>{review.inspectionId} · {review.product}</strong><select name="decision"><option value="ACCEPT">Accept / approve</option><option value="REJECT">Reject</option></select><input required name="reason" placeholder="Recorded authorization reason" /><button className="button button-primary">Record decision</button></form>)}</section>}</div>;
}
