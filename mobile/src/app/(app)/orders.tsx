import { router } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getOrders, type CustomerOrder } from "@/services/healthcare";

export default function OrdersScreen() {
  const [orders, setOrders] = useState<CustomerOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      setOrders(await getOrders());
    } catch (err: any) {
      setError(err?.message || "Unable to load your orders.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    async function fetchOrders() {
      try {
        const result = await getOrders();
        if (active) setOrders(result);
      } catch (err: any) {
        if (active) setError(err?.message || "Unable to load your orders.");
      } finally {
        if (active) setLoading(false);
      }
    }

    void fetchOrders();
    return () => {
      active = false;
    };
  }, []);

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>My orders</Text>
        <Text style={styles.subtitle}>
          View your orders and delivery progress.
        </Text>

        <Pressable onPress={load} style={styles.refresh}>
          <Text style={styles.refreshText}>Refresh orders</Text>
        </Pressable>

        {loading ? (
          <ActivityIndicator
            size="large"
            color="#087E70"
            style={{ marginTop: 35 }}
          />
        ) : error ? (
          <Text style={styles.error}>{error}</Text>
        ) : orders.length === 0 ? (
          <View style={styles.empty}>
            <Text style={styles.emptyTitle}>No orders yet</Text>
            <Text style={styles.emptyText}>
              Your orders will appear here after checkout.
            </Text>
            <Pressable
              onPress={() => router.push("/(app)/explore")}
              style={styles.button}
            >
              <Text style={styles.buttonText}>Explore pharmacies</Text>
            </Pressable>
          </View>
        ) : (
          orders.map((order) => (
            <Pressable
              key={order.id}
              onPress={() =>
                router.push({
                  pathname: "/(app)/order/[id]",
                  params: { id: String(order.id) },
                })
              }
              style={styles.orderCard}
            >
              <View style={styles.orderTop}>
                <Text style={styles.orderNumber}>{order.order_number}</Text>
                <Status status={order.status} />
              </View>

              <Text style={styles.facility}>{order.facility_name}</Text>
              <Text style={styles.items}>
                {order.items.length} different item(s)
              </Text>

              <View style={styles.bottom}>
                <Text style={styles.date}>
                  {new Date(order.created_at).toLocaleDateString()}
                </Text>
                <Text style={styles.total}>
                  KSh {Number(order.total).toLocaleString("en-KE")}
                </Text>
              </View>
            </Pressable>
          ))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

export function Status({ status }: { status: string }) {
  return (
    <View style={styles.status}>
      <Text style={styles.statusText}>{status.replaceAll("_", " ")}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 40 },
  heading: { color: "#142A27", fontSize: 25, fontWeight: "800" },
  subtitle: { color: "#71817D", fontSize: 12, marginTop: 6 },
  refresh: { alignSelf: "flex-end", padding: 9 },
  refreshText: { color: "#087E70", fontWeight: "800", fontSize: 11 },
  orderCard: {
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#E2EAE6",
    borderRadius: 15,
    padding: 16,
    marginBottom: 12,
  },
  orderTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  orderNumber: { color: "#142A27", fontWeight: "900", fontSize: 13 },
  status: {
    backgroundColor: "#E6F4F0",
    paddingHorizontal: 8,
    paddingVertical: 5,
    borderRadius: 6,
  },
  statusText: { color: "#087E70", fontSize: 9, fontWeight: "900" },
  facility: { color: "#52645F", fontSize: 12, marginTop: 12 },
  items: { color: "#71817D", fontSize: 10, marginTop: 5 },
  bottom: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginTop: 15,
  },
  date: { color: "#71817D", fontSize: 10 },
  total: { color: "#087E70", fontWeight: "900", fontSize: 13 },
  error: { color: "#C0392B", marginTop: 20 },
  empty: {
    alignItems: "center",
    backgroundColor: "#FFFFFF",
    padding: 25,
    borderRadius: 15,
    marginTop: 20,
  },
  emptyTitle: { color: "#142A27", fontWeight: "800", fontSize: 17 },
  emptyText: {
    color: "#71817D",
    fontSize: 12,
    marginTop: 8,
    textAlign: "center",
  },
  button: {
    backgroundColor: "#087E70",
    padding: 13,
    borderRadius: 10,
    marginTop: 17,
  },
  buttonText: { color: "#FFFFFF", fontWeight: "800", fontSize: 12 },
});
