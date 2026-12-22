import * as DocumentPicker from "expo-document-picker";
import { router, useLocalSearchParams } from "expo-router";
import React, { useCallback, useEffect, useState } from "react";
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

import {
  getPrescriptions,
  uploadPrescription,
  type Prescription,
} from "@/services/healthcare";

export default function PrescriptionsScreen() {
  const params = useLocalSearchParams<{ facilityId?: string }>();
  const facilityId = params.facilityId ? Number(params.facilityId) : undefined;
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [file, setFile] = useState<{
    uri: string;
    name: string;
    mimeType: string;
  } | null>(null);

  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  const loadPrescriptions = useCallback(async () => {
    try {
      const result = await getPrescriptions();
      setPrescriptions(result);
    } catch (err: any) {
      setError(err?.message || "Unable to load prescriptions.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    async function fetchPrescriptions() {
      try {
        const result = await getPrescriptions();
        if (active) setPrescriptions(result);
      } catch (err: any) {
        if (active) setError(err?.message || "Unable to load prescriptions.");
      } finally {
        if (active) setLoading(false);
      }
    }

    void fetchPrescriptions();
    return () => {
      active = false;
    };
  }, []);

  async function chooseFile() {
    const result = await DocumentPicker.getDocumentAsync({
      type: ["image/jpeg", "image/png", "application/pdf"],
      copyToCacheDirectory: true,
      multiple: false,
    });

    if (result.canceled) return;

    const selected = result.assets[0];

    if (selected.size && selected.size > 10 * 1024 * 1024) {
      Alert.alert("File too large", "Choose a file no larger than 10 MB.");
      return;
    }

    setFile({
      uri: selected.uri,
      name: selected.name,
      mimeType: selected.mimeType || "application/octet-stream",
    });
  }

  async function handleUpload() {
    if (!file) {
      Alert.alert("Select a file", "Choose your prescription first.");
      return;
    }

    setUploading(true);
    setError("");

    try {
      await uploadPrescription(file, notes.trim(), facilityId);

      setFile(null);
      setNotes("");

      Alert.alert(
        "Prescription uploaded",
        "Your prescription has been submitted for review.",
      );

      await loadPrescriptions();
    } catch (err: any) {
      setError(err?.message || "Prescription upload failed.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView contentContainerStyle={styles.content}>
        <Pressable onPress={() => router.back()}>
          <Text style={styles.back}>‹ Back</Text>
        </Pressable>

        <Text style={styles.heading}>Prescriptions</Text>
        <Text style={styles.subtitle}>
          Upload a prescription for review by an authorized pharmacy
          professional.
        </Text>

        <View style={styles.uploadCard}>
          <Text style={styles.cardTitle}>Upload a prescription</Text>
          <Text style={styles.help}>
            Accepted formats: JPG, PNG and PDF. Maximum size: 10 MB.
          </Text>
          {facilityId ? (
            <Text style={styles.help}>
              This submission will be assigned to the pharmacy for this medicine.
            </Text>
          ) : null}

          <Pressable onPress={chooseFile} style={styles.chooseButton}>
            <Text style={styles.chooseText}>
              {file ? "Choose a different file" : "Choose prescription file"}
            </Text>
          </Pressable>

          {file && (
            <View style={styles.selectedFile}>
              <Text style={styles.fileName}>{file.name}</Text>
              <Pressable onPress={() => setFile(null)}>
                <Text style={styles.remove}>Remove</Text>
              </Pressable>
            </View>
          )}

          <Text style={styles.label}>Additional notes (optional)</Text>
          <TextInput
            style={styles.notes}
            value={notes}
            onChangeText={setNotes}
            multiline
            placeholder="Add information about your prescription"
            placeholderTextColor="#8A9995"
            textAlignVertical="top"
          />

          {!!error && <Text style={styles.error}>{error}</Text>}

          <Pressable
            onPress={handleUpload}
            disabled={uploading}
            style={[styles.uploadButton, uploading && styles.disabled]}
          >
            {uploading ? (
              <ActivityIndicator color="#FFFFFF" />
            ) : (
              <Text style={styles.uploadButtonText}>Submit prescription</Text>
            )}
          </Pressable>
        </View>

        <Text style={styles.sectionTitle}>Your submissions</Text>

        {loading ? (
          <ActivityIndicator color="#087E70" style={{ marginTop: 20 }} />
        ) : prescriptions.length === 0 ? (
          <Text style={styles.empty}>
            You have not uploaded any prescriptions.
          </Text>
        ) : (
          prescriptions.map((prescription) => (
            <View key={prescription.id} style={styles.prescriptionCard}>
              <Text style={styles.prescriptionName}>
                Prescription #{prescription.id}
              </Text>

              <Text style={styles.fileName}>
                {prescription.original_filename || "Uploaded file"}
              </Text>

              <Text
                style={[
                  styles.status,
                  prescription.status === "APPROVED" && styles.approved,
                  prescription.status === "REJECTED" && styles.rejected,
                ]}
              >
                {prescription.status}
              </Text>

              <Text style={styles.date}>
                Submitted {new Date(prescription.created_at).toLocaleString()}
              </Text>

              {prescription.review_note ? (
                <Text style={styles.reviewNote}>
                  Review note: {prescription.review_note}
                </Text>
              ) : null}
            </View>
          ))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F5F8F7" },
  content: { padding: 20, paddingBottom: 40 },
  back: { color: "#087E70", fontWeight: "800", marginBottom: 18 },
  heading: { fontSize: 25, fontWeight: "800", color: "#142A27" },
  subtitle: { color: "#71817D", fontSize: 12, lineHeight: 19, marginTop: 7 },
  uploadCard: {
    backgroundColor: "#FFFFFF",
    padding: 17,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    marginTop: 22,
  },
  cardTitle: { color: "#142A27", fontSize: 16, fontWeight: "800" },
  help: { color: "#71817D", fontSize: 11, lineHeight: 17, marginTop: 7 },
  chooseButton: {
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: "#087E70",
    borderRadius: 11,
    padding: 15,
    alignItems: "center",
    marginTop: 17,
    backgroundColor: "#F4FAF8",
  },
  chooseText: { color: "#087E70", fontWeight: "800", fontSize: 12 },
  selectedFile: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginTop: 12,
    gap: 10,
  },
  fileName: { color: "#52645F", fontSize: 11, flex: 1 },
  remove: { color: "#C0392B", fontWeight: "700", fontSize: 11 },
  label: { color: "#142A27", fontSize: 12, fontWeight: "700", marginTop: 18 },
  notes: {
    borderWidth: 1,
    borderColor: "#DCE6E2",
    borderRadius: 10,
    height: 90,
    padding: 12,
    color: "#142A27",
    marginTop: 8,
    fontSize: 12,
  },
  uploadButton: {
    backgroundColor: "#087E70",
    padding: 15,
    borderRadius: 11,
    alignItems: "center",
    marginTop: 15,
  },
  uploadButtonText: { color: "#FFFFFF", fontWeight: "800" },
  disabled: { opacity: 0.6 },
  error: { color: "#C0392B", marginTop: 10, fontSize: 12 },
  sectionTitle: {
    color: "#142A27",
    fontSize: 18,
    fontWeight: "800",
    marginTop: 28,
    marginBottom: 13,
  },
  empty: { color: "#71817D", fontSize: 12, marginTop: 12 },
  prescriptionCard: {
    backgroundColor: "#FFFFFF",
    padding: 15,
    borderRadius: 13,
    borderWidth: 1,
    borderColor: "#E2EAE6",
    marginBottom: 10,
  },
  prescriptionName: { color: "#142A27", fontSize: 14, fontWeight: "800" },
  status: {
    color: "#A65B12",
    fontWeight: "800",
    fontSize: 10,
    marginTop: 10,
  },
  approved: { color: "#087E70" },
  rejected: { color: "#C0392B" },
  date: { color: "#71817D", fontSize: 10, marginTop: 7 },
  reviewNote: { color: "#52645F", fontSize: 11, marginTop: 9 },
});
