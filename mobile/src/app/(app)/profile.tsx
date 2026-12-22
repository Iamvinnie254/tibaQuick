import React, { useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Link } from "expo-router";

import { useAuth } from "@/context/AuthContext";

const COLORS = {
  primary: "#087E70",
  dark: "#142A27",
  muted: "#71817D",
  white: "#FFFFFF",
  background: "#F5F8F7",
  border: "#E2EAE6",
  danger: "#C0392B",
};

export default function ProfileScreen() {
  const { user, logout, updateProfile } = useAuth();

  const [firstName, setFirstName] = useState(user?.first_name || "");
  const [lastName, setLastName] = useState(user?.last_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [phone, setPhone] = useState(user?.phone_number || "");

  const [saving, setSaving] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  async function handleSave() {
    setSaving(true);

    try {
      await updateProfile({
        first_name: firstName.trim(),
        last_name: lastName.trim(),
        email: email.trim().toLowerCase(),
        phone_number: phone.trim(),
      });

      Alert.alert("Profile updated", "Your information has been saved.");
    } catch (error: any) {
      Alert.alert(
        "Update failed",
        error?.message || "Unable to update your profile.",
      );
    } finally {
      setSaving(false);
    }
  }

  function handleLogout() {
    Alert.alert("Sign out", "Are you sure you want to sign out of TibaQuick?", [
      { text: "Cancel", style: "cancel" },
      {
        text: "Sign out",
        style: "destructive",
        onPress: async () => {
          setLoggingOut(true);

          try {
            await logout();
          } catch {
            Alert.alert(
              "Sign out issue",
              "Your local session has been cleared.",
            );
          } finally {
            setLoggingOut(false);
          }
        },
      },
    ]);
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.heading}>My profile</Text>
        <Text style={styles.subtitle}>
          Manage your personal information and account.
        </Text>

        <View style={styles.profileHeader}>
          <View style={styles.avatar}>
            <Text style={styles.avatarText}>
              {(user?.first_name || user?.email || "T").charAt(0).toUpperCase()}
            </Text>
          </View>

          <View style={styles.profileIdentity}>
            <Text style={styles.profileName}>
              {user?.first_name} {user?.last_name}
            </Text>
            <Text style={styles.profileRole}>
              {user?.role?.replaceAll("_", " ") || "CUSTOMER"}
            </Text>
          </View>
        </View>

        <View style={styles.formCard}>
          <Text style={styles.sectionTitle}>Personal information</Text>

          <Text style={styles.label}>First name</Text>
          <TextInput
            value={firstName}
            onChangeText={setFirstName}
            style={styles.input}
            placeholder="First name"
          />

          <Text style={styles.label}>Last name</Text>
          <TextInput
            value={lastName}
            onChangeText={setLastName}
            style={styles.input}
            placeholder="Last name"
          />

          <Text style={styles.label}>Email address</Text>
          <TextInput
            value={email}
            onChangeText={setEmail}
            style={styles.input}
            placeholder="Email address"
            keyboardType="email-address"
            autoCapitalize="none"
          />

          <Text style={styles.label}>Phone number</Text>
          <TextInput
            value={phone}
            onChangeText={setPhone}
            style={styles.input}
            placeholder="Phone number"
            keyboardType="phone-pad"
          />

          <Pressable
            onPress={handleSave}
            disabled={saving}
            style={[styles.saveButton, saving && styles.disabled]}
          >
            {saving ? (
              <ActivityIndicator color="#FFFFFF" />
            ) : (
              <Text style={styles.saveButtonText}>Save changes</Text>
            )}
          </Pressable>
        </View>

        <View style={styles.accountCard}>
          <Text style={styles.sectionTitle}>Account information</Text>

          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Account type</Text>
            <Text style={styles.infoValue}>
              {user?.role?.replaceAll("_", " ") || "CUSTOMER"}
            </Text>
          </View>

          <View style={styles.infoRow}>
            <Text style={styles.infoLabel}>Phone verified</Text>
            <Text style={styles.infoValue}>
              {user?.phone_verified ? "Verified" : "Not verified"}
            </Text>
          </View>
        </View>

        <Link href="/(app)/pharmacy" style={styles.workspaceLink}>Open pharmacy workspace</Link>

        <Pressable
          onPress={handleLogout}
          disabled={loggingOut}
          style={styles.logoutButton}
        >
          {loggingOut ? (
            <ActivityIndicator color={COLORS.danger} />
          ) : (
            <Text style={styles.logoutText}>Sign out</Text>
          )}
        </Pressable>

        <Text style={styles.version}>TibaQuick · Account settings</Text>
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
    paddingBottom: 40,
  },
  heading: {
    fontSize: 25,
    fontWeight: "800",
    color: COLORS.dark,
  },
  subtitle: {
    color: COLORS.muted,
    fontSize: 13,
    marginTop: 6,
    marginBottom: 24,
  },
  profileHeader: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: COLORS.white,
    padding: 18,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: COLORS.border,
    marginBottom: 18,
  },
  avatar: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: "#D7EEE9",
    justifyContent: "center",
    alignItems: "center",
  },
  avatarText: {
    color: COLORS.primary,
    fontSize: 24,
    fontWeight: "800",
  },
  profileIdentity: {
    marginLeft: 14,
    flex: 1,
  },
  profileName: {
    fontSize: 17,
    fontWeight: "800",
    color: COLORS.dark,
  },
  profileRole: {
    fontSize: 11,
    color: COLORS.primary,
    fontWeight: "700",
    marginTop: 5,
  },
  formCard: {
    backgroundColor: COLORS.white,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 18,
  },
  sectionTitle: {
    color: COLORS.dark,
    fontSize: 16,
    fontWeight: "800",
    marginBottom: 17,
  },
  label: {
    fontSize: 12,
    color: COLORS.dark,
    fontWeight: "700",
    marginBottom: 7,
  },
  input: {
    height: 48,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 10,
    paddingHorizontal: 12,
    color: COLORS.dark,
    marginBottom: 16,
    backgroundColor: "#FBFDFC",
  },
  saveButton: {
    height: 50,
    borderRadius: 11,
    backgroundColor: COLORS.primary,
    alignItems: "center",
    justifyContent: "center",
    marginTop: 3,
  },
  saveButtonText: {
    color: COLORS.white,
    fontWeight: "800",
  },
  disabled: {
    opacity: 0.6,
  },
  accountCard: {
    backgroundColor: COLORS.white,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 18,
    marginTop: 18,
  },
  workspaceLink: {
    marginTop: 16,
    padding: 16,
    borderRadius: 12,
    backgroundColor: "#D7EEE9",
    color: COLORS.primary,
    fontWeight: "800",
    textAlign: "center",
  },
  infoRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: 11,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  infoLabel: {
    color: COLORS.muted,
    fontSize: 12,
  },
  infoValue: {
    color: COLORS.dark,
    fontSize: 12,
    fontWeight: "700",
  },
  logoutButton: {
    height: 51,
    borderWidth: 1,
    borderColor: "#E8B8B3",
    backgroundColor: "#FDEDEC",
    borderRadius: 11,
    justifyContent: "center",
    alignItems: "center",
    marginTop: 23,
  },
  logoutText: {
    color: COLORS.danger,
    fontSize: 14,
    fontWeight: "800",
  },
  version: {
    textAlign: "center",
    color: COLORS.muted,
    fontSize: 11,
    marginTop: 23,
  },
});
