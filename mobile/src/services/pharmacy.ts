import { apiRequest } from "@/services/api";

export type Page<T> = { count: number; results: T[] };
export type PharmacySummary = {
  facility_id: number;
  orders: Record<string, number>;
  sales: { fulfilled_order_value: string; paid_sales: string; outstanding_cash_on_delivery: string };
  inventory: { active_listings: number; stock_units: number; low_stock: number; out_of_stock: number };
  prescriptions: Record<string, number>;
};
export type InventoryItem = { id: number; medicine_name: string; medicine_strength: string; price: string; stock_quantity: number; reorder_level: number; sku: string; inventory_status: string };
export type PharmacyOrder = { id: number; order_number: string; customer_username: string; status: string; total: string; prescription_status: string | null; items: { id: number; medicine_name: string; quantity: number }[] };
export type StaffMember = { id: number; username: string; email: string; staff_role: string; is_active: boolean };
export type Notice = { id: number; title: string; message: string; is_read: boolean; created_at: string };

export const pharmacyApi = {
  dashboard: (facilityId?: string) => apiRequest<PharmacySummary>(`pharmacy/dashboard/${facilityId ? `?facility_id=${facilityId}` : ""}`),
  inventory: (facilityId?: string) => apiRequest<Page<InventoryItem>>(`pharmacy/inventory/${facilityId ? `?facility_id=${facilityId}` : ""}`),
  orders: (facilityId?: string) => apiRequest<Page<PharmacyOrder>>(`pharmacy/orders/${facilityId ? `?facility_id=${facilityId}` : ""}`),
  staff: (facilityId: string) => apiRequest<Page<StaffMember>>(`pharmacy/staff/?facility_id=${facilityId}`),
  prescriptions: (facilityId: string) => apiRequest<Page<Record<string, unknown>>>(`pharmacy/prescriptions/?facility_id=${facilityId}`),
  notifications: () => apiRequest<Page<Notice>>("notifications/"),
  audit: (facilityId: string) => apiRequest<Page<Record<string, unknown>>>(`pharmacy/audit-logs/?facility_id=${facilityId}`),
  transition: (id: number, action: string, reason?: string) => apiRequest<PharmacyOrder>(`pharmacy/orders/${id}/${action}/`, { method: "POST", body: JSON.stringify({ reason }) }),
  markRead: (id: number) => apiRequest(`notifications/${id}/mark-read/`, { method: "POST" }),
  adjustStock: (id: number, movement_type: string, quantity: number, reason: string) => apiRequest(`pharmacy/inventory/${id}/adjust-stock/`, { method: "POST", body: JSON.stringify({ movement_type, quantity, reason }) }),
  reviewPrescription: (id: number, decision: "approve" | "reject", review_note = "") => apiRequest(`pharmacy/prescriptions/${id}/${decision}/`, { method: "POST", body: JSON.stringify({ review_note }) }),
  inviteStaff: (facility_id: number, email: string, staff_role: string) => apiRequest("pharmacy/staff/invitations/", { method: "POST", body: JSON.stringify({ facility_id, email, staff_role }) }),
  acceptInvitation: (id: number, token: string) => apiRequest(`pharmacy/staff/invitations/${id}/accept/`, { method: "POST", body: JSON.stringify({ token }) }),
  applications: () => apiRequest<Page<Record<string, unknown>>>("pharmacy/applications/"),
  createApplication: (body: Record<string, string>) => apiRequest<Record<string, unknown>>("pharmacy/applications/", { method: "POST", body: JSON.stringify(body) }),
  submitApplication: (id: number) => apiRequest(`pharmacy/applications/${id}/submit/`, { method: "POST", body: "{}" }),
};
