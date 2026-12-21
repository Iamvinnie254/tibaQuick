import { router } from "expo-router";
import React, { useState } from "react";
import { StyleSheet, Text, View } from "react-native";

import {
  AuthError,
  AuthLink,
  AuthShell,
  FormField,
  PrimaryButton,
} from "@/components/auth-components";
import { useAuth } from "@/context/AuthContext";

export default function RegisterScreen() {
  const { register } = useAuth();

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleRegister() {
    setError("");

    if (
      !firstName.trim() ||
      !lastName.trim() ||
      !username.trim() ||
      !email.trim() ||
      !password ||
      !confirmPassword
    ) {
      setError("Please complete all required fields.");
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Your passwords do not match.");
      return;
    }

    if (password.length < 8) {
      setError("Your password must contain at least 8 characters.");
      return;
    }

    setLoading(true);

    try {
      await register({
        first_name: firstName.trim(),
        last_name: lastName.trim(),
        username: username.trim(),
        email: email.trim().toLowerCase(),
        phone_number: phone.trim(),
        password,
        password_confirm: confirmPassword,
      });

      router.replace("/(app)");
    } catch (err: any) {
      const responseErrors = err?.data;

      if (responseErrors && typeof responseErrors === "object") {
        const messages = Object.entries(responseErrors)
          .map(([field, value]) => {
            const message = Array.isArray(value)
              ? value.join(", ")
              : String(value);

            return `${field}: ${message}`;
          })
          .join("\n");

        setError(messages || err.message);
      } else {
        setError(err?.message || "Registration failed.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell>
      <Text style={styles.heading}>Create your account</Text>
      <Text style={styles.description}>
        Join TibaQuick and access convenient healthcare services.
      </Text>

      <AuthError message={error} />

      <View style={styles.nameRow}>
        <View style={styles.half}>
          <FormField
            label="First name"
            placeholder="First name"
            value={firstName}
            onChangeText={setFirstName}
            autoCapitalize="words"
          />
        </View>

        <View style={styles.half}>
          <FormField
            label="Last name"
            placeholder="Last name"
            value={lastName}
            onChangeText={setLastName}
            autoCapitalize="words"
          />
        </View>
      </View>

      <FormField
        label="Username"
        placeholder="Choose a username"
        value={username}
        onChangeText={setUsername}
        autoCapitalize="none"
        autoCorrect={false}
      />

      <FormField
        label="Email address"
        placeholder="you@example.com"
        value={email}
        onChangeText={setEmail}
        keyboardType="email-address"
        autoCapitalize="none"
      />

      <FormField
        label="Phone number"
        placeholder="+254 7XX XXX XXX"
        value={phone}
        onChangeText={setPhone}
        keyboardType="phone-pad"
      />

      <FormField
        label="Password"
        placeholder="Create a password"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
      />

      <FormField
        label="Confirm password"
        placeholder="Enter your password again"
        value={confirmPassword}
        onChangeText={setConfirmPassword}
        secureTextEntry
      />

      <PrimaryButton
        title="Create account"
        onPress={handleRegister}
        loading={loading}
      />

      <AuthLink
        text="Already have an account?"
        actionText="Sign in"
        onPress={() => router.replace("/(auth)/login")}
      />
    </AuthShell>
  );
}

const styles = StyleSheet.create({
  heading: {
    fontSize: 23,
    fontWeight: "800",
    color: "#142A27",
  },
  description: {
    color: "#71817D",
    fontSize: 13,
    lineHeight: 20,
    marginTop: 7,
    marginBottom: 22,
  },
  nameRow: {
    flexDirection: "row",
    gap: 12,
  },
  half: {
    flex: 1,
  },
});
