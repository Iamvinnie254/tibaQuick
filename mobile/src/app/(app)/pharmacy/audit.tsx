import { useQuery } from "@tanstack/react-query";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

export default function PharmacyAuditScreen() {
  const d = useQuery({ queryKey: ["pharmacy-dashboard"], queryFn: () => pharmacyApi.dashboard() });
  const q = useQuery({ queryKey: ["pharmacy-audit", d.data?.facility_id], queryFn: () => pharmacyApi.audit(String(d.data!.facility_id)), enabled: !!d.data?.facility_id });
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Audit log</Text><Text style={s.note}>Recent pharmacy actions</Text>{q.isLoading ? <ActivityIndicator color="#087E70" /> : null}{(q.data?.results ?? []).map((row, i) => <View key={String(row.id ?? i)} style={s.card}><Text style={s.name}>{String(row.action ?? "Activity")}</Text><Text style={s.note}>{String(row.actor_username ?? "Staff")} · {String(row.object_type ?? "")}</Text></View>)}</ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, color: "#142A27", fontWeight: "800" }, note: { color: "#71817D" }, card: { backgroundColor: "white", padding: 16, borderRadius: 13, gap: 6 }, name: { color: "#142A27", fontWeight: "800" } });
