import { useLocalSearchParams } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

export default function PharmacyOrderDetailsScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const q = useQuery({ queryKey: ["pharmacy-order", id], queryFn: () => pharmacyApi.order(Number(id)), enabled: !!id });
  const order = q.data;
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Order details</Text>{q.isLoading ? <ActivityIndicator color="#087E70" /> : null}{order ? <><View style={s.card}><Text style={s.heading}>{order.order_number}</Text><Text style={s.note}>Customer: {order.customer_username}</Text><Text style={s.note}>Status: {order.status.replaceAll("_", " ")}</Text><Text style={s.note}>Phone: {order.delivery_phone}</Text><Text style={s.note}>Delivery: {order.delivery_address}, {order.delivery_town}, {order.delivery_county}</Text><Text style={s.note}>Instructions: {order.delivery_instructions || "None"}</Text></View><View style={s.card}>{order.items.map(item => <Text key={item.id} style={s.note}>{item.quantity} × {item.medicine_name} {item.medicine_strength}</Text>)}<Text style={s.heading}>Total: KSh {order.total}</Text><Text style={s.note}>Payment {order.payment_method} · {order.payment_status}</Text></View></> : null}</ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, fontWeight: "800", color: "#142A27" }, heading: { color: "#142A27", fontWeight: "800", fontSize: 16 }, note: { color: "#71817D" }, card: { backgroundColor: "white", padding: 16, borderRadius: 12, gap: 9 } });
