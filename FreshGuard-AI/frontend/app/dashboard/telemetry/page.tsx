"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Thermometer } from "lucide-react";
import { addDemoTemperature, addDemoTransitEvent, fetchDispatches, fetchLifecycleAlerts, fetchDeliveryHistory, type DispatchRecord, type DeliveryHistory, type LifecycleAlert } from "@/lib/workflow-api";
import { useAppState } from "@/components/AppProviders";

export default function TelemetryPage() {
  const { user } = useAppState();
  const canViewTelemetry = ["ADMIN", "QUALITY_MANAGER", "DISPATCH_MANAGER", "RIDER"].includes(user.role);
  const canRecordTelemetry = ["ADMIN", "DISPATCH_MANAGER", "RIDER"].includes(user.role);
  const canViewAlerts = user.role !== "RIDER";
  const [dispatches, setDispatches] = useState<DispatchRecord[]>([]);
  const [history, setHistory] = useState<DeliveryHistory | null>(null);
  const [alerts, setAlerts] = useState<LifecycleAlert[]>([]);
  const [selected, setSelected] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = useCallback(async () => {
    if (!canViewTelemetry) return;
    try {
      const [d, a] = await Promise.all([
        fetchDispatches(),
        canViewAlerts ? fetchLifecycleAlerts() : Promise.resolve([]),
      ]);
      setDispatches(d);
      setAlerts(a.filter((item) => ["TEMPERATURE", "TRANSIT"].includes(item.category)));
      setSelected((current) => current || d[0]?.dispatch_id || "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load telemetry.");
    }
  }, [canViewAlerts, canViewTelemetry]);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => { void load(); });
    return () => window.cancelAnimationFrame(frame);
  }, [load]);
  useEffect(() => { if (selected) fetchDeliveryHistory(selected).then(setHistory).catch((e) => setError(e instanceof Error ? e.message : "Could not load history.")); }, [selected]);
  const addTemperature = async (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); if (!selected) return; if (!window.confirm("Record this DEMO/SIMULATED temperature reading?")) return; const values = new FormData(event.currentTarget); try { await addDemoTemperature(selected, Number(values.get("temperature"))); setNotice("DEMO temperature reading recorded."); await fetchDeliveryHistory(selected).then(setHistory); } catch (e) { setError(e instanceof Error ? e.message : "Temperature record failed."); } };
  const addEvent = async (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); if (!selected) return; if (!window.confirm("Record this DEMO/SIMULATED transit event?")) return; const values = new FormData(event.currentTarget); try { await addDemoTransitEvent(selected, String(values.get("event_type")), String(values.get("description")), Number(values.get("magnitude"))); setNotice("DEMO transit event recorded."); await fetchDeliveryHistory(selected).then(setHistory); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Transit event failed."); } };
  if (!canViewTelemetry) {
    return <section className="panel"><h1>Telemetry unavailable</h1><p>Your role does not have access to delivery telemetry.</p></section>;
  }
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Transit monitoring</p><h1>Temperature & Transit</h1><p className="page-subtitle">DEMO/SIMULATED readings only until physical sensors are verified.</p></div></section>{error && <div className="inline-error">{error}</div>} {notice && <div className="saved-message">{notice}</div>}<section className="panel workflow-toolbar"><label>Dispatch<select value={selected} onChange={(e) => setSelected(e.target.value)}><option value="">Select dispatch</option>{dispatches.map((d) => <option key={d.dispatch_id} value={d.dispatch_id}>{d.dispatch_id} · {d.order_number}</option>)}</select></label></section><section className="workflow-layout"><div className="panel table-panel"><div className="panel-heading"><div><p className="eyebrow">DEMO / SIMULATED</p><h2>Temperature history</h2></div></div><div className="table-wrap"><table><thead><tr><th>Temperature</th><th>Allowed range</th><th>Status</th><th>Source</th><th>Time</th></tr></thead><tbody>{history?.temperatures.map((r, i) => <tr key={`${r.reading_id || i}-${r.created_at}`}><td className="strong-cell">{r.temperature_c}°C</td><td>{r.minimum_c}–{r.maximum_c}°C</td><td>{r.status}</td><td>{r.source}</td><td>{new Date(r.created_at).toLocaleString()}</td></tr>)}</tbody></table></div><div className="panel-heading"><div><p className="eyebrow">Transit integrity</p><h2>Handling events</h2></div></div><div className="table-wrap"><table><thead><tr><th>Event</th><th>Severity</th><th>Description</th><th>Source</th><th>Time</th></tr></thead><tbody>{history?.events.map((r) => <tr key={r.event_id}><td>{r.event_type}</td><td>{r.severity}</td><td>{r.description}</td><td>{r.source}</td><td>{new Date(r.created_at).toLocaleString()}</td></tr>)}</tbody></table></div></div><div className="panel workflow-form">{canRecordTelemetry ? <><h2>Record DEMO data</h2><form onSubmit={addTemperature}><label>Temperature °C<input required name="temperature" type="number" step="0.1" defaultValue="5" /></label><button className="button button-primary full-width"><Thermometer size={16} /> Add demo reading</button></form><form onSubmit={addEvent} className="demo-event-form"><select name="event_type"><option>SHOCK</option><option>TILT</option><option>VIBRATION</option><option>SUDDEN_MOVEMENT</option><option>DELAY</option></select><input required name="description" placeholder="Event description" /><input name="magnitude" type="number" min="0" step="0.1" defaultValue="1" /><button className="button button-secondary full-width">Add demo transit event</button></form></> : <p>Quality managers have read-only access to temperature and transit observations.</p>}<div className="form-divider" /><h3>Active alerts</h3>{alerts.map((a) => <p key={a.alert_id} className="alert-list-item"><strong>{a.category} · {a.severity}</strong><span>{a.message}</span></p>)}</div></section></div>;
}
