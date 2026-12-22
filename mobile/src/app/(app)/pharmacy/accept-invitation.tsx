import { useMutation } from "@tanstack/react-query";
import { useLocalSearchParams } from "expo-router";
import { Alert, Pressable, StyleSheet, Text, View } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";

export default function AcceptPharmacyInvitationScreen() {
  const { id, token } = useLocalSearchParams<{ id: string; token: string }>();
  const accept = useMutation({ mutationFn: () => pharmacyApi.acceptInvitation(Number(id), String(token ?? "")), onSuccess: () => Alert.alert("Invitation accepted", "Your pharmacy staff access is ready."), onError: e => Alert.alert("Could not accept invitation", e.message) });
  return <View style={s.page}><Text style={s.title}>Join pharmacy team</Text><Text style={s.note}>Accept the secure invitation sent to your account email.</Text><Pressable disabled={!id || !token || accept.isPending} style={s.button} onPress={() => accept.mutate()}><Text style={s.buttonText}>{accept.isPending ? "Accepting…" : "Accept invitation"}</Text></Pressable></View>;
}
const s = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7", padding: 22, justifyContent: "center", gap: 16 }, title: { fontSize: 25, fontWeight: "800", color: "#142A27" }, note: { color: "#71817D" }, button: { backgroundColor: "#087E70", padding: 15, borderRadius: 10, alignItems: "center" }, buttonText: { color: "white", fontWeight: "800" } });
