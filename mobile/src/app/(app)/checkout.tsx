import { router } from "expo-router";
import React, { useEffect, useState } from "react";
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

import { useCart } from "@/context/CartContext";
import {
  createOrder,
  getPrescriptions,
  startMpesaPayment,
  type Prescription,
} from "@/services/healthcare";

export default function CheckoutScreen() {
  const { items, facilityId, facilityName, subtotal, clearCart } = useCart();

  const [address, setAddress] = useState("");
  const [town, setTown] = useState("");
  const [county, setCounty] = useState("");
  const [phone, setPhone] = useState("");
  const [payWithMpesa, setPayWithMpesa] = useState(false);
  const [instructions, setInstructions] = useState("");
  const [note, setNote] = useState("");

  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [selectedPrescription, setSelectedPrescription] = useState<
    number | null
  >(null);

  const [loadingPrescriptions, setLoadingPrescriptions] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const requiresPrescription = items.some(
    (item) => item.listing.medicine.requires_prescription,
  );

  useEffect(() => {
    getPrescriptions()
      .then(setPrescriptions)
      .catch(() => setPrescriptions([]))
      .finally(() => setLoadingPrescriptions(false));
  }, []);

  const approvedPrescriptions = prescriptions.filter(
    (prescription) => prescription.status === "APPROVED",
  );

  async function handlePlaceOrder() {
    setError("");

    if (!items.length || !facilityId) {
      setError("Your cart is empty.");
      return;
    }

    if (!address.trim() || !town.trim() || !county.trim() || !phone.trim()) {
      setError("Complete all required delivery details.");
      return;
    }

    if (requiresPrescription && !selectedPrescription) {
      setError(
        "This cart contains prescription medicine. Select an approved prescription.",
      );
      return;
    }

    setSubmitting(true);

    try {
      const order = await createOrder({
        facility_id: facilityId,
        items: items.map((item) => ({
          listing_id: item.listing.id,
          quantity: item.quantity,
        })),
        delivery_address: address.trim(),
        delivery_town: town.trim(),
        delivery_county: county.trim(),
        delivery_phone: phone.trim(),
        delivery_instructions: instructions.trim(),
        prescription_id: selectedPrescription || undefined,
        customer_note: note.trim(),
      });

      clearCart();

      let paymentMessage = "";
      if (payWithMpesa) {
        try {
          const attempt = await startMpesaPayment(order.id, phone.trim());
          paymentMessage = ` ${attempt.message}. Check your phone and enter your M-Pesa PIN. Payment status: ${attempt.payment.status}.`;
        } catch (paymentError: any) {
          paymentMessage = ` The order was placed, but payment could not be started: ${paymentError?.message ?? "Please retry from the order."}`;
        }
      }

      Alert.alert(
        "Order placed",
        `Your order ${order.order_number} has been submitted.${paymentMessage}`,
        [
          {
            text: "View order",
            onPress: () =>
              router.replace({
                pathname: "/(app)/order/[id]",
                params: { id: String(order.id) },
              }),
          },
        ],
      );
    } catch (err: any) {
      setError(
        err?.data
          ? Object.entries(err.data)
              .map(([key, value]) => {
                const message = Array.isArray(value)
                  ? value.join(", ")
                  : String(value);

                return `${key}: ${message}`;
              })
              .join("\n")
          : err?.message || "Unable to place your order.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (!items.length) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.empty}>
          <Text style={styles.title}>Your cart is empty</Text>
          <Pressable onPress={() => router.replace("/(app)/explore")}>
            <Text style={styles.link}>Find a pharmacy</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.back}>‹ Back to cart</Text>
        </Pressable>

        <Text style={styles.heading}>Checkout</Text>
        <Text style={styles.subtitle}>Complete your delivery information.</Text>

        <View style={styles.facilityCard}>
          <Text style={styles.label}>Your pharmacy</Text>
          <Text style={styles.facilityName}>{facilityName}</Text>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Delivery details</Text>

          <Field
            label="Delivery address"
            value={address}
            onChangeText={setAddress}
            placeholder="Building, street or estate"
          />

          <Field
            label="Town"
            value={town}
            onChangeText={setTown}
            placeholder="e.g. Juja"
          />

          <Field
            label="County"
            value={county}
            onChangeText={setCounty}
            placeholder="e.g. Kiambu"
          />

          <Field
            label="Phone number"
            value={phone}
            onChangeText={setPhone}
            placeholder="+254..."
            keyboardType="phone-pad"
          />

          <Field
            label="Delivery instructions (optional)"
            value={instructions}
            onChangeText={setInstructions}
            placeholder="Landmarks, gate information..."
            multiline
          />
        </View>

        {requiresPrescription && (
          <View style={styles.card}>
            <Text style={styles.sectionTitle}>Prescription approval</Text>
            <Text style={styles.help}>
              Select an approved prescription for the prescription medicines in
              this order.
            </Text>

            {loadingPrescriptions ? (
              <ActivityIndicator color="#087E70" />
            ) : approvedPrescriptions.length === 0 ? (
              <View style={styles.noPrescription}>
                <Text style={styles.help}>
                  You do not have an approved prescription yet.
                </Text>
                <Pressable onPress={() => router.push("/(app)/prescriptions")}>
                  <Text style={styles.link}>Manage prescriptions</Text>
                </Pressable>
              </View>
            ) : (
              approvedPrescriptions.map((prescription) => (
                <Pressable
                  key={prescription.id}
                  onPress={() => setSelectedPrescription(prescription.id)}
                  style={[
                    styles.prescriptionOption,
                    selectedPrescription === prescription.id &&
                      styles.prescriptionSelected,
                  ]}
                >
                  <View style={styles.radio}>
                    {selectedPrescription === prescription.id && (
                      <View style={styles.radioInner} />
                    )}
                  </View>

                  <View style={{ flex: 1 }}>
                    <Text style={styles.prescriptionName}>
                      Prescription #{prescription.id}
                    </Text>
                    <Text style={styles.help}>
                      {prescription.original_filename}
                    </Text>
                  </View>
                  <Text style={styles.approved}>Approved</Text>
                </Pressable>
              ))
            )}
          </View>
        )}

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Payment</Text>
          <View style={styles.cashOption}>
            <Text style={styles.cashTitle}>Cash on delivery</Text>
            <Text style={styles.help}>
              Pay when your order is delivered.
            </Text>
          </View>
          <Pressable style={styles.cashOption} onPress={() => setPayWithMpesa(!payWithMpesa)} accessibilityRole="checkbox" accessibilityState={{ checked: payWithMpesa }}>
            <Text style={styles.cashTitle}>{payWithMpesa ? "✓ " : "○ "}M-Pesa Express</Text>
            <Text style={styles.help}>Send an STK Push to the delivery phone number.</Text>
          </Pressable>

          <Field
            label="Order note (optional)"
            value={note}
            onChangeText={setNote}
            placeholder="Any additional information"
            multiline
          />
        </View>

        <View style={styles.summary}>
          <View style={styles.summaryRow}>
            <Text style={styles.help}>Subtotal</Text>
            <Text style={styles.total}>
              KSh {subtotal().toLocaleString("en-KE")}
            </Text>
          </View>
          <View style={styles.summaryRow}>
            <Text style={styles.help}>Delivery fee</Text>
            <Text style={styles.help}>To be confirmed</Text>
          </View>
          <Text style={styles.help}>
            The current backend calculates delivery as KSh 0.00. Implement
            actual delivery pricing before launching real orders.
          </Text>
        </View>

        {!!error && <Text style={styles.error}>{error}</Text>}

        <Pressable
          onPress={handlePlaceOrder}
          disabled={submitting}
          style={[styles.submit, submitting && styles.disabled]}
        >
          {submitting ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.submitText}>Place order</Text>
          )}
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

function Field({
  label,
  multiline,
  ...props
}: {
  label: string;
  multiline?: boolean;
} & React.ComponentProps<typeof TextInput>) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        {...props}
        multiline={multiline}
        textAlignVertical={multiline ? "top" : "center"}
        style={[styles.input, multiline && styles.multiline]}
        placeholderTextColor="#8A9995"
      />
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 45 },
  back: { color: "#087E70", fontWeight: "800", marginBottom: 18 },
  heading: { color: "#142A27", fontSize: 25, fontWeight: "800" },
  subtitle: { color: "#71817D", fontSize: 12, marginTop: 6, marginBottom: 20 },
  facilityCard: {
    backgroundColor: "#E6F4F0",
    borderRadius: 13,
    padding: 15,
    marginBottom: 14,
  },
  facilityName: {
    color: "#087E70",
    fontSize: 14,
    fontWeight: "800",
    marginTop: 5,
  },
  card: {
    backgroundColor: "#FFFFFF",
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    padding: 16,
    marginBottom: 14,
  },
  sectionTitle: {
    color: "#142A27",
    fontSize: 16,
    fontWeight: "800",
    marginBottom: 16,
  },
  label: { color: "#142A27", fontSize: 12, fontWeight: "700", marginBottom: 7 },
  field: { marginBottom: 14 },
  input: {
    height: 47,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#DCE6E2",
    paddingHorizontal: 12,
    color: "#142A27",
    fontSize: 13,
  },
  multiline: { height: 85, paddingTop: 12 },
  help: { color: "#71817D", fontSize: 11, lineHeight: 18 },
  noPrescription: { paddingVertical: 10 },
  link: { color: "#087E70", fontWeight: "800", marginTop: 10 },
  prescriptionOption: {
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#E2EAE6",
    borderRadius: 10,
    padding: 12,
    marginTop: 10,
    gap: 10,
  },
  prescriptionSelected: { borderColor: "#087E70", backgroundColor: "#F4FAF8" },
  radio: {
    height: 19,
    width: 19,
    borderWidth: 1.5,
    borderColor: "#087E70",
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
  },
  radioInner: {
    height: 9,
    width: 9,
    borderRadius: 5,
    backgroundColor: "#087E70",
  },
  prescriptionName: { color: "#142A27", fontWeight: "800", fontSize: 12 },
  approved: { color: "#087E70", fontSize: 9, fontWeight: "800" },
  cashOption: {
    backgroundColor: "#F4FAF8",
    padding: 13,
    borderRadius: 10,
    marginBottom: 17,
  },
  cashTitle: {
    color: "#142A27",
    fontSize: 13,
    fontWeight: "800",
    marginBottom: 5,
  },
  summary: {
    backgroundColor: "#FFFFFF",
    padding: 16,
    borderRadius: 13,
    marginBottom: 14,
  },
  summaryRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: 10,
  },
  total: { color: "#087E70", fontWeight: "900" },
  error: { color: "#C0392B", fontSize: 12, marginBottom: 12, lineHeight: 18 },
  submit: {
    backgroundColor: "#087E70",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
  },
  submitText: { color: "#FFFFFF", fontWeight: "800" },
  disabled: { opacity: 0.6 },
  empty: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#F5F8F7",
  },
  title: { color: "#142A27", fontWeight: "800", fontSize: 18 },
});
