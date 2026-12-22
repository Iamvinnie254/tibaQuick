import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Alert, Pressable, ScrollView, StyleSheet, Switch, Text, TextInput } from "react-native";
import { pharmacyApi } from "@/services/pharmacy";
import { usePharmacyStore } from "@/context/pharmacyStore";

type FacilitySettings = {
  id: number;
  name: string;
  description: string;
  phone_number: string;
  email: string;
  address: string;
  town: string;
  county: string;
  operating_hours: string;
  is_open: boolean;
};

export default function PharmacySettingsScreen() {
  const facilityId = usePharmacyStore((state) => state.selectedFacilityId);
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: ["pharmacy-settings", facilityId],
    queryFn: () => pharmacyApi.facilitySettings(facilityId!),
    enabled: !!facilityId,
  });

  return (
    <ScrollView style={styles.page} contentContainerStyle={styles.body}>
      <Text style={styles.title}>Pharmacy profile</Text>
      {query.isLoading ? <Text style={styles.note}>Loading profile…</Text> : null}
      {query.isError ? <Text style={styles.note}>Could not load this pharmacy profile.</Text> : null}
      {query.data ? (
        <FacilitySettingsForm
          key={query.data.id}
          settings={query.data}
          onSave={async (body) => {
            await pharmacyApi.updateFacilitySettings(query.data.id, body);
            await queryClient.invalidateQueries({ queryKey: ["pharmacy-settings", facilityId] });
            Alert.alert("Saved", "Pharmacy profile updated.");
          }}
        />
      ) : null}
    </ScrollView>
  );
}

function FacilitySettingsForm({
  settings,
  onSave,
}: {
  settings: FacilitySettings;
  onSave: (body: Record<string, unknown>) => Promise<void>;
}) {
  const [form, setForm] = useState({
    name: settings.name,
    description: settings.description,
    phone_number: settings.phone_number,
    email: settings.email,
    address: settings.address,
    town: settings.town,
    county: settings.county,
    operating_hours: settings.operating_hours,
  });
  const [isOpen, setIsOpen] = useState(settings.is_open);
  const save = useMutation({ mutationFn: () => onSave({ ...form, is_open: isOpen }), onError: (error: Error) => Alert.alert("Could not save", error.message) });

  return (
    <>
      {Object.entries(form).map(([key, value]) => (
        <TextInput
          key={key}
          value={value}
          onChangeText={(text) => setForm((current) => ({ ...current, [key]: text }))}
          placeholder={key.replaceAll("_", " ")}
          style={styles.input}
          multiline={key === "description"}
        />
      ))}
      <Text style={styles.open}>Accepting customers <Switch value={isOpen} onValueChange={setIsOpen} /></Text>
      <Pressable onPress={() => save.mutate()} disabled={save.isPending} style={styles.button}>
        <Text style={styles.buttonText}>{save.isPending ? "Saving…" : "Save profile"}</Text>
      </Pressable>
    </>
  );
}

const styles = StyleSheet.create({ page: { flex: 1, backgroundColor: "#F5F8F7" }, body: { padding: 20, gap: 12 }, title: { fontSize: 25, fontWeight: "800", color: "#142A27" }, note: { color: "#71817D" }, input: { minHeight: 46, backgroundColor: "white", borderColor: "#E2EAE6", borderWidth: 1, borderRadius: 10, paddingHorizontal: 12 }, open: { color: "#142A27", fontWeight: "700", flexDirection: "row", alignItems: "center" }, button: { backgroundColor: "#087E70", padding: 14, borderRadius: 10, alignItems: "center" }, buttonText: { color: "white", fontWeight: "800" } });
