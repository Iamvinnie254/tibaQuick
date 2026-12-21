import React from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

const COLORS = {
  primary: "#087E70",
  primaryDark: "#05665B",
  background: "#F5F8F7",
  white: "#FFFFFF",
  text: "#142A27",
  muted: "#71817D",
  border: "#DCE6E2",
  danger: "#C0392B",
};

export function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <SafeAreaView style={styles.safeArea}>
      <KeyboardAvoidingView
        style={styles.keyboard}
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView
          keyboardShouldPersistTaps="handled"
          contentContainerStyle={styles.scrollContent}
        >
          <View style={styles.brand}>
            <View style={styles.brandMark}>
              <Text style={styles.brandLetter}>T</Text>
            </View>
            <Text style={styles.brandName}>TibaQuick</Text>
            <Text style={styles.tagline}>Healthcare, made accessible.</Text>
          </View>

          <View style={styles.card}>{children}</View>

          <Text style={styles.footer}>Your health. Your convenience.</Text>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

interface FormFieldProps extends TextInputProps {
  label: string;
}

export function FormField({ label, ...props }: FormFieldProps) {
  return (
    <View style={styles.fieldContainer}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        {...props}
        style={[styles.input, props.style]}
        placeholderTextColor="#98A7A2"
        autoCapitalize={props.autoCapitalize ?? "none"}
      />
    </View>
  );
}

export function PrimaryButton({
  title,
  onPress,
  loading = false,
  disabled = false,
}: {
  title: string;
  onPress: () => void;
  loading?: boolean;
  disabled?: boolean;
}) {
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled || loading}
      style={({ pressed }) => [
        styles.button,
        (disabled || loading) && styles.buttonDisabled,
        pressed && !disabled && styles.buttonPressed,
      ]}
    >
      {loading ? (
        <ActivityIndicator color="#FFFFFF" />
      ) : (
        <Text style={styles.buttonText}>{title}</Text>
      )}
    </Pressable>
  );
}

export function AuthError({ message }: { message: string }) {
  if (!message) return null;

  return (
    <View style={styles.errorBox}>
      <Text style={styles.errorText}>{message}</Text>
    </View>
  );
}

export function AuthLink({
  text,
  actionText,
  onPress,
}: {
  text: string;
  actionText: string;
  onPress: () => void;
}) {
  return (
    <View style={styles.linkRow}>
      <Text style={styles.linkText}>{text} </Text>
      <Text
        accessibilityRole="link"
        onPress={onPress}
        style={styles.linkAction}
      >
        {actionText}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  keyboard: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: "center",
    paddingHorizontal: 24,
    paddingVertical: 32,
  },
  brand: {
    alignItems: "center",
    marginBottom: 28,
  },
  brandMark: {
    width: 58,
    height: 58,
    borderRadius: 18,
    backgroundColor: COLORS.primary,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 12,
  },
  brandLetter: {
    color: COLORS.white,
    fontSize: 32,
    fontWeight: "800",
  },
  brandName: {
    color: COLORS.text,
    fontSize: 28,
    fontWeight: "800",
  },
  tagline: {
    color: COLORS.muted,
    marginTop: 5,
    fontSize: 14,
  },
  card: {
    backgroundColor: COLORS.white,
    borderRadius: 22,
    padding: 22,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  footer: {
    color: COLORS.muted,
    textAlign: "center",
    marginTop: 24,
    fontSize: 12,
  },
  fieldContainer: {
    marginBottom: 17,
  },
  label: {
    color: COLORS.text,
    fontSize: 13,
    fontWeight: "700",
    marginBottom: 8,
  },
  input: {
    height: 52,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: "#FBFDFC",
    paddingHorizontal: 14,
    color: COLORS.text,
    fontSize: 15,
  },
  button: {
    height: 54,
    borderRadius: 13,
    backgroundColor: COLORS.primary,
    alignItems: "center",
    justifyContent: "center",
    marginTop: 8,
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  buttonPressed: {
    backgroundColor: COLORS.primaryDark,
  },
  buttonText: {
    color: COLORS.white,
    fontSize: 15,
    fontWeight: "800",
  },
  errorBox: {
    backgroundColor: "#FDEDEC",
    borderRadius: 10,
    padding: 12,
    marginBottom: 16,
  },
  errorText: {
    color: COLORS.danger,
    fontSize: 13,
    lineHeight: 19,
  },
  linkRow: {
    flexDirection: "row",
    justifyContent: "center",
    flexWrap: "wrap",
    marginTop: 22,
  },
  linkText: {
    color: COLORS.muted,
    fontSize: 13,
  },
  linkAction: {
    color: COLORS.primary,
    fontSize: 13,
    fontWeight: "800",
  },
});
