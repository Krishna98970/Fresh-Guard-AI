import { apiRequest } from "@/lib/api";

export type ProduceOrder = {
  order_id: string;
  order_number: string;
  tracking_id?: string;
  customer_name?: string;
  customer_address?: string;
  destination?: string;
  items: Array<{ product_name: string; category: string; quantity: number; unit: string }>;
  priority: string;
  expected_delivery_at?: string;
  inspection_status: string;
  inspection_decision: string | null;
  packing_status: string;
  dispatch_status: string;
  dispatch_id?: string;
  rider_id?: string;
  created_at: string;
};

export type PackingRecord = {
  packing_id: string;
  order_id: string;
  status: string;
  packaging_type?: string;
  checklist?: string[];
  verification_notes?: string;
  recommendation?: { packaging_type: string; reason: string; source: string };
  completed_at?: string;
};

export type WarehouseRider = {
  rider_id: string;
  rider_employee_id?: string;
  employee_id?: string;
  name: string;
  phone: string;
  availability: string;
  is_active: boolean;
};

export type DispatchRecord = {
  dispatch_id: string;
  order_id?: string;
  order_number: string;
  rider_id?: string;
  rider_name?: string;
  route?: string;
  priority: string;
  status: string;
  integrity_score?: number;
  expected_delivery_at?: string | null;
  dispatched_at?: string;
  delivered_at?: string;
};

export type EligibleDispatchOrder = {
  order_id: string;
  order_number: string;
  priority: string;
};

export type LifecycleAlert = {
  alert_id: string;
  category: string;
  severity: string;
  message: string;
  order_id?: string;
  dispatch_id?: string;
  is_read: boolean;
  is_resolved: boolean;
  created_at: string;
};

export type LocationRecord = { latitude: number; longitude: number; source: "GPS" | "DEMO"; created_at: string };
export type TemperatureRecord = { reading_id?: string; temperature_c: number; minimum_c: number; maximum_c: number; status: string; source: string; created_at: string };
export type TransitEventRecord = { event_id: string; event_type: string; severity: string; description: string; magnitude?: number; source: string; created_at: string };
export type DeliveryHistory = { locations: LocationRecord[]; temperatures: TemperatureRecord[]; events: TransitEventRecord[] };
export type RiderPerformance = { total_deliveries: number; completed_deliveries: number; failed_deliveries: number; average_delivery_minutes: number | null; handling_score: number | null; handling_score_rule: string };

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiRequest(path, init);
  return response.json() as Promise<T>;
}

function body(method: string, value: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(value) };
}

export const fetchOrders = () => json<{ data: ProduceOrder[] }>("/api/orders?limit=100").then((r) => r.data);
export const createOrder = (payload: unknown) => json<ProduceOrder>("/api/orders", body("POST", payload));
export const fetchPacking = () => json<{ data: PackingRecord[] }>("/api/packing").then((r) => r.data);
export const updatePacking = (orderId: string, payload: unknown) => json<PackingRecord>(`/api/packing/${encodeURIComponent(orderId)}/status`, body("PATCH", payload));
export const fetchRiders = () => json<{ data: WarehouseRider[] }>("/api/riders").then((r) => r.data);
export const createRider = (payload: unknown) => json<WarehouseRider>("/api/riders", body("POST", payload));
export const updateRider = (riderId: string, payload: unknown) => json<WarehouseRider>(`/api/riders/${encodeURIComponent(riderId)}`, body("PATCH", payload));
export const fetchRiderPerformance = (riderId: string) => json<RiderPerformance>(`/api/riders/${encodeURIComponent(riderId)}/performance`);
export const fetchDispatches = () => json<{ data: DispatchRecord[] }>("/api/dispatch").then((r) => r.data);
export const fetchEligibleDispatchOrders = () => json<{ data: EligibleDispatchOrder[] }>("/api/dispatch/eligible").then((r) => r.data);
export const createDispatch = (payload: unknown) => json<DispatchRecord>("/api/dispatch", body("POST", payload));
export const updateDispatchStatus = (dispatchId: string, status: string) => json<DispatchRecord>(`/api/dispatch/${encodeURIComponent(dispatchId)}/status`, body("PATCH", { status }));
export const fetchDeliveryHistory = (dispatchId: string) => json<DeliveryHistory>(`/api/delivery/${encodeURIComponent(dispatchId)}/history`);
export const addDemoLocation = (dispatchId: string, latitude: number, longitude: number) => json<LocationRecord>(`/api/delivery/${encodeURIComponent(dispatchId)}/location`, body("POST", { latitude, longitude, source: "DEMO" }));
export const addDemoTemperature = (dispatchId: string, temperature_c: number) => json<TemperatureRecord>(`/api/temperature/readings?dispatch_id=${encodeURIComponent(dispatchId)}`, body("POST", { temperature_c, source: "DEMO" }));
export const addDemoTransitEvent = (dispatchId: string, event_type: string, description: string, magnitude: number) => json<TransitEventRecord>(`/api/transit/${encodeURIComponent(dispatchId)}/events`, body("POST", { event_type, description, magnitude, source: "DEMO" }));
export const fetchLifecycleAlerts = () => json<{ data: LifecycleAlert[] }>("/api/alerts").then((r) => r.data);
export const acknowledgeLifecycleAlert = (alertId: string) => apiRequest(`/api/alerts/${encodeURIComponent(alertId)}/acknowledge`, { method: "PATCH" }).then(() => undefined);
export const resolveLifecycleAlert = (alertId: string) => apiRequest(`/api/alerts/${encodeURIComponent(alertId)}/resolve`, { method: "PATCH" }).then(() => undefined);
export const overrideInspectionDecision = (inspectionId: string, decision: "ACCEPT" | "REJECT", reason: string) => json(`/api/inspections/${encodeURIComponent(inspectionId)}/decision`, body("PATCH", { decision, reason }));
export const fetchAnalytics = () => json<Record<string, number>>("/api/analytics/dashboard");
export const fetchInspectionAnalytics = () => json<{ data: Array<{ date: string; decision: string; count: number; average_quality_score: number }> }>("/api/analytics/inspections").then((r) => r.data);
export const fetchDeliveryAnalytics = () => json<{ data: Array<{ status: string; count: number }> }>("/api/analytics/deliveries").then((r) => r.data);
export const fetchTemperatureHistory = (dispatchId: string) => json<{ data: TemperatureRecord[] }>(`/api/temperature/${encodeURIComponent(dispatchId)}`).then((r) => r.data);
export const fetchReportSummary = () => json<Record<string, number>>("/api/reports/summary");
export const downloadInspectionCsv = async () => {
  const response = await apiRequest("/api/reports/export");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "freshguard-inspections.csv";
  link.click();
  URL.revokeObjectURL(url);
};

export type CustomerTracking = {
  order_number: string;
  status: string;
  inspection_status: string;
  packing_status: string;
  expected_delivery_at?: string;
  delivered_at?: string;
  location: { latitude: number; longitude: number; source: string } | null;
  feedback_available: boolean;
};

export async function fetchCustomerTracking(trackingId: string): Promise<CustomerTracking> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  const response = await fetch(`${API_URL}/api/customer/orders/${encodeURIComponent(trackingId)}`);
  if (!response.ok) throw new Error(response.status === 404 ? "Tracking record not found." : "Tracking request failed.");
  return response.json();
}

export async function submitCustomerFeedback(trackingId: string, rating: number, comment: string): Promise<void> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  const response = await fetch(`${API_URL}/api/customer/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tracking_id: trackingId, rating, comment }),
  });
  if (!response.ok) throw new Error("Feedback could not be submitted.");
}
