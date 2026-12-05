"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Truck } from "lucide-react";
import { createDispatch, fetchDispatches, fetchEligibleDispatchOrders, fetchRiders, updateDispatchStatus, type DispatchRecord, type EligibleDispatchOrder, type WarehouseRider } from "@/lib/workflow-api";
import { useAppState } from "@/components/AppProviders";

export default function DeliveriesPage() {
  const { user } = useAppState();
  const canDispatch = ["ADMIN", "DISPATCH_MANAGER"].includes(user.role);
  const canViewDeliveries = canDispatch || user.role === "RIDER";
  const [dispatches, setDispatches] = useState<DispatchRecord[]>([]);
  const [eligible, setEligible] = useState<EligibleDispatchOrder[]>([]);
  const [riders, setRiders] = useState<WarehouseRider[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = useCallback(async () => {
    if (!canViewDeliveries) return;
    try {
      const [dispatchRows, eligibleRows, riderRows] = await Promise.all([
        fetchDispatches(),
        canDispatch ? fetchEligibleDispatchOrders() : Promise.resolve([]),
        canDispatch ? fetchRiders() : Promise.resolve([]),
      ]);
      setDispatches(dispatchRows);
      setEligible(eligibleRows);
      setRiders(riderRows.filter((item) => item.availability === "AVAILABLE"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load deliveries.");
    }
  }, [canDispatch, canViewDeliveries]);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => { void load(); });
    return () => window.cancelAnimationFrame(frame);
  }, [load]);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    if (!window.confirm("Create this dispatch and assign the selected rider?")) return;
    setError("");
    setNotice("");
    try {
      const expectedDelivery = values.get("expected_delivery_at");
      await createDispatch({
        order_id: values.get("order_id"),
        rider_id: values.get("rider_id"),
        route: values.get("route") || undefined,
        priority: values.get("priority"),
        expected_delivery_at: expectedDelivery ? new Date(String(expectedDelivery)).toISOString() : undefined,
      });
      setNotice("Dispatch created and rider assigned.");
      form.reset();
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Dispatch could not be created.");
    }
  };
  const update = async (dispatch: DispatchRecord, status: string) => {
    if (["DELIVERED", "FAILED", "CANCELLED"].includes(status) && !window.confirm(`Mark dispatch ${dispatch.dispatch_id} as ${status}? This releases the rider when supported by the backend.`)) return;
    try { await updateDispatchStatus(dispatch.dispatch_id, status); setNotice(`Dispatch moved to ${status}.`); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Status update failed."); } };
  if (!canViewDeliveries) {
    return <section className="panel"><h1>Deliveries unavailable</h1><p>Your role does not have access to delivery records.</p></section>;
  }
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Dispatch and delivery</p><h1>Deliveries</h1><p className="page-subtitle">Create dispatches and follow valid backend status transitions.</p></div></section>{error && <div className="inline-error">{error}</div>}{notice && <div className="saved-message">{notice}</div>}<section className="workflow-layout"><div className="panel table-panel"><div className="panel-heading"><div><p className="eyebrow">Live records</p><h2>Dispatches</h2></div></div><div className="table-wrap"><table><thead><tr><th>Dispatch</th><th>Order</th><th>Rider</th><th>Status</th><th>Expected delivery</th><th>Next status</th></tr></thead><tbody>{dispatches.map((d) => {
    const next = d.status === "ASSIGNED" ? ["DISPATCHED", "CANCELLED"] : d.status === "DISPATCHED" ? ["IN_TRANSIT", "DELAYED", "CANCELLED"] : d.status === "IN_TRANSIT" ? ["DELAYED", "DELIVERED", "FAILED"] : d.status === "DELAYED" ? ["IN_TRANSIT", "DELIVERED", "FAILED", "CANCELLED"] : [];
    const canUpdate = ["ADMIN", "DISPATCH_MANAGER", "RIDER"].includes(user.role);
    return <tr key={d.dispatch_id}><td className="strong-cell">{d.dispatch_id}</td><td>{d.order_number}{d.order_id && <small className="cell-meta">{d.order_id}</small>}</td><td>{d.rider_name}</td><td>{d.status}</td><td>{d.expected_delivery_at ? new Date(d.expected_delivery_at).toLocaleString() : "Not provided"}</td><td>{canUpdate && next.map((status) => <button key={status} className="table-action" onClick={() => void update(d, status)}>{status}</button>)}</td></tr>;
  })}</tbody></table></div>{!dispatches.length && <div className="empty-state"><Truck size={28} /><h3>No dispatch records</h3></div>}</div>{canDispatch && <form className="panel workflow-form" onSubmit={submit}><h2>Create dispatch</h2><select required name="order_id"><option value="">Eligible order</option>{eligible.map((o) => <option key={o.order_id} value={o.order_id}>{o.order_number}</option>)}</select><select required name="rider_id"><option value="">Available rider</option>{riders.map((r) => <option key={r.rider_id} value={r.rider_id}>{r.name}</option>)}</select><input name="route" placeholder="Route (optional)" /><select name="priority"><option>NORMAL</option><option>LOW</option><option>HIGH</option><option>URGENT</option></select><label>Expected delivery time<input name="expected_delivery_at" type="datetime-local" /></label><button className="button button-primary full-width">Assign and dispatch</button></form>}</section></div>;
}
