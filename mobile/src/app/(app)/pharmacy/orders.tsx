import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

export default function PharmacyOrdersScreen() {
  const client = useQueryClient();
  const q = useQuery({ queryKey: ["pharmacy-orders"], queryFn: () => pharmacyApi.orders() });
  const transition = useMutation({ mutationFn: ({ id, action }: { id: number; action: string }) => pharmacyApi.transition(id, action, action === "reject" ? "Rejected by pharmacy" : ""), onSuccess: () => client.invalidateQueries({ queryKey: ["pharmacy-orders"] }), onError: e => Alert.alert("Update failed", e.message) });
  const actions: Record<string, string[]> = { PENDING: ["accept", "reject"], ACCEPTED: ["start-preparation"], PREPARING: ["ready-for-dispatch"] };
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Orders</Text>{(q.data?.results ?? []).map(order => <View key={order.id} style={s.card}><Text style={s.name}>{order.order_number}</Text><Text style={s.note}>{order.customer_username} · KSh {order.total}</Text><Text style={s.status}>{order.status.replaceAll("_", " ")}</Text>{order.items.map(item => <Text key={item.id} style={s.note}>{item.quantity} × {item.medicine_name}</Text>)}{(actions[order.status] ?? []).map(action => <Pressable key={action} disabled={transition.isPending} style={s.button} onPress={() => transition.mutate({ id: order.id, action })}><Text style={s.buttonText}>{action.replaceAll("-", " ")}</Text></Pressable>)}</View>)}</ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, color: "#142A27", fontWeight: "800" }, card: { backgroundColor: "white", padding: 16, borderRadius: 13, gap: 7 }, name: { fontWeight: "800", color: "#142A27", fontSize: 16 }, note: { color: "#71817D" }, status: { color: "#087E70", fontWeight: "700" }, button: { backgroundColor: "#087E70", padding: 11, borderRadius: 8, alignItems: "center", marginTop: 4 }, buttonText: { color: "white", textTransform: "capitalize", fontWeight: "700" } });
