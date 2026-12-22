import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pressable, ScrollView, StyleSheet, Text } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

export default function PharmacyNotificationsScreen() {
  const client = useQueryClient();
  const q = useQuery({ queryKey: ["notifications"], queryFn: () => pharmacyApi.notifications() });
  const mark = useMutation({ mutationFn: pharmacyApi.markRead, onSuccess: () => { client.invalidateQueries({ queryKey: ["notifications"] }); client.invalidateQueries({ queryKey: ["notification-count"] }); } });
  const markAll = useMutation({ mutationFn: pharmacyApi.markAllRead, onSuccess: () => { client.invalidateQueries({ queryKey: ["notifications"] }); client.invalidateQueries({ queryKey: ["notification-count"] }); } });
  const count = useQuery({ queryKey: ["notification-count"], queryFn: pharmacyApi.unreadCount });
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Notifications</Text><Text style={s.note}>{count.data?.unread_count ?? 0} unread</Text>{(count.data?.unread_count ?? 0) > 0 ? <Pressable style={s.markAll} onPress={() => markAll.mutate()}><Text style={s.markText}>Mark all read</Text></Pressable> : null}{(q.data?.results ?? []).map(item => <Pressable key={item.id} onPress={() => !item.is_read && mark.mutate(item.id)} style={s.card}><Text style={s.name}>{item.title}</Text><Text style={s.note}>{item.message}</Text><Text style={s.status}>{item.is_read ? "Read" : "Tap to mark read"}</Text></Pressable>)}</ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, color: "#142A27", fontWeight: "800" }, card: { backgroundColor: "white", padding: 16, borderRadius: 13, gap: 7 }, name: { color: "#142A27", fontWeight: "800" }, note: { color: "#71817D" }, status: { color: "#087E70", fontWeight: "700" }, markAll: { padding: 11, backgroundColor: "#D7EEE9", borderRadius: 9, alignItems: "center" }, markText: { color: "#087E70", fontWeight: "800" } });
