import { useQuery } from "@tanstack/react-query";
import { Link } from "expo-router";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { pharmacyApi } from "@/services/pharmacy";

const sections = [["Inventory", "inventory"], ["Orders", "orders"], ["Staff", "staff"], ["Prescriptions", "prescriptions"], ["Notifications", "notifications"], ["Audit log", "audit"]] as const;

export default function PharmacyDashboard() {
  const query = useQuery({ queryKey: ["pharmacy-dashboard"], queryFn: () => pharmacyApi.dashboard() });
  const summary = query.data;
  return <SafeAreaView style={s.safe}><ScrollView contentContainerStyle={s.body}>
    <Text style={s.eyebrow}>PHARMACY OPERATIONS</Text><Text style={s.title}>Pharmacy workspace</Text>
    {query.isLoading ? <ActivityIndicator color="#087E70" /> : query.isError ? <Text style={s.note}>Could not load a pharmacy workspace. Your account needs an active pharmacy membership.</Text> : null}
    {summary ? <View style={s.grid}>{[["Orders", Object.values(summary.orders).reduce((a, b) => a + b, 0)], ["Stock units", summary.inventory.stock_units], ["Low stock", summary.inventory.low_stock], ["Pending prescriptions", summary.prescriptions.PENDING ?? 0]].map(([label, value]) => <View key={String(label)} style={s.metric}><Text style={s.metricValue}>{value}</Text><Text style={s.note}>{label}</Text></View>)}</View> : null}
    {sections.map(([label, route]) => <Link key={route} href={`/pharmacy/${route}`} style={s.link}>{label}<Text style={s.arrow}>  ›</Text></Link>)}
    <Link href="/pharmacy/apply" style={s.apply}>Apply to register a pharmacy</Link>
  </ScrollView></SafeAreaView>;
}
const s = StyleSheet.create({ safe: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12, paddingBottom: 40 }, eyebrow: { color: "#087E70", fontSize: 11, fontWeight: "800", letterSpacing: 1 }, title: { fontSize: 25, fontWeight: "800", color: "#142A27", marginBottom: 8 }, grid: { flexDirection: "row", flexWrap: "wrap", gap: 10, marginBottom: 8 }, metric: { width: "48%", flexGrow: 1, backgroundColor: "white", borderRadius: 14, padding: 16 }, metricValue: { color: "#087E70", fontSize: 22, fontWeight: "800" }, note: { color: "#71817D", fontSize: 13, marginTop: 4 }, link: { color: "#142A27", backgroundColor: "white", borderRadius: 12, padding: 17, fontSize: 15, fontWeight: "700" }, arrow: { color: "#087E70" }, apply: { textAlign: "center", color: "#087E70", fontWeight: "800", padding: 14 } });
