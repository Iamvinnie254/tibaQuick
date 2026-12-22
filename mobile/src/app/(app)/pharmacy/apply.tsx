import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Alert, Pressable, ScrollView, StyleSheet, Text, TextInput } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

const fields = [["proposed_name", "Pharmacy name"], ["business_registration_number", "Business registration number"], ["pharmacy_license_number", "Pharmacy licence number"], ["contact_person", "Contact person"], ["phone", "Phone"], ["email", "Email"], ["address", "Street address"], ["town", "Town"], ["county", "County"], ["description", "Description"]] as const;
export default function PharmacyApplicationScreen() {
  const [values, setValues] = useState<Record<string, string>>({});
  const create = useMutation({ mutationFn: async () => { const app = await pharmacyApi.createApplication(values); await pharmacyApi.submitApplication(Number(app.id)); }, onSuccess: () => Alert.alert("Application submitted", "The platform team will review your pharmacy application."), onError: error => Alert.alert("Could not submit", error.message) });
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Register a pharmacy</Text><Text style={s.note}>Provide business and licensing details for platform review.</Text>{fields.map(([key, label]) => <TextInput key={key} placeholder={label} value={values[key] ?? ""} onChangeText={value => setValues(current => ({ ...current, [key]: value }))} style={s.input} autoCapitalize={key === "email" ? "none" : "sentences"} keyboardType={key === "email" ? "email-address" : key === "phone" ? "phone-pad" : "default"} multiline={key === "description"} />)}<Pressable disabled={create.isPending} onPress={() => create.mutate()} style={s.button}><Text style={s.buttonText}>{create.isPending ? "Submitting…" : "Submit for review"}</Text></Pressable></ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12, paddingBottom: 40 }, title: { fontSize: 25, color: "#142A27", fontWeight: "800" }, note: { color: "#71817D", marginBottom: 5 }, input: { minHeight: 48, backgroundColor: "white", borderWidth: 1, borderColor: "#E2EAE6", borderRadius: 10, paddingHorizontal: 13, color: "#142A27" }, button: { backgroundColor: "#087E70", padding: 15, borderRadius: 11, alignItems: "center" }, buttonText: { color: "white", fontWeight: "800" } });
