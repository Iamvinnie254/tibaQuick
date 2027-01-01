import { apiRequest } from "./api";

export type FacilityType = "PHARMACY" | "HOSPITAL" | "CLINIC";

export interface Facility {
  id: number;
  name: string;
  slug: string;
  facility_type: FacilityType;
  facility_type_display: string;
  description: string;
  phone_number: string;
  email: string;
  address: string;
  town: string;
  county: string;
  latitude: string | null;
  longitude: string | null;
  opening_time: string | null;
  closing_time: string | null;
  operating_hours: string;
  is_open: boolean;
  image: string | null;
  is_verified: boolean;
}

export interface Medicine {
  id: number;
  name: string;
  generic_name: string;
  brand_name: string;
  category: number;
  category_name: string;
  description: string;
  strength: string;
  dosage_form: string;
  requires_prescription: boolean;
  in_stock: boolean;
  image: string | null;
}

export interface MedicineCategory {
  id: number;
  name: string;
  slug: string | null;
  description: string;
}

export interface FacilityMedicine {
  id: number;
  medicine: Medicine;
  facility: number;
  facility_name: string;
  facility_town: string;
  facility_county: string;
  facility_verified: boolean;
  price: string;
  stock_quantity: number;
  is_available: boolean;
  in_stock: boolean;
}

export interface Prescription {
  id: number;
  original_filename: string;
  notes: string;
  status: "PENDING" | "APPROVED" | "REJECTED";
  review_note: string;
  reviewed_at: string | null;
  created_at: string;
}

export interface OrderItem {
  id: number;
  medicine_name: string;
  medicine_strength: string;
  unit_price: string;
  quantity: number;
  line_total: string;
}

export interface CustomerOrder {
  id: number;
  order_number: string;
  facility: number;
  facility_name: string;
  items: OrderItem[];
  delivery_address: string;
  delivery_town: string;
  delivery_county: string;
  delivery_phone: string;
  delivery_instructions: string;
  subtotal: string;
  delivery_fee: string;
  total: string;
  payment_method: string;
  payment_status: string;
  status: string;
  prescription: number | null;
  customer_note: string;
  created_at: string;
  updated_at: string;
}

interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

async function getList<T>(endpoint: string, authenticated = false): Promise<T[]> {
  const response = await apiRequest<T[] | Page<T>>(endpoint, { authenticated });
  return Array.isArray(response) ? response : response.results;
}

export async function getFacilities(
  params: {
    type?: FacilityType;
    search?: string;
    county?: string;
    town?: string;
    page?: number;
  } = {},
): Promise<Facility[]> {
  const query = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== "") query.set(key, String(value));
  });

  return getList<Facility>(`facilities/${query.toString() ? `?${query}` : ""}`);
}

export async function getFacility(id: number): Promise<Facility> {
  return apiRequest<Facility>(`facilities/${id}/`, {
    authenticated: false,
  });
}

export async function getCategories(): Promise<MedicineCategory[]> {
  return getList<MedicineCategory>("catalog/categories/");
}

export async function getMedicines(
  params: {
    search?: string;
    category?: number;
    prescription?: boolean;
    page?: number;
  } = {},
): Promise<Medicine[]> {
  const query = new URLSearchParams();

  if (params.search) query.set("search", params.search);
  if (params.category) query.set("category", String(params.category));

  if (params.prescription !== undefined) {
    query.set("prescription", String(params.prescription));
  }
  if (params.page) query.set("page", String(params.page));

  return getList<Medicine>(`catalog/medicines/${query.toString() ? `?${query}` : ""}`);
}

export async function getFacilityMedicines(
  facilityId: number,
  search?: string,
): Promise<FacilityMedicine[]> {
  const query = new URLSearchParams();

  if (search) query.set("search", search);

  return getList<FacilityMedicine>(`catalog/facilities/${facilityId}/medicines/${query.toString() ? `?${query}` : ""}`);
}

export async function getMedicineListing(
  listingId: number,
): Promise<FacilityMedicine> {
  return apiRequest<FacilityMedicine>(`catalog/listings/${listingId}/`, {
    authenticated: false,
  });
}

export async function getPrescriptions(): Promise<Prescription[]> {
  return getList<Prescription>("orders/prescriptions/", true);
}

export async function uploadPrescription(
  file: {
    uri: string;
    name: string;
    mimeType: string;
  },
  notes: string,
  facilityId?: number,
): Promise<Prescription> {
  const form = new FormData();

  form.append("file", {
    uri: file.uri,
    name: file.name,
    type: file.mimeType,
  } as unknown as Blob);

  form.append("notes", notes);
  if (facilityId) form.append("facility_id", String(facilityId));

  return apiRequest<Prescription>("orders/prescriptions/", {
    method: "POST",
    body: form,
  });
}

export async function getOrders(): Promise<CustomerOrder[]> {
  return getList<CustomerOrder>("orders/", true);
}

export async function getOrder(id: number): Promise<CustomerOrder> {
  return apiRequest<CustomerOrder>(`orders/${id}/`);
}

export async function createOrder(data: {
  facility_id: number;
  items: { listing_id: number; quantity: number }[];
  delivery_address: string;
  delivery_town: string;
  delivery_county: string;
  delivery_phone: string;
  delivery_instructions?: string;
  prescription_id?: number;
  customer_note?: string;
}): Promise<CustomerOrder> {
  return apiRequest<CustomerOrder>("orders/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function cancelOrder(id: number): Promise<CustomerOrder> {
  return apiRequest<CustomerOrder>(`orders/${id}/cancel/`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export type PaymentRecord = { reference: string; order: number; amount: string; phone_number: string; status: string; receipt_number: string | null; result_description: string; created_at: string };
export async function startMpesaPayment(order_id: number, phone_number: string) {
  return apiRequest<{ payment: PaymentRecord; message: string }>("payments/initiate/", { method: "POST", body: JSON.stringify({ order_id, phone_number }) });
}
export async function getPaymentHistory(): Promise<PaymentRecord[]> {
  return getList<PaymentRecord>("payments/history/");
}
export async function requestPaymentRefund(reference: string, amount: string, reason: string) {
  return apiRequest<{ id: number; status: string }>(`payments/${reference}/refund/`, { method: "POST", body: JSON.stringify({ amount, reason }) });
}
