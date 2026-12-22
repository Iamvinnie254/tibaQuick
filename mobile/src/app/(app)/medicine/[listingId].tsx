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

import { useCart } from "@/context/CartContext";
import {
  getMedicineListing,
  type FacilityMedicine,
} from "@/services/healthcare";

export default function MedicineDetailScreen() {
  const { listingId } = useLocalSearchParams<{ listingId: string }>();
  const id = Number(listingId);

  const [listing, setListing] = useState<FacilityMedicine | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const addItem = useCart((state) => state.addItem);

  useEffect(() => {
    let active = true;

    getMedicineListing(id)
      .then((result) => {
        if (active) setListing(result);
      })
      .catch((err: any) => {
        if (active) setError(err?.message || "Unable to load medicine.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [id]);

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#087E70" />
      </View>
    );
  }

  if (!listing) {
    return (
      <View style={styles.center}>
        <Text>{error || "Medicine listing not found."}</Text>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.link}>Go back</Text>
        </Pressable>
      </View>
    );
  }

  const medicine = listing.medicine;

  function handleAdd() {
    const result = addItem(listing!);

    if (result === "needs-confirmation") {
      Alert.alert(
        "Switch pharmacy?",
        `Your current cart from another pharmacy will be replaced with items from ${listing!.facility_name}.`,
        [
          { text: "Keep current cart", style: "cancel" },
          {
            text: "Replace cart",
            style: "destructive",
            onPress: () => {
              addItem(listing!, true);
              Alert.alert("Added to cart", `${medicine.name} has been added.`, [
                { text: "Continue shopping", onPress: () => router.back() },
                { text: "View cart", onPress: () => router.push("/(app)/cart") },
              ]);
            },
          },
        ],
      );
      return;
    }

    Alert.alert(
      "Added to cart",
      `${medicine.name} has been added to your cart.`,
      [
        { text: "Continue shopping", onPress: () => router.back() },
        {
          text: "View cart",
          onPress: () => router.push("/(app)/cart"),
        },
      ],
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.link}>‹ Back</Text>
        </Pressable>

        <View style={styles.productIcon}>
          <Text style={styles.productIconText}>Rx</Text>
        </View>

        <Text style={styles.name}>{medicine.name}</Text>
        {!!medicine.generic_name && (
          <Text style={styles.generic}>{medicine.generic_name}</Text>
        )}

        <View style={styles.card}>
          <Info label="Strength" value={medicine.strength || "Not specified"} />
          <Info
            label="Dosage form"
            value={medicine.dosage_form || "Not specified"}
          />
          <Info label="Category" value={medicine.category_name} />
          <Info label="Brand" value={medicine.brand_name || "Not specified"} />
          <Info
            label="Prescription"
            value={medicine.requires_prescription ? "Required" : "Not required"}
          />
          <Info label="Pharmacy" value={listing.facility_name} />
          <Info
            label="Availability"
            value={`${listing.stock_quantity} in stock`}
          />
        </View>

        <Text style={styles.descriptionTitle}>Description</Text>
        <Text style={styles.description}>
          {medicine.description || "No additional description provided."}
        </Text>

        {medicine.requires_prescription && (
          <View style={styles.warning}>
            <Text style={styles.warningTitle}>Prescription required</Text>
            <Text style={styles.warningText}>
              This medicine can only be ordered after the pharmacy has reviewed
              and approved your prescription.
            </Text>
            <Pressable
              onPress={() =>
                router.push({
                  pathname: "/(app)/prescriptions",
                  params: { facilityId: String(listing!.facility) },
                })
              }
            >
              <Text style={styles.warningLink}>Upload prescription</Text>
            </Pressable>
          </View>
        )}

        <Text style={styles.price}>
          KSh {Number(listing.price).toLocaleString("en-KE")}
        </Text>

        <Pressable
          onPress={handleAdd}
          disabled={!listing.in_stock}
          style={[styles.addButton, !listing.in_stock && styles.disabled]}
        >
          <Text style={styles.addButtonText}>
            {listing.in_stock ? "Add to cart" : "Out of stock"}
          </Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.infoRow}>
      <Text style={styles.infoLabel}>{label}</Text>
      <Text style={styles.infoValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 22, paddingBottom: 40 },
  center: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "#F5F8F7",
    padding: 20,
  },
  link: { color: "#087E70", fontWeight: "800", marginBottom: 22 },
  productIcon: {
    width: 75,
    height: 75,
    backgroundColor: "#E6F4F0",
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 18,
  },
  productIconText: { color: "#087E70", fontSize: 29, fontWeight: "900" },
  name: { color: "#142A27", fontSize: 25, fontWeight: "800" },
  generic: { color: "#71817D", fontSize: 13, marginTop: 6 },
  card: {
    backgroundColor: "#FFFFFF",
    padding: 16,
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    marginTop: 23,
  },
  infoRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: "#EEF2F0",
    gap: 15,
  },
  infoLabel: { color: "#71817D", fontSize: 12 },
  infoValue: {
    color: "#142A27",
    fontSize: 12,
    fontWeight: "700",
    flexShrink: 1,
    textAlign: "right",
  },
  descriptionTitle: {
    fontSize: 16,
    color: "#142A27",
    fontWeight: "800",
    marginTop: 22,
  },
  description: { color: "#71817D", fontSize: 13, lineHeight: 21, marginTop: 8 },
  warning: {
    backgroundColor: "#FFF5E8",
    borderRadius: 13,
    padding: 15,
    marginTop: 20,
  },
  warningTitle: { color: "#8A4B0A", fontWeight: "800" },
  warningText: { color: "#805A32", fontSize: 12, lineHeight: 19, marginTop: 6 },
  warningLink: { color: "#087E70", fontWeight: "800", marginTop: 10 },
  price: {
    color: "#087E70",
    fontWeight: "900",
    fontSize: 24,
    marginTop: 25,
  },
  addButton: {
    backgroundColor: "#087E70",
    padding: 16,
    borderRadius: 12,
    alignItems: "center",
    marginTop: 15,
  },
  addButtonText: { color: "#FFFFFF", fontWeight: "800" },
  disabled: { opacity: 0.5 },
});
