import { router, useLocalSearchParams } from "expo-router";
import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  cancelOrder,
  getOrder,
  type CustomerOrder,
} from "@/services/healthcare";
import { Status } from "../orders";

export default function OrderDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();

  const [order, setOrder] = useState<CustomerOrder | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function fetchOrder() {
      try {
        const result = await getOrder(Number(id));
        if (active) setOrder(result);
      } catch (err: any) {
        if (active) setError(err?.message || "Unable to load order.");
      } finally {
        if (active) setLoading(false);
      }
    }

    void fetchOrder();
    return () => {
      active = false;
    };
  }, [id]);

  function confirmCancel() {
    Alert.alert("Cancel order", "Are you sure you want to cancel this order?", [
      { text: "Keep order", style: "cancel" },
      {
        text: "Cancel order",
        style: "destructive",
        onPress: async () => {
          try {
            const updated = await cancelOrder(Number(id));
            setOrder(updated);
          } catch (error: any) {
            Alert.alert(
              "Unable to cancel",
              error?.message || "This order cannot be cancelled.",
            );
          }
        },
      },
    ]);
  }

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#087E70" />
      </View>
    );
  }

  if (!order) {
    return (
      <View style={styles.center}>
        <Text>{error || "Order not found."}</Text>
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.back}>‹ Back</Text>
        </Pressable>

        <Text style={styles.heading}>Order details</Text>
        <Text style={styles.number}>{order.order_number}</Text>

        <View style={styles.card}>
          <View style={styles.row}>
            <Text style={styles.label}>Order status</Text>
            <Status status={order.status} />
          </View>
          <Text style={styles.facility}>{order.facility_name}</Text>
          <Text style={styles.date}>
            Placed {new Date(order.created_at).toLocaleString()}
          </Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Items</Text>

          {order.items.map((item) => (
            <View key={item.id} style={styles.item}>
              <View style={{ flex: 1 }}>
                <Text style={styles.itemName}>{item.medicine_name}</Text>
                <Text style={styles.itemMeta}>
                  {item.medicine_strength} · Qty {item.quantity}
                </Text>
              </View>
              <Text style={styles.price}>
                KSh {Number(item.line_total).toLocaleString("en-KE")}
              </Text>
            </View>
          ))}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Delivery information</Text>
          <Text style={styles.address}>
            {order.delivery_address}, {order.delivery_town},{" "}
            {order.delivery_county}
          </Text>
          <Text style={styles.date}>{order.delivery_phone}</Text>
          {order.delivery_instructions ? (
            <Text style={styles.date}>{order.delivery_instructions}</Text>
          ) : null}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Payment summary</Text>
          <SummaryRow label="Subtotal" value={order.subtotal} />
          <SummaryRow label="Delivery" value={order.delivery_fee} />
          <SummaryRow label="Total" value={order.total} bold />
          <Text style={styles.date}>
            {order.payment_method.replaceAll("_", " ")} · {order.payment_status}
          </Text>
        </View>

        {order.status === "PENDING" && (
          <Pressable onPress={confirmCancel} style={styles.cancelButton}>
            <Text style={styles.cancelText}>Cancel order</Text>
          </Pressable>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

function SummaryRow({
  label,
  value,
  bold,
}: {
  label: string;
  value: string;
  bold?: boolean;
}) {
  return (
    <View style={styles.row}>
      <Text style={bold ? styles.totalLabel : styles.label}>{label}</Text>
      <Text style={bold ? styles.totalValue : styles.price}>
        KSh {Number(value).toLocaleString("en-KE")}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 40 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  back: { color: "#087E70", fontWeight: "800", marginBottom: 18 },
  heading: { color: "#142A27", fontSize: 24, fontWeight: "800" },
  number: {
    color: "#087E70",
    fontWeight: "800",
    marginTop: 6,
    marginBottom: 18,
  },
  card: {
    backgroundColor: "#FFFFFF",
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    padding: 16,
    marginBottom: 13,
  },
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 7,
  },
  label: { color: "#71817D", fontSize: 12 },
  sectionTitle: {
    color: "#142A27",
    fontWeight: "800",
    fontSize: 15,
    marginBottom: 12,
  },
  facility: {
    color: "#142A27",
    fontSize: 14,
    fontWeight: "800",
    marginTop: 13,
  },
  date: { color: "#71817D", fontSize: 10, marginTop: 7 },
  item: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: 11,
    borderTopWidth: 1,
    borderTopColor: "#EEF2F0",
  },
  itemName: { color: "#142A27", fontWeight: "700", fontSize: 12 },
  itemMeta: { color: "#71817D", fontSize: 10, marginTop: 5 },
  price: { color: "#142A27", fontSize: 12, fontWeight: "700" },
  address: { color: "#142A27", fontSize: 12, lineHeight: 20 },
  totalLabel: { color: "#142A27", fontWeight: "900" },
  totalValue: { color: "#087E70", fontWeight: "900", fontSize: 15 },
  cancelButton: {
    backgroundColor: "#FDEDEC",
    padding: 15,
    borderRadius: 11,
    alignItems: "center",
  },
  cancelText: { color: "#C0392B", fontWeight: "800" },
});
