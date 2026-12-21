import { router } from "expo-router";
import React from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useAuth } from "@/context/AuthContext";

const COLORS = {
  primary: "#087E70",
  dark: "#142A27",
  muted: "#71817D",
  background: "#F5F8F7",
  white: "#FFFFFF",
  border: "#E2EAE6",
};

function ServiceCard({
  title,
  description,
  icon,
  onPress,
}: {
  title: string;
  description: string;
  icon: string;
  onPress: () => void;
}) {
  return (
    <Pressable onPress={onPress} style={styles.serviceCard}>
      <View style={styles.serviceIcon}>
        <Text style={styles.serviceIconText}>{icon}</Text>
      </View>

      <Text style={styles.serviceTitle}>{title}</Text>
      <Text style={styles.serviceDescription}>{description}</Text>
      <Text style={styles.serviceAction}>Explore service</Text>
    </Pressable>
  );
}

export default function HomeScreen() {
  const { user } = useAuth();

  const firstName = user?.first_name || user?.email?.split("@")[0] || "there";

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Good day,</Text>
            <Text style={styles.name}>{firstName}</Text>
          </View>

          <Pressable
            style={styles.avatar}
            onPress={() => router.push("/(app)/profile")}
          >
            <Text style={styles.avatarText}>
              {firstName.charAt(0).toUpperCase()}
            </Text>
          </Pressable>
        </View>

        <View style={styles.hero}>
          <Text style={styles.heroEyebrow}>YOUR HEALTHCARE COMPANION</Text>
          <Text style={styles.heroTitle}>Healthcare made easier.</Text>
          <Text style={styles.heroDescription}>
            Find pharmacies, order prescribed medicines and discover healthcare
            facilities around you.
          </Text>

          <Pressable
            style={styles.heroButton}
            onPress={() => router.push("/(app)/explore")}
          >
            <Text style={styles.heroButtonText}>Explore services</Text>
          </Pressable>
        </View>

        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Our services</Text>
          <Text style={styles.sectionSubtitle}>What do you need today?</Text>
        </View>

        <View style={styles.servicesGrid}>
          <ServiceCard
            title="Pharmacies"
            description="Find nearby pharmacies and browse medicines."
            icon="Rx"
            onPress={() => router.push("/(app)/explore")}
          />

          <ServiceCard
            title="Hospitals"
            description="Discover hospitals and healthcare facilities."
            icon="+"
            onPress={() => router.push("/(app)/explore")}
          />

          <ServiceCard
            title="Medicine orders"
            description="Access your prescribed medicine ordering journey."
            icon="Rx"
            onPress={() => router.push("/(app)/explore")}
          />

          <ServiceCard
            title="My account"
            description="Manage your personal information."
            icon="U"
            onPress={() => router.push("/(app)/profile")}
          />
          <ServiceCard
            title="My orders"
            description="Track orders and view previous purchases."
            icon="O"
            onPress={() => router.push("/(app)/orders")}
          />

          <ServiceCard
            title="Prescriptions"
            description="Upload and manage prescriptions."
            icon="Rx"
            onPress={() => router.push("/(app)/prescriptions")}
          />
          <ServiceCard
            title="Shopping cart"
            description="Review selected medicines and checkout."
            icon="C"
            onPress={() => router.push("/(app)/cart")}
          />
        </View>

        <View style={styles.notice}>
          <Text style={styles.noticeTitle}>Healthcare information</Text>
          <Text style={styles.noticeText}>
            Prescription medicines should only be ordered with a valid
            prescription and dispensed by an appropriately licensed pharmacy.
          </Text>
        </View>

        <Text style={styles.version}>
          TibaQuick · Your healthcare companion
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  content: {
    padding: 20,
    paddingBottom: 36,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 24,
  },
  greeting: {
    fontSize: 14,
    color: COLORS.muted,
  },
  name: {
    fontSize: 23,
    fontWeight: "800",
    color: COLORS.dark,
    marginTop: 3,
  },
  avatar: {
    width: 46,
    height: 46,
    borderRadius: 23,
    backgroundColor: "#D7EEE9",
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: {
    color: COLORS.primary,
    fontSize: 19,
    fontWeight: "800",
  },
  hero: {
    backgroundColor: COLORS.primary,
    borderRadius: 22,
    padding: 22,
    marginBottom: 30,
  },
  heroEyebrow: {
    color: "#C4E7E0",
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.2,
  },
  heroTitle: {
    color: COLORS.white,
    fontSize: 28,
    lineHeight: 35,
    fontWeight: "800",
    marginTop: 12,
  },
  heroDescription: {
    color: "#E3F3EF",
    fontSize: 13,
    lineHeight: 21,
    marginTop: 10,
  },
  heroButton: {
    alignSelf: "flex-start",
    backgroundColor: COLORS.white,
    borderRadius: 10,
    paddingHorizontal: 17,
    paddingVertical: 12,
    marginTop: 20,
  },
  heroButtonText: {
    color: COLORS.primary,
    fontWeight: "800",
    fontSize: 13,
  },
  sectionHeader: {
    marginBottom: 17,
  },
  sectionTitle: {
    color: COLORS.dark,
    fontSize: 20,
    fontWeight: "800",
  },
  sectionSubtitle: {
    color: COLORS.muted,
    fontSize: 13,
    marginTop: 4,
  },
  servicesGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 12,
  },
  serviceCard: {
    width: "48%",
    flexGrow: 1,
    backgroundColor: COLORS.white,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 15,
    minHeight: 175,
  },
  serviceIcon: {
    width: 39,
    height: 39,
    borderRadius: 12,
    backgroundColor: "#E6F4F0",
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 13,
  },
  serviceIconText: {
    fontSize: 17,
    fontWeight: "800",
    color: COLORS.primary,
  },
  serviceTitle: {
    color: COLORS.dark,
    fontSize: 15,
    fontWeight: "800",
  },
  serviceDescription: {
    color: COLORS.muted,
    fontSize: 11,
    lineHeight: 17,
    marginTop: 6,
    flex: 1,
  },
  serviceAction: {
    color: COLORS.primary,
    fontSize: 11,
    fontWeight: "800",
    marginTop: 12,
  },
  notice: {
    backgroundColor: "#EAF3F0",
    borderRadius: 15,
    padding: 16,
    marginTop: 23,
  },
  noticeTitle: {
    color: COLORS.dark,
    fontSize: 13,
    fontWeight: "800",
  },
  noticeText: {
    color: COLORS.muted,
    fontSize: 12,
    lineHeight: 19,
    marginTop: 6,
  },
  version: {
    textAlign: "center",
    color: COLORS.muted,
    fontSize: 11,
    marginTop: 28,
  },
});
