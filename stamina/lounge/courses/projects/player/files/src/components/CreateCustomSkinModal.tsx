import React, { useState } from "react";
import {
  Platform,
  ActivityIndicator,
  Image,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import * as ImagePicker from "expo-image-picker";
import Ionicons from "@expo/vector-icons/Ionicons";
import { skinsApi } from "../api/endpoints";
import { useSkinStore } from "../store/useSkinStore";
import type { BannerSlot, ButtonStyle, UploadFileAsset } from "../types/api";
import { extractApiError } from "../utils/format";
import {
  BANNER_SLOTS,
  BANNER_SLOT_LABELS,
  BUTTON_STYLES,
  BUTTON_STYLE_LABELS,
  COLORS,
  getSkinAccent,
  getThemedButtonStyle,
  getThemedButtonTextColor,
} from "../utils/theme";

interface CreateCustomSkinModalProps {
  visible: boolean;
  onClose: () => void;
}

export function CreateCustomSkinModal({ visible, onClose }: CreateCustomSkinModalProps) {
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const upsertSkin = useSkinStore((s) => s.upsertSkin);
  const activateSkin = useSkinStore((s) => s.activateSkin);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [buttonStyle, setButtonStyle] = useState<ButtonStyle>("round");
  const [files, setFiles] = useState<Partial<Record<BannerSlot, UploadFileAsset>>>({});
  const [submitting, setSubmitting] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const accent = getSkinAccent(activeSkin);

  const pickPhoto = async (slot: BannerSlot) => {
    setError(null);
    // Android 13+ uses the system Photo Picker, which needs no media permission;
    // requesting one can wrongly report "denied" and block the picker.
    if (Platform.OS !== "android") {
      const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!perm.granted) {
        setError("Нужен доступ к галерее, чтобы выбрать фото.");
        return;
      }
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      allowsEditing: true,
      aspect: [3, 1],
      quality: 0.9,
    });

    if (result.canceled || !result.assets[0]) return;
    const asset = result.assets[0];
    setFiles((prev) => ({
      ...prev,
      [slot]: {
        uri: asset.uri,
        name: asset.fileName || `custom-${slot}.jpg`,
        type: asset.mimeType || "image/jpeg",
      },
    }));
  };

  const clearPhoto = (slot: BannerSlot) => {
    setFiles((prev) => {
      const next = { ...prev };
      delete next[slot];
      return next;
    });
  };

  const handleSubmit = async () => {
    if (!name.trim()) {
      setError("Введите название скина.");
      return;
    }
    if (Object.keys(files).length === 0) {
      setError("Выберите хотя бы одно фото (от 1 до 4).");
      return;
    }

    setSubmitting(true);
    setProgress(0);
    setError(null);
    try {
      const created = await skinsApi.createCustom(
        {
          name: name.trim(),
          description: description.trim() || undefined,
          button_style: buttonStyle,
          animation_type: "gradient-blobs",
          files,
        },
        (pct) => setProgress(pct)
      );
      upsertSkin(created);
      await activateSkin(created.id, true);
      setName("");
      setDescription("");
      setButtonStyle("round");
      setFiles({});
      onClose();
    } catch (err) {
      setError(extractApiError(err, "Не удалось создать скин"));
    } finally {
      setSubmitting(false);
      setProgress(0);
    }
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <View style={styles.header}>
            <Text style={styles.title}>Создать свой скин</Text>
            <Pressable onPress={onClose} hitSlop={8}>
              <Ionicons name="close" size={24} color={COLORS.textMuted} />
            </Pressable>
          </View>

          <ScrollView showsVerticalScrollIndicator={false}>
            <Text style={styles.label}>Название скина</Text>
            <TextInput
              value={name}
              onChangeText={setName}
              placeholder="Например: Мой закат"
              placeholderTextColor={COLORS.textDim}
              style={styles.input}
            />

            <Text style={styles.label}>Описание (необязательно)</Text>
            <TextInput
              value={description}
              onChangeText={setDescription}
              placeholder="Короткое описание темы"
              placeholderTextColor={COLORS.textDim}
              style={styles.input}
            />

            <Text style={styles.label}>Стиль кнопок</Text>
            <View style={styles.chipsRow}>
              {BUTTON_STYLES.map((st) => {
                const selected = buttonStyle === st;
                return (
                  <Pressable
                    key={st}
                    onPress={() => setButtonStyle(st)}
                    style={[
                      styles.chip,
                      selected && { backgroundColor: accent, borderColor: accent },
                    ]}
                  >
                    <Text
                      style={[
                        styles.chipText,
                        selected && { color: "#09090e", fontWeight: "700" },
                      ]}
                    >
                      {BUTTON_STYLE_LABELS[st]}
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            <Text style={styles.label}>Фотографии баннеров (от 1 до 4)</Text>
            <View style={styles.grid}>
              {BANNER_SLOTS.map((slot) => {
                const file = files[slot];
                return (
                  <View key={slot} style={styles.slotBox}>
                    <Text style={styles.slotName}>{BANNER_SLOT_LABELS[slot]}</Text>
                    {file ? (
                      <View style={styles.thumbWrap}>
                        <Image source={{ uri: file.uri }} style={styles.thumb} />
                        <Pressable
                          onPress={() => clearPhoto(slot)}
                          style={styles.clearBtn}
                        >
                          <Ionicons name="close" size={14} color="#fff" />
                        </Pressable>
                      </View>
                    ) : (
                      <Pressable
                        onPress={() => void pickPhoto(slot)}
                        style={styles.pickBox}
                      >
                        <Ionicons name="add-circle-outline" size={24} color={accent} />
                        <Text style={styles.pickText}>Выбрать</Text>
                      </Pressable>
                    )}
                  </View>
                );
              })}
            </View>

            {error ? <Text style={styles.error}>{error}</Text> : null}

            <Pressable
              onPress={() => void handleSubmit()}
              disabled={submitting}
              style={[styles.submitBtn, getThemedButtonStyle(activeSkin, "primary")]}
            >
              {submitting ? (
                <View style={styles.submitRow}>
                  <ActivityIndicator color={getThemedButtonTextColor(activeSkin, "primary")} />
                  <Text
                    style={[
                      styles.submitText,
                      { color: getThemedButtonTextColor(activeSkin, "primary") },
                    ]}
                  >
                    Загрузка {progress > 0 ? `${progress}%` : "..."}
                  </Text>
                </View>
              ) : (
                <Text
                  style={[
                    styles.submitText,
                    { color: getThemedButtonTextColor(activeSkin, "primary") },
                  ]}
                >
                  Создать и активировать
                </Text>
              )}
            </Pressable>
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.75)",
    justifyContent: "flex-end",
  },
  card: {
    backgroundColor: COLORS.surface,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 20,
    maxHeight: "90%",
    borderTopWidth: 1,
    borderColor: COLORS.border,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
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
    marginTop: 10,
  },
  input: {
    backgroundColor: COLORS.surfaceElevated,
    color: COLORS.text,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 11,
    fontSize: 15,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  chipsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 999,
    backgroundColor: COLORS.surfaceElevated,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  chipText: {
    color: COLORS.text,
    fontSize: 13,
  },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
    marginTop: 4,
  },
  slotBox: {
    width: "48%",
    backgroundColor: COLORS.surfaceElevated,
    borderRadius: 12,
    padding: 8,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  slotName: {
    color: COLORS.text,
    fontSize: 12,
    fontWeight: "700",
    marginBottom: 6,
  },
  pickBox: {
    height: 76,
    borderRadius: 8,
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: COLORS.border,
    alignItems: "center",
    justifyContent: "center",
    gap: 4,
  },
  pickText: {
    color: COLORS.textMuted,
    fontSize: 12,
  },
  thumbWrap: {
    position: "relative",
  },
  thumb: {
    width: "100%",
    height: 76,
    borderRadius: 8,
  },
  clearBtn: {
    position: "absolute",
    top: 4,
    right: 4,
    width: 22,
    height: 22,
    borderRadius: 11,
    backgroundColor: "rgba(0,0,0,0.7)",
    alignItems: "center",
    justifyContent: "center",
  },
  error: {
    color: COLORS.danger,
    fontSize: 13,
    marginTop: 10,
  },
  submitBtn: {
    paddingVertical: 14,
    alignItems: "center",
    marginTop: 16,
    marginBottom: 8,
  },
  submitRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  submitText: {
    fontSize: 16,
    fontWeight: "700",
  },
});
