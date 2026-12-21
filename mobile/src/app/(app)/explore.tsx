import { router } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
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
  getFacilities,
  type Facility,
  type FacilityType,
} from "@/services/healthcare";

const FILTERS: { label: string; value: FacilityType | "" }[] = [
  { label: "All", value: "" },
  { label: "Pharmacies", value: "PHARMACY" },
  { label: "Hospitals", value: "HOSPITAL" },
  { label: "Clinics", value: "CLINIC" },
];

export default function ExploreScreen() {
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [filter, setFilter] = useState<FacilityType | "">("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadFacilities = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const result = await getFacilities({
        type: filter || undefined,
        search: search.trim() || undefined,
      });

      setFacilities(result);
    } catch (err: any) {
      setError(err?.message || "Unable to load healthcare facilities.");
    } finally {
      setLoading(false);
    }
  }, [filter, search]);

  useEffect(() => {
    const timer = setTimeout(loadFacilities, 300);
    return () => clearTimeout(timer);
  }, [loadFacilities]);

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>Explore healthcare</Text>
        <Text style={styles.subtitle}>
          Find pharmacies, hospitals and clinics.
        </Text>

        <TextInput
          value={search}
          onChangeText={setSearch}
          placeholder="Search facility, town or county"
          placeholderTextColor="#8A9995"
          style={styles.search}
        />

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.filters}
        >
          {FILTERS.map((item) => (
            <Pressable
              key={item.label}
              onPress={() => setFilter(item.value)}
              style={[
                styles.filter,
                filter === item.value && styles.filterActive,
              ]}
            >
              <Text
                style={[
                  styles.filterText,
                  filter === item.value && styles.filterTextActive,
                ]}
              >
                {item.label}
              </Text>
            </Pressable>
          ))}
        </ScrollView>

        <View style={styles.resultsHeader}>
          <Text style={styles.resultsTitle}>Available facilities</Text>
          <Pressable onPress={loadFacilities}>
            <Text style={styles.refresh}>Refresh</Text>
          </Pressable>
        </View>

        {loading ? (
          <ActivityIndicator
            size="large"
            color="#087E70"
            style={styles.loader}
          />
        ) : error ? (
          <View style={styles.empty}>
            <Text style={styles.emptyTitle}>Unable to load facilities</Text>
            <Text style={styles.emptyText}>{error}</Text>
            <Pressable onPress={loadFacilities} style={styles.retry}>
              <Text style={styles.retryText}>Try again</Text>
            </Pressable>
          </View>
        ) : facilities.length === 0 ? (
          <View style={styles.empty}>
            <Text style={styles.emptyTitle}>No facilities found</Text>
            <Text style={styles.emptyText}>
              Try another search or category.
            </Text>
          </View>
        ) : (
          facilities.map((facility) => (
            <Pressable
              key={facility.id}
              onPress={() =>
                router.push({
                  pathname: "/(app)/facility/[id]",
                  params: { id: String(facility.id) },
                })
              }
              style={styles.facilityCard}
            >
              <View style={styles.facilityIcon}>
                <Text style={styles.facilityIconText}>
                  {facility.facility_type === "PHARMACY"
                    ? "Rx"
                    : facility.facility_type === "HOSPITAL"
                      ? "H"
                      : "C"}
                </Text>
              </View>

              <View style={styles.facilityInfo}>
                <View style={styles.nameRow}>
                  <Text style={styles.facilityName}>{facility.name}</Text>
                  {facility.is_verified && (
                    <Text style={styles.verified}>Verified</Text>
                  )}
                </View>

                <Text style={styles.facilityType}>
                  {facility.facility_type_display}
                </Text>

                <Text style={styles.facilityAddress}>
                  {facility.address}, {facility.town}, {facility.county}
                </Text>

                <Text style={styles.facilityHours}>
                  {facility.operating_hours || "Contact facility for hours"}
                </Text>
              </View>

              <Text style={styles.chevron}>›</Text>
            </Pressable>
          ))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 40 },
  heading: { fontSize: 24, fontWeight: "800", color: "#142A27" },
  subtitle: { color: "#71817D", marginTop: 6, marginBottom: 20 },
  search: {
    height: 50,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#DCE6E2",
    backgroundColor: "#FFFFFF",
    paddingHorizontal: 15,
    color: "#142A27",
  },
  filters: { gap: 9, paddingVertical: 17 },
  filter: {
    paddingHorizontal: 17,
    paddingVertical: 10,
    borderRadius: 20,
    backgroundColor: "#FFFFFF",
    borderWidth: 1,
    borderColor: "#DCE6E2",
  },
  filterActive: { backgroundColor: "#087E70", borderColor: "#087E70" },
  filterText: { color: "#52645F", fontSize: 12, fontWeight: "700" },
  filterTextActive: { color: "#FFFFFF" },
  resultsHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 13,
  },
  resultsTitle: { fontSize: 17, fontWeight: "800", color: "#142A27" },
  refresh: { color: "#087E70", fontWeight: "700" },
  loader: { marginTop: 45 },
  facilityCard: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#FFFFFF",
    borderRadius: 16,
    padding: 14,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    marginBottom: 12,
  },
  facilityIcon: {
    width: 48,
    height: 48,
    borderRadius: 14,
    backgroundColor: "#E6F4F0",
    alignItems: "center",
    justifyContent: "center",
    marginRight: 12,
  },
  facilityIconText: {
    color: "#087E70",
    fontWeight: "900",
    fontSize: 18,
  },
  facilityInfo: { flex: 1 },
  nameRow: { flexDirection: "row", alignItems: "center", flexWrap: "wrap" },
  facilityName: {
    color: "#142A27",
    fontWeight: "800",
    fontSize: 14,
    flexShrink: 1,
  },
  verified: {
    fontSize: 9,
    color: "#087E70",
    backgroundColor: "#E6F4F0",
    paddingHorizontal: 6,
    paddingVertical: 3,
    borderRadius: 5,
    marginLeft: 6,
  },
  facilityType: { color: "#087E70", fontSize: 11, marginTop: 4 },
  facilityAddress: {
    color: "#71817D",
    fontSize: 11,
    lineHeight: 17,
    marginTop: 5,
  },
  facilityHours: { color: "#71817D", fontSize: 10, marginTop: 4 },
  chevron: { fontSize: 25, color: "#8A9995", marginLeft: 5 },
  empty: {
    padding: 25,
    borderRadius: 15,
    backgroundColor: "#FFFFFF",
    alignItems: "center",
    marginTop: 15,
  },
  emptyTitle: { color: "#142A27", fontWeight: "800", fontSize: 15 },
  emptyText: {
    color: "#71817D",
    fontSize: 12,
    textAlign: "center",
    marginTop: 8,
  },
  retry: {
    backgroundColor: "#087E70",
    borderRadius: 9,
    paddingHorizontal: 18,
    paddingVertical: 10,
    marginTop: 15,
  },
  retryText: { color: "#FFFFFF", fontWeight: "700" },
});
