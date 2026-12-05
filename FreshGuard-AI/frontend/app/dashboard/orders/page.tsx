"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ClipboardCheck, Plus, Search } from "lucide-react";
import { createOrder, fetchOrders, type ProduceOrder } from "@/lib/workflow-api";
import { useAppState } from "@/components/AppProviders";

export default function OrdersPage() {
  const { user } = useAppState();
  const canViewOrders = ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER", "PACKING_OPERATOR"].includes(user.role);
  const [orders, setOrders] = useState<ProduceOrder[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!canViewOrders) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try { setOrders(await fetchOrders()); } catch (e) { setError(e instanceof Error ? e.message : "Could not load orders."); } finally { setLoading(false); }
  }, [canViewOrders]);
  useEffect(() => {
    const frame = window.requestAnimationFrame(() => { void load(); });
    return () => window.cancelAnimationFrame(frame);
  }, [load]);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!window.confirm("Create this produce order and start the warehouse lifecycle?")) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    setError("");
    try {
      const created = await createOrder({
        customer_name: values.get("customer_name"),
        customer_address: values.get("customer_address"),
        customer_phone: values.get("customer_phone") || undefined,
        priority: values.get("priority"),
        items: [{ product_name: values.get("product_name"), category: values.get("category"), quantity: Number(values.get("quantity")), unit: values.get("unit") }],
      });
      setNotice(`Order ${created.order_number} created${created.tracking_id ? ` · tracking ${created.tracking_id}` : ""}.`);
      form.reset();
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Order could not be created."); }
  };

  const canCreate = ["ADMIN", "WAREHOUSE_EMPLOYEE"].includes(user.role);
  const canInspect = ["ADMIN", "WAREHOUSE_EMPLOYEE", "QUALITY_MANAGER"].includes(user.role);
  const canPack = ["ADMIN", "WAREHOUSE_EMPLOYEE", "PACKING_OPERATOR"].includes(user.role);
  const canOpenDeliveries = ["ADMIN", "DISPATCH_MANAGER", "RIDER"].includes(user.role);
  const filtered = orders.filter((order) => `${order.order_number} ${order.customer_name ?? ""} ${order.inspection_status} ${order.packing_status} ${order.dispatch_status}`.toLowerCase().includes(search.toLowerCase()));

  if (!canViewOrders) {
    return <section className="panel"><h1>Orders unavailable</h1><p>Your role does not have access to order records.</p></section>;
  }

  return <div className="content-stack">
    <section className="page-heading"><div><p className="eyebrow">Warehouse operations</p><h1>Orders</h1><p className="page-subtitle">Create and track orders across the complete lifecycle.</p></div></section>
    {error && <div className="inline-error">{error}</div>}
    {notice && <div className="saved-message">{notice}</div>}
    <section className="workflow-layout">
      <div className="panel table-panel"><div className="table-toolbar"><div className="search-field"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search orders" /></div></div>
        <div className="table-wrap"><table><thead><tr><th>Order</th><th>Produce</th><th>Inspection</th><th>Packing</th><th>Dispatch / Delivery</th><th>Action</th></tr></thead><tbody>
          {filtered.map((order) => <tr key={order.order_id}><td className="strong-cell">{order.order_number}{order.customer_name && <small className="cell-meta">{order.customer_name}</small>}</td><td>{order.items.map((item) => `${item.product_name} · ${item.quantity} ${item.unit}`).join(", ")}</td><td>{order.inspection_decision || order.inspection_status}</td><td>{order.packing_status}</td><td>{order.dispatch_status}</td><td>{order.inspection_status === "PENDING" && canInspect ? <Link className="table-action" href={`/inspect?orderId=${encodeURIComponent(order.order_id)}`}><ClipboardCheck size={14} /> Inspect</Link> : canPack && order.packing_status !== "COMPLETED" ? <Link className="table-action" href="/dashboard/packing">Packing</Link> : canOpenDeliveries && order.packing_status === "COMPLETED" ? <Link className="table-action" href="/dashboard/deliveries">Deliveries</Link> : "—"}</td></tr>)}
        </tbody></table></div>
        {!loading && !filtered.length && <div className="empty-state"><ClipboardCheck size={28} /><h3>No orders found</h3><p>Create an order or adjust your search.</p></div>}
      </div>
      {canCreate && <form className="panel workflow-form" onSubmit={submit}>
        <h2>Create produce order</h2>
        <input required name="customer_name" placeholder="Customer name" />
        <input required name="customer_address" placeholder="Delivery address" />
        <input name="customer_phone" placeholder="Phone (optional)" />
        <input required name="product_name" placeholder="Produce type" />
        <select name="category"><option>FRUITS</option><option>VEGETABLES</option><option>LEAFY_GREENS</option><option>BERRIES</option></select>
        <div className="form-grid"><input required name="quantity" type="number" min="0.01" step="0.01" defaultValue="1" /><select name="unit"><option>kg</option><option>boxes</option><option>units</option></select></div>
        <select name="priority"><option>NORMAL</option><option>LOW</option><option>HIGH</option><option>URGENT</option></select>
        <button className="button button-primary full-width" type="submit"><Plus size={16} /> Create order</button>
      </form>}
    </section>
  </div>;
}
