import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "expo-router";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { pharmacyApi } from "@/services/pharmacy";
import { usePharmacyStore } from "@/context/pharmacyStore";

const sections = [["Inventory", "inventory"], ["Orders", "orders"], ["Staff", "staff"], ["Prescriptions", "prescriptions"], ["Notifications", "notifications"], ["Audit log", "audit"]] as const;

export default function PharmacyDashboard() {
  const [period, setPeriod] = useState("30d");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const selectedFacilityId = usePharmacyStore((state) => state.selectedFacilityId);
  const setSelectedFacilityId = usePharmacyStore((state) => state.setSelectedFacilityId);
  const memberships = useQuery({ queryKey: ["pharmacy-memberships"], queryFn: pharmacyApi.memberships });
  useEffect(() => {
    const available = memberships.data?.results ?? [];
    if (available.length && !available.some((item) => item.facility === selectedFacilityId)) setSelectedFacilityId(available[0].facility);
  }, [memberships.data, selectedFacilityId, setSelectedFacilityId]);
  const query = useQuery({ queryKey: ["pharmacy-dashboard", selectedFacilityId, period, startDate, endDate], queryFn: () => pharmacyApi.dashboard(String(selectedFacilityId), period, period === "custom" ? startDate : undefined, period === "custom" ? endDate : undefined), enabled: !!selectedFacilityId && (period !== "custom" || (!!startDate && !!endDate)) });
  const summary = query.data;
  return <SafeAreaView style={s.safe}><ScrollView contentContainerStyle={s.body}>
    <Text style={s.eyebrow}>PHARMACY OPERATIONS</Text><Text style={s.title}>Pharmacy workspace</Text>
    {(memberships.data?.results ?? []).length > 1 ? <View style={s.selector}>{memberships.data!.results.map((item) => <Pressable key={item.facility} onPress={() => setSelectedFacilityId(item.facility)} style={[s.chip, selectedFacilityId === item.facility && s.selectedChip]}><Text style={[s.chipText, selectedFacilityId === item.facility && s.selectedText]}>{item.facility_name}</Text></Pressable>)}</View> : null}
    {query.isLoading ? <ActivityIndicator color="#087E70" /> : query.isError ? <Text style={s.note}>Could not load a pharmacy workspace. Your account needs an active pharmacy membership.</Text> : null}
    <View style={s.periods}>{["today", "7d", "30d", "custom"].map(value => <Pressable key={value} style={[s.chip, period === value && s.selectedChip]} onPress={() => setPeriod(value)}><Text style={[s.chipText, period === value && s.selectedText]}>{value.toUpperCase()}</Text></Pressable>)}</View>
    {period === "custom" ? <View style={s.custom}><TextInput value={startDate} onChangeText={setStartDate} placeholder="Start YYYY-MM-DD" style={s.date} /><TextInput value={endDate} onChangeText={setEndDate} placeholder="End YYYY-MM-DD" style={s.date} /></View> : null}
    {summary ? <><View style={s.grid}>{[["Total orders", summary.orders.total], ["Pending", summary.orders.pending], ["Ready", summary.orders.ready_for_dispatch], ["Cancelled", summary.orders.cancelled], ["Completed sales", summary.sales.fulfilled_order_value], ["Collected", summary.sales.paid_sales], ["Outstanding COD", summary.sales.outstanding_cash_on_delivery], ["Low stock", summary.inventory.low_stock], ["Out of stock", summary.inventory.out_of_stock], ["Pending prescriptions", summary.prescriptions.pending]].map(([label, value]) => <View key={String(label)} style={s.metric}><Text style={s.metricValue}>{typeof value === "string" ? `KSh ${value}` : value}</Text><Text style={s.note}>{label}</Text></View>)}</View><Text style={s.section}>Recent orders</Text>{summary.recent_orders.map(order => <View key={order.id} style={s.recent}><Text style={s.link}>{order.order_number} · {order.status.replaceAll("_", " ")}</Text><Text style={s.note}>{order.customer_username} · KSh {order.total}</Text></View>)}<Text style={s.section}>Recent stock activity</Text>{summary.recent_inventory_movements.map((move, index) => <View key={String(move.id ?? index)} style={s.recent}><Text style={s.link}>{String(move.medicine_name ?? "Medicine")} · {String(move.movement_type ?? "").replaceAll("_", " ")}</Text><Text style={s.note}>{String(move.previous_quantity)} → {String(move.new_quantity)} · {String(move.reason)}</Text></View>)}</> : null}
    {sections.map(([label, route]) => <Link key={route} href={`/pharmacy/${route}`} style={s.link}>{label}<Text style={s.arrow}>  ›</Text></Link>)}
    <Link href="/pharmacy/apply" style={s.apply}>Apply to register a pharmacy</Link>
    <Link href="/(app)/pharmacy/settings" style={s.apply}>Pharmacy profile and settings</Link>
  </ScrollView></SafeAreaView>;
}
const s = StyleSheet.create({ safe: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12, paddingBottom: 40 }, eyebrow: { color: "#087E70", fontSize: 11, fontWeight: "800", letterSpacing: 1 }, title: { fontSize: 25, fontWeight: "800", color: "#142A27", marginBottom: 8 }, selector: { gap: 8 }, periods: { gap: 7 }, custom: { gap: 8 }, date: { backgroundColor: "white", minHeight: 44, borderRadius: 8, paddingHorizontal: 10 }, section: { color: "#142A27", fontSize: 17, fontWeight: "800", marginTop: 8 }, recent: { backgroundColor: "white", padding: 12, borderRadius: 10 }, chip: { backgroundColor: "white", padding: 11, borderRadius: 9 }, selectedChip: { backgroundColor: "#D7EEE9" }, chipText: { color: "#71817D", fontWeight: "600" }, selectedText: { color: "#087E70", fontWeight: "800" }, grid: { flexDirection: "row", flexWrap: "wrap", gap: 10, marginBottom: 8 }, metric: { width: "48%", flexGrow: 1, backgroundColor: "white", borderRadius: 14, padding: 16 }, metricValue: { color: "#087E70", fontSize: 18, fontWeight: "800" }, note: { color: "#71817D", fontSize: 13, marginTop: 4 }, link: { color: "#142A27", backgroundColor: "white", borderRadius: 12, padding: 17, fontSize: 15, fontWeight: "700" }, arrow: { color: "#087E70" }, apply: { textAlign: "center", color: "#087E70", fontWeight: "800", padding: 14 } });
