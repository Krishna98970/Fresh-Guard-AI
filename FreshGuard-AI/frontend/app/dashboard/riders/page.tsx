"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";
import { createRider, fetchRiderPerformance, fetchRiders, updateRider, type RiderPerformance, type WarehouseRider } from "@/lib/workflow-api";
import { useAppState } from "@/components/AppProviders";

export default function RidersPage() {
  const { user } = useAppState();
  const canManage = ["ADMIN", "DISPATCH_MANAGER"].includes(user.role);
  const [riders, setRiders] = useState<WarehouseRider[]>([]);
  const [performance, setPerformance] = useState<Record<string, RiderPerformance>>({});
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    if (!canManage) return;
    try {
      const rows = await fetchRiders();
      setRiders(rows);
      const entries = await Promise.all(rows.map(async (rider) => {
        try {
          return [rider.rider_id, await fetchRiderPerformance(rider.rider_id)] as const;
        } catch {
          return [rider.rider_id, null] as const;
        }
      }));
      setPerformance(Object.fromEntries(entries.filter((entry): entry is readonly [string, RiderPerformance] => entry[1] !== null)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load riders.");
    }
  }, [canManage]);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => { void load(); });
    return () => window.cancelAnimationFrame(frame);
  }, [load]);
  const submit = async (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); if (!window.confirm("Add this rider to the warehouse?")) return; const form = event.currentTarget; const values = new FormData(form); try { await createRider({ name: values.get("name"), phone: values.get("phone"), employee_id: values.get("employee_id") || undefined }); form.reset(); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Rider could not be added."); } };
  const toggle = async (rider: WarehouseRider) => {
    const nextAvailability = rider.availability === "AVAILABLE" ? "OFFLINE" : "AVAILABLE";
    if (!window.confirm(`Set ${rider.name} to ${nextAvailability}?`)) return;
    try {
      await updateRider(rider.rider_id, { availability: nextAvailability });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Status could not be updated.");
    }
  };
  const filtered = riders.filter((r) => `${r.name} ${r.rider_id} ${r.phone}`.toLowerCase().includes(search.toLowerCase()));
  if (!canManage) {
    return <section className="panel"><h1>Rider records unavailable</h1><p>Your role does not have access to rider records.</p></section>;
  }
  return <div className="content-stack"><section className="page-heading"><div><p className="eyebrow">Delivery workforce</p><h1>Riders</h1><p className="page-subtitle">Manage rider availability and delivery performance.</p></div></section>{error && <div className="inline-error">{error}</div>}<section className="workflow-layout"><div className="panel table-panel"><div className="table-toolbar"><div className="search-field"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search riders" /></div></div><div className="table-wrap"><table><thead><tr><th>Rider</th><th>Phone</th><th>Availability</th><th>Deliveries</th><th>Completed</th><th>Handling</th><th>Action</th></tr></thead><tbody>{filtered.map((r) => { const p = performance[r.rider_id]; return <tr key={r.rider_id}><td className="strong-cell">{r.name}<small className="cell-meta">{r.rider_id}</small></td><td>{r.phone}</td><td>{r.availability}</td><td>{p?.total_deliveries ?? "—"}</td><td>{p?.completed_deliveries ?? "—"}</td><td>{p?.handling_score === null || p?.handling_score === undefined ? "—" : p.handling_score}</td><td>{canManage && r.availability !== "ON_DELIVERY" && <button className="table-action" onClick={() => void toggle(r)}>{r.availability === "AVAILABLE" ? "Set offline" : "Set available"}</button>}</td></tr>; })}</tbody></table></div>{!filtered.length && <div className="empty-state"><Search size={26} /><h3>No riders found</h3></div>}</div>{canManage && <form className="panel workflow-form" onSubmit={submit}><h2>Add rider</h2><input required name="name" placeholder="Rider name" /><input required name="phone" placeholder="Phone number" /><input name="employee_id" placeholder="Employee ID (optional)" /><button className="button button-primary full-width"><Plus size={16} /> Add rider</button></form>}</section></div>;
}
