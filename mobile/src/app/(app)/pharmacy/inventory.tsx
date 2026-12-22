import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ActivityIndicator, Alert, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

export default function InventoryScreen() {
  const q = useQuery({ queryKey: ["pharmacy-inventory"], queryFn: () => pharmacyApi.inventory() });
  const client = useQueryClient();
  const restock = useMutation({ mutationFn: (id: number) => pharmacyApi.adjustStock(id, "STOCK_RECEIVED", 5, "Routine mobile restock"), onSuccess: () => client.invalidateQueries({ queryKey: ["pharmacy-inventory"] }), onError: e => Alert.alert("Stock update failed", e.message) });
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Inventory</Text><Text style={s.note}>Stock levels and reorder status</Text>{q.isLoading ? <ActivityIndicator color="#087E70" /> : null}{(q.data?.results ?? []).map(item => <View key={item.id} style={s.card}><Text style={s.name}>{item.medicine_name} {item.medicine_strength}</Text><Text style={s.note}>SKU {item.sku || "—"} · KSh {item.price}</Text><Text style={[s.stock, item.inventory_status !== "IN_STOCK" && { color: "#B5473C" }]}>{item.stock_quantity} units · {item.inventory_status.replaceAll("_", " ")}</Text><Pressable disabled={restock.isPending} onPress={() => restock.mutate(item.id)} style={s.button}><Text style={s.buttonText}>Receive 5 units</Text></Pressable></View>)}{q.isError ? <Text style={s.note}>Inventory could not be loaded. Check that your user has an inventory role.</Text> : null}</ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, color: "#142A27", fontWeight: "800" }, note: { color: "#71817D" }, card: { backgroundColor: "white", padding: 16, borderRadius: 13 }, name: { color: "#142A27", fontWeight: "800", fontSize: 15 }, stock: { color: "#087E70", marginTop: 10, fontWeight: "700" }, button: { backgroundColor: "#087E70", padding: 10, borderRadius: 8, alignItems: "center", marginTop: 12 }, buttonText: { color: "white", fontWeight: "700" } });
