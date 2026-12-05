"use client";

import { useCallback, useEffect, useState } from "react";
import { Boxes, CheckCircle2 } from "lucide-react";
import { fetchOrders, fetchPacking, updatePacking, type PackingRecord, type ProduceOrder } from "@/lib/workflow-api";
import { useAppState } from "@/components/AppProviders";

export default function PackingPage() {
  const { user } = useAppState();
  const canViewPacking = ["ADMIN", "WAREHOUSE_EMPLOYEE", "PACKING_OPERATOR", "QUALITY_MANAGER"].includes(user.role);
  const canCompletePacking = ["ADMIN", "WAREHOUSE_EMPLOYEE", "PACKING_OPERATOR"].includes(user.role);
  const [orders, setOrders] = useState<ProduceOrder[]>([]);
  const [records, setRecords] = useState<PackingRecord[]>([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = useCallback(async () => {
    if (!canViewPacking) return;
    try {
      const [o, r] = await Promise.all([fetchOrders(), fetchPacking()]);
      setOrders(o);
      setRecords(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load packing records.");
    }
  }, [canViewPacking]);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => { void load(); });
    return () => window.cancelAnimationFrame(frame);
  }, [load]);
  const eligible = orders.filter((order) => order.inspection_decision === "ACCEPT" || order.inspection_decision === "REJECT" ? order.inspection_decision === "ACCEPT" : order.packing_status === "IN_PROGRESS");
  const update = async (order: ProduceOrder, complete: boolean) => {
    if (complete && !window.confirm("Complete packing? This records the packing checklist and makes the order ready for dispatch.")) return;
    setBusy(order.order_id); setError(""); setNotice("");
    try {
      await updatePacking(order.order_id, {
        status: complete ? "COMPLETED" : "IN_PROGRESS",
        checklist: complete ? ["Product condition checked", "Packaging secured", "Label and destination verified"] : [],
      });
      setNotice(`Packing ${complete ? "completed" : "started"} for ${order.order_number}.`);
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Packing update failed."); } finally { setBusy(""); }
  };
  if (!canViewPacking) {
    return <section className="panel"><h1>Packing unavailable</h1><p>Your role does not have access to packing records.</p></section>;
  }
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Post-inspection operations</p><h1>Packing</h1><p className="page-subtitle">Only accepted or authorized-review orders can enter packing.</p></div></section>
    {error && <div className="inline-error">{error}</div>} {notice && <div className="saved-message"><CheckCircle2 size={16} />{notice}</div>}
    <section className="panel table-panel"><div className="panel-heading"><div><p className="eyebrow">Pending and completed work</p><h2>Packing records</h2></div></div><div className="table-wrap"><table><thead><tr><th>Order</th><th>Produce</th><th>Recommendation</th><th>Checklist / notes</th><th>Status</th><th>Action</th></tr></thead><tbody>{eligible.map((order) => { const record = records.find((r) => r.order_id === order.order_id); return <tr key={order.order_id}><td className="strong-cell">{order.order_number}</td><td>{order.items.map((i) => `${i.product_name} · ${i.quantity} ${i.unit}`).join(", ")}</td><td>{record?.recommendation?.packaging_type || "Standard protective packaging"}</td><td>{record?.checklist?.length ? <><strong>{record.checklist.join(", ")}</strong>{record.verification_notes && <small className="cell-meta">{record.verification_notes}</small>}</> : <span className="cell-meta">Checklist not started</span>}</td><td>{order.packing_status}</td><td>{order.packing_status === "COMPLETED" ? <span className="green-text">Completed</span> : canCompletePacking ? order.packing_status === "IN_PROGRESS" ? <button disabled={busy === order.order_id} className="button button-primary" onClick={() => void update(order, true)}>Complete packing</button> : <button disabled={busy === order.order_id} className="button button-secondary" onClick={() => void update(order, false)}>Start packing</button> : <span className="cell-meta">Authorized packing staff only</span>}</td></tr>; })}</tbody></table></div>{!eligible.length && <div className="empty-state"><Boxes size={28} /><h3>No eligible packing work</h3><p>Accepted inspections create packing records automatically.</p></div>}</section>
  </div>;
}
