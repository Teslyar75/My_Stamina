import React, { useState } from "react";
import {
  ActivityIndicator,
  Modal,
  Pressable,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { isStandalone } from "../api/standalone";
import { useLibraryStore } from "../store/useLibraryStore";
import { useSkinStore } from "../store/useSkinStore";
import { extractApiError } from "../utils/format";
import {
  COLORS,
  getSkinAccent,
  getThemedButtonStyle,
  getThemedButtonTextColor,
} from "../utils/theme";

interface CreatePlaylistModalProps {
  visible: boolean;
  onClose: () => void;
}

export function CreatePlaylistModal({ visible, onClose }: CreatePlaylistModalProps) {
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const createPlaylist = useLibraryStore((s) => s.createPlaylist);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [isPublic, setIsPublic] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const accent = getSkinAccent(activeSkin);

  const handleSubmit = async () => {
    if (!name.trim()) {
      setError("Введите название плейлиста.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await createPlaylist({
        name: name.trim(),
        description: description.trim() || undefined,
        is_public: isPublic && !isStandalone(),
      });
      setName("");
      setDescription("");
      setIsPublic(true);
      onClose();
    } catch (err) {
      setError(extractApiError(err, "Не удалось создать плейлист"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <View style={styles.header}>
            <Text style={styles.title}>Новый плейлист</Text>
            <Pressable onPress={onClose} hitSlop={8}>
              <Ionicons name="close" size={24} color={COLORS.textMuted} />
            </Pressable>
          </View>

          <Text style={styles.label}>Название</Text>
          <TextInput
            value={name}
            onChangeText={setName}
            placeholder="Например: Вечерний драйв"
            placeholderTextColor={COLORS.textDim}
            style={styles.input}
          />

          <Text style={styles.label}>Описание</Text>
          <TextInput
            value={description}
            onChangeText={setDescription}
            placeholder="Необязательно"
            placeholderTextColor={COLORS.textDim}
            style={[styles.input, styles.multiline]}
            multiline
          />

          {isStandalone() ? null : (
          <View style={styles.switchRow}>
            <Text style={styles.switchLabel}>Публичный плейлист</Text>
            <Switch
              value={isPublic}
              onValueChange={setIsPublic}
              trackColor={{ false: "#333", true: accent }}
              thumbColor="#fff"
            />
          </View>
          )}

          {error ? <Text style={styles.error}>{error}</Text> : null}

          <Pressable
            onPress={() => void handleSubmit()}
            disabled={loading}
            style={[styles.submitBtn, getThemedButtonStyle(activeSkin, "primary")]}
          >
            {loading ? (
              <ActivityIndicator color={getThemedButtonTextColor(activeSkin, "primary")} />
            ) : (
              <Text
                style={[
                  styles.submitText,
                  { color: getThemedButtonTextColor(activeSkin, "primary") },
                ]}
              >
                Создать
              </Text>
            )}
          </Pressable>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.7)",
    justifyContent: "flex-end",
  },
  card: {
    backgroundColor: COLORS.surface,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 20,
    borderTopWidth: 1,
    borderColor: COLORS.border,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 16,
  },
  title: {
    color: COLORS.text,
    fontSize: 20,
    fontWeight: "800",
  },
  label: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginBottom: 6,
    marginTop: 8,
  },
  input: {
    backgroundColor: COLORS.surfaceElevated,
    color: COLORS.text,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 15,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  multiline: {
    minHeight: 72,
    textAlignVertical: "top",
  },
  switchRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: 14,
    marginBottom: 12,
  },
  switchLabel: {
    color: COLORS.text,
    fontSize: 15,
  },
  error: {
    color: COLORS.danger,
    fontSize: 13,
    marginBottom: 10,
  },
  submitBtn: {
    paddingVertical: 14,
    alignItems: "center",
    marginTop: 4,
  },
  submitText: {
    fontSize: 16,
    fontWeight: "700",
  },
});
