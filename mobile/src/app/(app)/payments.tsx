import { useQuery } from "@tanstack/react-query";
import { Link } from "expo-router";
import {
  ActivityIndicator,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { getPaymentHistory } from "@/services/healthcare";

export default function PaymentsScreen() {
  const query = useQuery({
    queryKey: ["payment-history"],
    queryFn: getPaymentHistory,
  });
  return (
    <SafeAreaView style={s.safe}>
      <ScrollView contentContainerStyle={s.body}>
        <Text style={s.title}>Payments</Text>
        <Text style={s.note}>Your M-Pesa transaction history and receipts</Text>
        {query.isLoading ? <ActivityIndicator color="#087E70" /> : null}
        {query.isError ? (
          <Text style={s.note}>
            Could not load payments. Check your connection and retry.
          </Text>
        ) : null}
        {query.data?.length === 0 ? (
          <Text style={s.card}>No payments yet.</Text>
        ) : null}
        {query.data?.map((p) => (
          <View key={p.reference} style={s.card}>
            <Text style={s.head}>
              Order #{p.order} · KSh {p.amount}
            </Text>
            <Text style={s.note}>
              {p.status} · {new Date(p.created_at).toLocaleDateString()}
            </Text>
            <Text style={s.note}>
              {p.receipt_number
                ? `M-Pesa receipt: ${p.receipt_number}`
                : p.result_description || "Awaiting payment confirmation"}
            </Text>
          </View>
        ))}
        <Link href="/(app)/orders" style={s.link}>
          View orders
        </Link>
      </ScrollView>
    </SafeAreaView>
  );
}
const s = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#F5F8F7" },
  body: { padding: 20, gap: 12 },
  title: { fontSize: 25, fontWeight: "800", color: "#142A27" },
  note: { color: "#71817D" },
  card: {
    backgroundColor: "white",
    padding: 16,
    borderRadius: 12,
    gap: 6,
    color: "#142A27",
  },
  head: { fontWeight: "800", color: "#142A27" },
  link: { color: "#087E70", fontWeight: "700", padding: 12 },
});
