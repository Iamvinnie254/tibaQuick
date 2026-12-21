import { router } from "expo-router";
import React from "react";
import {
  Alert,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useCart } from "@/context/CartContext";

export default function CartScreen() {
  const {
    items,
    facilityName,
    changeQuantity,
    removeItem,
    subtotal,
    clearCart,
  } = useCart();

  const total = subtotal();

  function confirmClear() {
    Alert.alert("Clear cart", "Remove all items from your cart?", [
      { text: "Keep items", style: "cancel" },
      {
        text: "Clear cart",
        style: "destructive",
        onPress: clearCart,
      },
    ]);
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>Your cart</Text>
        <Text style={styles.subtitle}>Review your items before checkout.</Text>

        {items.length === 0 ? (
          <View style={styles.empty}>
            <Text style={styles.emptyTitle}>Your cart is empty</Text>
            <Text style={styles.emptyText}>
              Explore pharmacies and add medicines to your cart.
            </Text>
            <Pressable
              style={styles.primaryButton}
              onPress={() => router.push("/(app)/explore")}
            >
              <Text style={styles.primaryButtonText}>Find a pharmacy</Text>
            </Pressable>
          </View>
        ) : (
          <>
            <View style={styles.facility}>
              <Text style={styles.facilityLabel}>Fulfilled by</Text>
              <Text style={styles.facilityName}>{facilityName}</Text>
            </View>

            {items.map((item) => {
              const medicine = item.listing.medicine;
              const lineTotal = Number(item.listing.price) * item.quantity;

              return (
                <View key={item.listing.id} style={styles.item}>
                  <View style={styles.itemIcon}>
                    <Text style={styles.itemIconText}>Rx</Text>
                  </View>

                  <View style={styles.itemInfo}>
                    <Text style={styles.itemName}>{medicine.name}</Text>
                    <Text style={styles.itemMeta}>
                      {medicine.strength || medicine.dosage_form}
                    </Text>
                    <Text style={styles.itemPrice}>
                      KSh {Number(item.listing.price).toLocaleString("en-KE")}
                    </Text>

                    <View style={styles.quantityRow}>
                      <Pressable
                        onPress={() =>
                          changeQuantity(item.listing.id, item.quantity - 1)
                        }
                        style={styles.quantityButton}
                      >
                        <Text style={styles.quantityButtonText}>−</Text>
                      </Pressable>

                      <Text style={styles.quantity}>{item.quantity}</Text>

                      <Pressable
                        onPress={() =>
                          changeQuantity(item.listing.id, item.quantity + 1)
                        }
                        style={styles.quantityButton}
                      >
                        <Text style={styles.quantityButtonText}>+</Text>
                      </Pressable>

                      <Pressable
                        onPress={() => removeItem(item.listing.id)}
                        style={styles.removeButton}
                      >
                        <Text style={styles.removeText}>Remove</Text>
                      </Pressable>
                    </View>
                  </View>

                  <Text style={styles.lineTotal}>
                    KSh {lineTotal.toLocaleString("en-KE")}
                  </Text>
                </View>
              );
            })}

            <Pressable onPress={confirmClear} style={styles.clearButton}>
              <Text style={styles.clearText}>Clear cart</Text>
            </Pressable>

            <View style={styles.summary}>
              <View style={styles.summaryRow}>
                <Text style={styles.summaryLabel}>Subtotal</Text>
                <Text style={styles.summaryValue}>
                  KSh {total.toLocaleString("en-KE")}
                </Text>
              </View>

              <View style={styles.summaryRow}>
                <Text style={styles.summaryLabel}>Delivery fee</Text>
                <Text style={styles.summaryValue}>Calculated later</Text>
              </View>

              <Text style={styles.disclaimer}>
                The final delivery fee and order acceptance will be confirmed by
                the service provider.
              </Text>

              <Pressable
                onPress={() => router.push("/(app)/checkout")}
                style={styles.primaryButton}
              >
                <Text style={styles.primaryButtonText}>
                  Continue to checkout
                </Text>
              </Pressable>
            </View>
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 40 },
  heading: { fontSize: 25, fontWeight: "800", color: "#142A27" },
  subtitle: { color: "#71817D", marginTop: 6, marginBottom: 22 },
  empty: {
    padding: 25,
    borderRadius: 17,
    backgroundColor: "#FFFFFF",
    alignItems: "center",
    marginTop: 30,
  },
  emptyTitle: { color: "#142A27", fontWeight: "800", fontSize: 17 },
  emptyText: {
    color: "#71817D",
    fontSize: 12,
    textAlign: "center",
    marginTop: 9,
    lineHeight: 19,
  },
  facility: {
    backgroundColor: "#E6F4F0",
    borderRadius: 12,
    padding: 14,
    marginBottom: 14,
  },
  facilityLabel: { color: "#71817D", fontSize: 11 },
  facilityName: {
    color: "#087E70",
    fontSize: 14,
    fontWeight: "800",
    marginTop: 4,
  },
  item: {
    flexDirection: "row",
    alignItems: "flex-start",
    backgroundColor: "#FFFFFF",
    padding: 14,
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    marginBottom: 11,
  },
  itemIcon: {
    width: 42,
    height: 42,
    borderRadius: 12,
    backgroundColor: "#E6F4F0",
    alignItems: "center",
    justifyContent: "center",
    marginRight: 11,
  },
  itemIconText: { color: "#087E70", fontWeight: "900" },
  itemInfo: { flex: 1 },
  itemName: { color: "#142A27", fontWeight: "800", fontSize: 13 },
  itemMeta: { color: "#71817D", fontSize: 10, marginTop: 4 },
  itemPrice: { color: "#087E70", fontWeight: "800", marginTop: 6 },
  lineTotal: {
    color: "#142A27",
    fontWeight: "800",
    fontSize: 11,
    marginLeft: 5,
  },
  quantityRow: {
    flexDirection: "row",
    alignItems: "center",
    marginTop: 10,
    gap: 12,
  },
  quantityButton: {
    width: 27,
    height: 27,
    borderRadius: 8,
    backgroundColor: "#E6F4F0",
    alignItems: "center",
    justifyContent: "center",
  },
  quantityButtonText: { color: "#087E70", fontSize: 17, fontWeight: "800" },
  quantity: { color: "#142A27", fontWeight: "800" },
  removeButton: { marginLeft: 4 },
  removeText: { color: "#C0392B", fontSize: 10, fontWeight: "700" },
  clearButton: { alignSelf: "flex-end", padding: 8 },
  clearText: { color: "#C0392B", fontWeight: "700", fontSize: 12 },
  summary: {
    backgroundColor: "#FFFFFF",
    padding: 17,
    borderRadius: 15,
    marginTop: 10,
    borderWidth: 1,
    borderColor: "#E2EAE6",
  },
  summaryRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: 8,
  },
  summaryLabel: { color: "#71817D", fontSize: 13 },
  summaryValue: { color: "#142A27", fontWeight: "800", fontSize: 13 },
  disclaimer: {
    color: "#71817D",
    fontSize: 10,
    lineHeight: 16,
    marginTop: 8,
    marginBottom: 10,
  },
  primaryButton: {
    backgroundColor: "#087E70",
    padding: 15,
    borderRadius: 11,
    alignItems: "center",
    marginTop: 15,
  },
  primaryButtonText: { color: "#FFFFFF", fontWeight: "800" },
});
