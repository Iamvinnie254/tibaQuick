import { router, useLocalSearchParams } from "expo-router";
import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  getFacility,
  getFacilityMedicines,
  type Facility,
  type FacilityMedicine,
} from "@/services/healthcare";
import { useCart } from "@/context/CartContext";

export default function FacilityDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const facilityId = Number(id);

  const [facility, setFacility] = useState<Facility | null>(null);
  const [medicines, setMedicines] = useState<FacilityMedicine[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const itemCount = useCart((state) => state.itemCount());

  useEffect(() => {
    let active = true;

    async function load() {
      setLoading(true);
      setError("");

      try {
        const [facilityData, medicineData] = await Promise.all([
          getFacility(facilityId),
          getFacilityMedicines(facilityId),
        ]);

        if (active) {
          setFacility(facilityData);
          setMedicines(medicineData);
        }
      } catch (err: any) {
        if (active) setError(err?.message || "Unable to load this facility.");
      } finally {
        if (active) setLoading(false);
      }
    }

    if (Number.isFinite(facilityId)) load();

    return () => {
      active = false;
    };
  }, [facilityId]);

  async function searchMedicines(value: string) {
    setSearch(value);

    try {
      const result = await getFacilityMedicines(facilityId, value);
      setMedicines(result);
    } catch {
      // Keep the existing results visible if a search request fails.
    }
  }

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#087E70" />
      </View>
    );
  }

  if (error || !facility) {
    return (
      <View style={styles.center}>
        <Text style={styles.error}>{error || "Facility not found."}</Text>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.backLink}>Go back</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.backLink}>‹ Back to facilities</Text>
        </Pressable>

        <View style={styles.hero}>
          <View style={styles.icon}>
            <Text style={styles.iconText}>
              {facility.facility_type === "PHARMACY" ? "Rx" : "H"}
            </Text>
          </View>

          <Text style={styles.name}>{facility.name}</Text>
          <Text style={styles.type}>{facility.facility_type_display}</Text>
          <Text
            style={[
              styles.openStatus,
              facility.is_open ? styles.open : styles.closed,
            ]}
          >
            {facility.is_open ? "Open now" : "Closed now"}
          </Text>

          {facility.is_verified && (
            <Text style={styles.verified}>Verified facility</Text>
          )}

          <Text style={styles.address}>
            {facility.address}, {facility.town}, {facility.county}
          </Text>

          {facility.phone_number ? (
            <Text style={styles.contact}>Phone: {facility.phone_number}</Text>
          ) : null}

          {facility.operating_hours ? (
            <Text style={styles.contact}>
              Operating hours: {facility.operating_hours}
            </Text>
          ) : null}

          {facility.description ? (
            <Text style={styles.description}>{facility.description}</Text>
          ) : null}
        </View>

        {facility.facility_type === "PHARMACY" ? (
          <>
            <Text style={styles.sectionTitle}>Available medicines</Text>

            <TextInput
              style={styles.search}
              value={search}
              onChangeText={searchMedicines}
              placeholder="Search medicines at this pharmacy"
              placeholderTextColor="#8A9995"
            />

            {medicines.length === 0 ? (
              <Text style={styles.empty}>
                No available medicine listings found.
              </Text>
            ) : (
              medicines.map((listing) => (
                <Pressable
                  key={listing.id}
                  style={styles.medicineCard}
                  onPress={() =>
                    router.push({
                      pathname: "/(app)/medicine/[listingId]",
                      params: { listingId: String(listing.id) },
                    })
                  }
                >
                  <View style={styles.medicineIcon}>
                    <Text style={styles.medicineIconText}>Rx</Text>
                  </View>

                  <View style={styles.medicineInfo}>
                    <Text style={styles.medicineName}>
                      {listing.medicine.name}
                    </Text>
                    <Text style={styles.medicineMeta}>
                      {listing.medicine.strength || "Standard strength"} ·{" "}
                      {listing.medicine.dosage_form || "Medicine"}
                    </Text>
                    {listing.medicine.requires_prescription && (
                      <Text style={styles.prescriptionTag}>
                        Prescription required
                      </Text>
                    )}
                    <Text style={styles.price}>
                      KSh {Number(listing.price).toLocaleString("en-KE")}
                    </Text>
                    <Text style={styles.stock}>
                      {listing.stock_quantity} available
                    </Text>
                  </View>

                  <Text style={styles.arrow}>›</Text>
                </Pressable>
              ))
            )}
          </>
        ) : (
          <View style={styles.notice}>
            <Text style={styles.noticeTitle}>Facility information</Text>
            <Text style={styles.description}>
              Contact this facility directly for services, appointments and
              availability.
            </Text>
          </View>
        )}
      </ScrollView>

      {itemCount > 0 && (
        <Pressable
          style={styles.cartButton}
          onPress={() => router.push("/(app)/cart")}
        >
          <Text style={styles.cartButtonText}>
            View cart · {itemCount} items
          </Text>
        </Pressable>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 100 },
  center: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "#F5F8F7",
    padding: 25,
  },
  backLink: { color: "#087E70", fontWeight: "700", marginBottom: 17 },
  hero: {
    backgroundColor: "#FFFFFF",
    borderRadius: 18,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    padding: 20,
    marginBottom: 25,
  },
  icon: {
    height: 55,
    width: 55,
    backgroundColor: "#E6F4F0",
    borderRadius: 16,
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 14,
  },
  iconText: { fontSize: 22, fontWeight: "900", color: "#087E70" },
  name: { fontSize: 22, fontWeight: "800", color: "#142A27" },
  type: { color: "#087E70", fontSize: 12, marginTop: 5 },
  openStatus: { fontSize: 11, fontWeight: "800", marginTop: 7 },
  open: { color: "#087E70" },
  closed: { color: "#A65B12" },
  verified: {
    alignSelf: "flex-start",
    color: "#087E70",
    backgroundColor: "#E6F4F0",
    padding: 6,
    borderRadius: 5,
    fontSize: 10,
    fontWeight: "800",
    marginTop: 9,
  },
  address: { color: "#52645F", fontSize: 13, marginTop: 12 },
  contact: { color: "#71817D", fontSize: 12, marginTop: 8 },
  description: {
    color: "#71817D",
    fontSize: 13,
    lineHeight: 20,
    marginTop: 12,
  },
  sectionTitle: {
    fontSize: 19,
    fontWeight: "800",
    color: "#142A27",
    marginBottom: 14,
  },
  search: {
    height: 48,
    borderRadius: 11,
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#DCE6E2",
    paddingHorizontal: 13,
    marginBottom: 14,
    color: "#142A27",
  },
  medicineCard: {
    flexDirection: "row",
    backgroundColor: "#FFFFFF",
    padding: 14,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    marginBottom: 10,
    alignItems: "center",
  },
  medicineIcon: {
    height: 43,
    width: 43,
    borderRadius: 12,
    backgroundColor: "#E6F4F0",
    alignItems: "center",
    justifyContent: "center",
    marginRight: 12,
  },
  medicineIconText: { color: "#087E70", fontWeight: "900" },
  medicineInfo: { flex: 1 },
  medicineName: { color: "#142A27", fontSize: 14, fontWeight: "800" },
  medicineMeta: { color: "#71817D", fontSize: 11, marginTop: 4 },
  prescriptionTag: { color: "#A65B12", fontSize: 10, marginTop: 5 },
  price: { color: "#087E70", fontWeight: "800", marginTop: 7 },
  stock: { color: "#71817D", fontSize: 10, marginTop: 3 },
  arrow: { fontSize: 25, color: "#8A9995", marginLeft: 8 },
  empty: { color: "#71817D", textAlign: "center", marginTop: 25 },
  error: { color: "#C0392B", textAlign: "center", marginBottom: 15 },
  notice: {
    padding: 18,
    backgroundColor: "#FFFFFF",
    borderRadius: 15,
  },
  noticeTitle: { color: "#142A27", fontWeight: "800" },
  cartButton: {
    position: "absolute",
    bottom: 15,
    left: 20,
    right: 20,
    padding: 16,
    backgroundColor: "#087E70",
    borderRadius: 13,
    alignItems: "center",
  },
  cartButtonText: { color: "#FFFFFF", fontWeight: "800" },
});
