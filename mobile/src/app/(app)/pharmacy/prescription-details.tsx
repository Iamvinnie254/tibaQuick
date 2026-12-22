import { useLocalSearchParams } from "expo-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Alert, Image, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { getAccessToken } from "@/services/token-storage";
import { pharmacyApi } from "@/services/pharmacy";

export default function PharmacyPrescriptionDetailsScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const prescriptionId = Number(id);
  const client = useQueryClient();
  const q = useQuery({ queryKey: ["pharmacy-prescription", prescriptionId], queryFn: () => pharmacyApi.prescription(prescriptionId), enabled: !!prescriptionId });
  const [token, setToken] = useState<string | null>(null);
  const [reviewNote, setReviewNote] = useState("");
  useEffect(() => { getAccessToken().then(setToken).catch(() => setToken(null)); }, []);
  const review = useMutation({ mutationFn: (decision: "approve" | "reject") => pharmacyApi.reviewPrescription(prescriptionId, decision, reviewNote.trim()), onSuccess: () => { client.invalidateQueries({ queryKey: ["pharmacy-prescription", prescriptionId] }); client.invalidateQueries({ queryKey: ["pharmacy-prescriptions"] }); }, onError: e => Alert.alert("Review failed", e.message) });
  const fileName = String(q.data?.original_filename ?? "");
  const isImage = /\.(jpe?g|png)$/i.test(fileName);
  const fileUrl = `${(process.env.EXPO_PUBLIC_API_URL ?? "").replace(/\/+$/, "")}/pharmacy/prescriptions/${prescriptionId}/file/`;
  return <ScrollView style={s.page} contentContainerStyle={s.body}><Text style={s.title}>Prescription details</Text>{q.data ? <><View style={s.card}><Text style={s.name}>{String(q.data.customer_username ?? "Customer")}</Text><Text style={s.note}>{fileName} · {String(q.data.status)}</Text><Text style={s.note}>{String(q.data.notes || "No additional notes")}</Text><Text style={s.note}>Reviewed by {String(q.data.reviewed_by ?? "Not yet reviewed")}</Text></View>{isImage && token ? <Image accessibilityLabel="Private customer prescription" source={{ uri: fileUrl, headers: { Authorization: `Bearer ${token}` } }} resizeMode="contain" style={s.image} /> : <View style={s.card}><Text style={s.note}>{fileName.toLowerCase().endsWith(".pdf") ? "PDF prescription. Its file endpoint remains authenticated and private." : "Prescription file is not an image."}</Text></View>}{["PENDING", "UNDER_REVIEW"].includes(String(q.data.status)) ? <View style={s.card}><Text style={s.name}>Review note</Text><TextInput value={reviewNote} onChangeText={setReviewNote} placeholder="Add notes for the customer" style={s.input} multiline /><View style={s.actions}><Pressable style={s.button} onPress={() => review.mutate("approve")}><Text style={s.buttonText}>Approve</Text></Pressable><Pressable disabled={!reviewNote.trim()} style={[s.button, s.reject]} onPress={() => review.mutate("reject")}><Text style={s.buttonText}>Reject</Text></Pressable></View></View> : null}</> : q.isLoading ? <Text style={s.note}>Loading prescription…</Text> : <Text style={s.note}>Prescription could not be loaded.</Text>}</ScrollView>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, fontWeight: "800", color: "#142A27" }, card: { backgroundColor: "white", padding: 16, borderRadius: 12, gap: 9 }, name: { fontWeight: "800", color: "#142A27" }, note: { color: "#71817D" }, image: { width: "100%", height: 420, backgroundColor: "white", borderRadius: 12 }, input: { minHeight: 80, textAlignVertical: "top", borderWidth: 1, borderColor: "#E2EAE6", borderRadius: 9, padding: 12 }, actions: { flexDirection: "row", gap: 10 }, button: { flex: 1, backgroundColor: "#087E70", padding: 12, borderRadius: 9, alignItems: "center" }, reject: { backgroundColor: "#B5473C" }, buttonText: { color: "white", fontWeight: "800" } });
