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
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import * as ImagePicker from "expo-image-picker";
import Ionicons from "@expo/vector-icons/Ionicons";
import { skinsApi } from "../api/endpoints";
import { useAuthStore } from "../store/useAuthStore";
import { useSkinStore } from "../store/useSkinStore";
import type { BannerSlot, Skin } from "../types/api";
import { extractApiError, getImageSource } from "../utils/format";
import {
  BANNER_SLOTS,
  BANNER_SLOT_LABELS,
  COLORS,
  getBannerUrlForSlot,
  getSkinAccent,
} from "../utils/theme";

interface SkinBannerEditorModalProps {
  skin: Skin | null;
  onClose: () => void;
}

export function SkinBannerEditorModal({ skin, onClose }: SkinBannerEditorModalProps) {
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const upsertSkin = useSkinStore((s) => s.upsertSkin);
  const currentSkin = useSkinStore(
    (s) => (skin ? s.skins.find((item) => item.id === skin.id) ?? skin : null)
  );

  const [busySlot, setBusySlot] = useState<BannerSlot | null>(null);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const insets = useSafeAreaInsets();

  if (!currentSkin) return null;

  const accent = getSkinAccent(currentSkin);

  const handlePickAndUpload = async (slot: BannerSlot) => {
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

    setBusySlot(slot);
    setProgress(0);
    try {
      const updated = await skinsApi.uploadBanner(
        currentSkin.id,
        slot,
        {
          uri: asset.uri,
          name: asset.fileName || `banner-${slot}.jpg`,
          type: asset.mimeType || "image/jpeg",
        },
        (pct) => setProgress(pct)
      );
      upsertSkin(updated);
    } catch (err) {
      setError(extractApiError(err, "Не удалось загрузить баннер"));
    } finally {
      setBusySlot(null);
      setProgress(0);
    }
  };

  const handleReset = async (slot: BannerSlot) => {
    setError(null);
    setBusySlot(slot);
    try {
      const updated = await skinsApi.resetBanner(currentSkin.id, slot);
      upsertSkin(updated);
    } catch (err) {
      setError(extractApiError(err, "Не удалось сбросить баннер"));
    } finally {
      setBusySlot(null);
    }
  };

  return (
    <Modal visible={Boolean(skin)} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Text style={styles.title}>Баннеры скина</Text>
              <Text style={styles.subtitle}>{currentSkin.name}</Text>
            </View>
            <Pressable onPress={onClose} hitSlop={8}>
              <Ionicons name="close" size={24} color={COLORS.textMuted} />
            </Pressable>
          </View>

          {error ? <Text style={styles.error}>{error}</Text> : null}

          <ScrollView
            showsVerticalScrollIndicator={false}
            contentContainerStyle={{ paddingBottom: Math.max(insets.bottom, 24) + 24 }}
          >
            {BANNER_SLOTS.map((slot) => {
              const rawUrl = getBannerUrlForSlot(currentSkin, slot);
              const uri = getImageSource(rawUrl, serverOrigin);
              const hasCustom = Boolean(currentSkin.custom_banners?.[slot]);
              const isBusy = busySlot === slot;

              return (
                <View key={slot} style={styles.slotCard}>
                  <View style={styles.slotTop}>
                    <Text style={styles.slotTitle}>{BANNER_SLOT_LABELS[slot]}</Text>
                    {hasCustom ? (
                      <Text style={[styles.customTag, { color: accent }]}>Своё фото</Text>
                    ) : null}
                  </View>

                  <View style={styles.previewWrap}>
                    {uri ? (
                      <Image source={uri} style={styles.preview} resizeMode="cover" />
                    ) : (
                      <View style={[styles.preview, styles.previewFallback]}>
                        <Ionicons name="image-outline" size={26} color={COLORS.textDim} />
                        <Text style={styles.previewEmptyText}>Нет изображения</Text>
                      </View>
                    )}
                    {isBusy ? (
                      <View style={styles.progressOverlay}>
                        <ActivityIndicator color={accent} />
                        {progress > 0 ? (
                          <Text style={styles.progressText}>{progress}%</Text>
                        ) : null}
                      </View>
                    ) : null}
                  </View>

                    <View style={styles.actions}>
                      <Pressable
                        onPress={() => void handlePickAndUpload(slot)}
                        disabled={busySlot !== null}
                        style={[styles.actionBtn, { backgroundColor: accent }]}
                      >
                        <Ionicons name="image" size={16} color="#09090e" />
                        <Text style={styles.actionPrimaryText}>Выбрать фото</Text>
                      </Pressable>

                      {hasCustom ? (
                        <Pressable
                          onPress={() => void handleReset(slot)}
                          disabled={busySlot !== null}
                          style={styles.resetBtn}
                        >
                          <Ionicons name="refresh" size={16} color={COLORS.text} />
                          <Text style={styles.resetText}>Сбросить</Text>
                        </Pressable>
                      ) : null}
                    </View>
                </View>
              );
            })}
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
    maxHeight: "88%",
    borderTopWidth: 1,
    borderColor: COLORS.border,
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 14,
  },
  title: {
    color: COLORS.text,
    fontSize: 20,
    fontWeight: "800",
  },
  subtitle: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginTop: 2,
  },
  lockedBox: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: COLORS.surfaceElevated,
    borderRadius: 12,
    padding: 12,
    gap: 10,
    marginBottom: 12,
  },
  lockedText: {
    flex: 1,
    color: COLORS.textMuted,
    fontSize: 13,
  },
  error: {
    color: COLORS.danger,
    fontSize: 13,
    marginBottom: 10,
  },
  slotCard: {
    backgroundColor: COLORS.surfaceElevated,
    borderRadius: 14,
    padding: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  slotTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  slotTitle: {
    color: COLORS.text,
    fontSize: 15,
    fontWeight: "700",
  },
  customTag: {
    fontSize: 12,
    fontWeight: "700",
  },
  previewWrap: {
    position: "relative",
    borderRadius: 10,
    overflow: "hidden",
    marginBottom: 10,
  },
  preview: {
    width: "100%",
    height: 92,
    backgroundColor: COLORS.bg,
  },
  previewFallback: {
    alignItems: "center",
    justifyContent: "center",
    gap: 4,
  },
  previewEmptyText: {
    color: COLORS.textDim,
    fontSize: 12,
  },
  progressOverlay: {
    ...StyleSheet.absoluteFill,
    backgroundColor: "rgba(0,0,0,0.65)",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  progressText: {
    color: COLORS.text,
    fontSize: 13,
    fontWeight: "700",
  },
  actions: {
    flexDirection: "row",
    gap: 8,
  },
  actionBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 10,
    borderRadius: 10,
  },
  actionPrimaryText: {
    color: "#09090e",
    fontSize: 14,
    fontWeight: "700",
  },
  resetBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 10,
    paddingHorizontal: 14,
    borderRadius: 10,
    backgroundColor: "rgba(255,255,255,0.08)",
  },
  resetText: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "600",
  },
});
