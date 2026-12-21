import { router } from "expo-router";
import React, { useState } from "react";
import { StyleSheet, Text } from "react-native";

import {
  AuthError,
  AuthLink,
  AuthShell,
  FormField,
  PrimaryButton,
} from "@/components/auth-components";
import { useAuth } from "@/context/AuthContext";

export default function LoginScreen() {
  const { login } = useAuth();

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleLogin() {
    setError("");

    if (!identifier.trim() || !password) {
      setError("Enter your email/username and password.");
      return;
    }

    setLoading(true);

    try {
      await login(identifier, password);
      router.replace("/(app)");
    } catch (err: any) {
      setError(
        err?.message || "Unable to sign in. Please check your credentials.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell>
      <Text style={styles.heading}>Welcome back</Text>

      <Text style={styles.description}>
        Sign in to continue to your TibaQuick account.
      </Text>

      <AuthError message={error} />

      <FormField
        label="Email or username"
        placeholder="Enter your email or username"
        value={identifier}
        onChangeText={setIdentifier}
        autoCapitalize="none"
        autoCorrect={false}
      />

      <FormField
        label="Password"
        placeholder="Enter your password"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
      />

      <PrimaryButton title="Sign in" onPress={handleLogin} loading={loading} />

      <AuthLink
        text="New to TibaQuick?"
        actionText="Create an account"
        onPress={() => router.replace("/(auth)/register")}
      />
    </AuthShell>
  );
}

const styles = StyleSheet.create({
  heading: {
    fontSize: 25,
    fontWeight: "800",
    color: "#142A27",
  },
  description: {
    color: "#71817D",
    fontSize: 13,
    lineHeight: 20,
    marginTop: 7,
    marginBottom: 24,
  },
});
