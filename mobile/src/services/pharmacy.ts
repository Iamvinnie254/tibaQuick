import { apiRequest } from "@/services/api";

export type Page<T> = { count: number; results: T[] };
export type PharmacySummary = {
  facility_id: number;
  facility_name: string;
  period: { start_date: string; end_date: string };
  orders: Record<string, number>;
  sales: { fulfilled_order_value: string; paid_sales: string; outstanding_cash_on_delivery: string };
  inventory: { active_listings: number; stock_units: number; low_stock: number; out_of_stock: number };
  prescriptions: Record<string, number>;
  recent_orders: PharmacyOrder[];
  recent_inventory_movements: Record<string, unknown>[];
};
export type InventoryItem = { id: number; medicine_name: string; medicine_strength: string; price: string; stock_quantity: number; reorder_level: number; sku: string; inventory_status: string };
export type PharmacyOrder = { id: number; order_number: string; customer_username: string; status: string; total: string; prescription_status: string | null; items: { id: number; medicine_name: string; medicine_strength: string; quantity: number }[] };
export type PharmacyOrderDetail = PharmacyOrder & { delivery_address: string; delivery_town: string; delivery_county: string; delivery_phone: string; delivery_instructions: string; payment_method: string; payment_status: string; subtotal: string; delivery_fee: string; rejection_reason: string };
export type StaffMember = { id: number; username: string; email: string; staff_role: string; is_active: boolean };
export type Notice = { id: number; title: string; message: string; is_read: boolean; created_at: string };
export type Membership = { id: number; facility: number; facility_name: string; staff_role: string; is_active: boolean };
export type StaffInvite = { id: number; facility: number; facility_name: string; email: string; staff_role: string; status: string; expires_at: string };

export const pharmacyApi = {
  memberships: () => apiRequest<Page<Membership>>("pharmacy/memberships/"),
  dashboard: (facilityId?: string, period = "30d", startDate?: string, endDate?: string) => {
    const params = new URLSearchParams({ period });
    if (facilityId) params.set("facility_id", facilityId);
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);
    return apiRequest<PharmacySummary>(`pharmacy/dashboard/?${params.toString()}`);
  },
  inventory: (facilityId?: string, search?: string, stock_status?: string) => {
    const params = new URLSearchParams();
    if (facilityId) params.set("facility_id", facilityId);
    if (search) params.set("search", search);
    if (stock_status) params.set("stock_status", stock_status);
    return apiRequest<Page<InventoryItem>>(`pharmacy/inventory/${params.size ? `?${params.toString()}` : ""}`);
  },
  inventoryItem: (id: number) => apiRequest<InventoryItem>(`pharmacy/inventory/${id}/`),
  orders: (facilityId?: string, status?: string, search?: string) => {
    const params = new URLSearchParams();
    if (facilityId) params.set("facility_id", facilityId);
    if (status) params.set("status", status);
    if (search) params.set("search", search);
    const query = params.toString();
    return apiRequest<Page<PharmacyOrder>>(`pharmacy/orders/${query ? `?${query}` : ""}`);
  },
  order: (id: number) => apiRequest<PharmacyOrderDetail>(`pharmacy/orders/${id}/`),
  staff: (facilityId: string) => apiRequest<Page<StaffMember>>(`pharmacy/staff/?facility_id=${facilityId}`),
  invitations: (facilityId: number) => apiRequest<Page<StaffInvite>>(`pharmacy/staff/invitations/?facility_id=${facilityId}`),
  revokeInvitation: (id: number) => apiRequest(`pharmacy/staff/invitations/${id}/revoke/`, { method: "POST", body: "{}" }),
  facilitySettings: (facilityId: number) => apiRequest<{ id: number; name: string; description: string; phone_number: string; email: string; address: string; town: string; county: string; operating_hours: string; is_open: boolean }>(`pharmacy/facilities/${facilityId}/`),
  updateFacilitySettings: (facilityId: number, body: Record<string, unknown>) => apiRequest(`pharmacy/facilities/${facilityId}/`, { method: "PATCH", body: JSON.stringify(body) }),
  receiveStock: (id: number, quantity: number, reason: string) => apiRequest(`pharmacy/inventory/${id}/receive-stock/`, { method: "POST", body: JSON.stringify({ quantity, reason }) }),
  movements: (id: number) => apiRequest<Page<Record<string, unknown>>>(`pharmacy/inventory/${id}/movements/`),
  setStaffActive: (id: number, is_active: boolean) => apiRequest<StaffMember>(`pharmacy/staff/${id}/`, { method: "PATCH", body: JSON.stringify({ is_active }) }),
  setStaffRole: (id: number, staff_role: string) => apiRequest<StaffMember>(`pharmacy/staff/${id}/`, { method: "PATCH", body: JSON.stringify({ is_active: true, staff_role }) }),
  prescriptions: (facilityId: string) => apiRequest<Page<Record<string, unknown>>>(`pharmacy/prescriptions/?facility_id=${facilityId}`),
  prescription: (id: number) => apiRequest<Record<string, unknown>>(`pharmacy/prescriptions/${id}/`),
  notifications: () => apiRequest<Page<Notice>>("notifications/"),
  audit: (facilityId: string) => apiRequest<Page<Record<string, unknown>>>(`pharmacy/audit-logs/?facility_id=${facilityId}`),
  transition: (id: number, action: string, reason?: string) => apiRequest<PharmacyOrder>(`pharmacy/orders/${id}/${action}/`, { method: "POST", body: JSON.stringify({ reason }) }),
  markRead: (id: number) => apiRequest(`notifications/${id}/mark-read/`, { method: "POST" }),
  markAllRead: () => apiRequest("notifications/read-all/", { method: "POST" }),
  unreadCount: () => apiRequest<{ unread_count: number }>("notifications/unread-count/"),
  adjustStock: (id: number, movement_type: string, quantity: number, reason: string, target_quantity?: number) => apiRequest(`pharmacy/inventory/${id}/adjust-stock/`, { method: "POST", body: JSON.stringify({ movement_type, quantity, reason, ...(target_quantity === undefined ? {} : { target_quantity }) }) }),
  reviewPrescription: (id: number, decision: "approve" | "reject", review_note = "") => apiRequest(`pharmacy/prescriptions/${id}/${decision}/`, { method: "POST", body: JSON.stringify({ review_note }) }),
  inviteStaff: (facility_id: number, email: string, staff_role: string) => apiRequest("pharmacy/staff/invitations/", { method: "POST", body: JSON.stringify({ facility_id, email, staff_role }) }),
  acceptInvitation: (id: number, token: string) => apiRequest(`pharmacy/staff/invitations/${id}/accept/`, { method: "POST", body: JSON.stringify({ token }) }),
  startPrescriptionReview: (id: number) => apiRequest(`pharmacy/prescriptions/${id}/start-review/`, { method: "POST", body: "{}" }),
  applications: () => apiRequest<Page<Record<string, unknown>>>("pharmacy/applications/"),
  createApplication: (body: Record<string, string>) => apiRequest<Record<string, unknown>>("pharmacy/applications/", { method: "POST", body: JSON.stringify(body) }),
  submitApplication: (id: number) => apiRequest(`pharmacy/applications/${id}/submit/`, { method: "POST", body: "{}" }),
};
