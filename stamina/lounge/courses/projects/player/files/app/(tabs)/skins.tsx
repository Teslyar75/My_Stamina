import React, { useState, type ComponentProps } from "react";
import {
  ActivityIndicator,
  Image,
  Platform,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { skinsApi } from "../../src/api/endpoints";
import { CreateCustomSkinModal } from "../../src/components/CreateCustomSkinModal";
import { SkinBannerEditorModal } from "../../src/components/SkinBannerEditorModal";
import { useAuthStore } from "../../src/store/useAuthStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { Skin } from "../../src/types/api";
import { showAlert } from "../../src/utils/dialog";
import { extractApiError, getImageSource } from "../../src/utils/format";
import {
  BUTTON_STYLE_LABELS,
  COLORS,
  getBannerUrlForSlot,
  getSkinAccent,
  getThemedButtonStyle,
  getThemedButtonTextColor,
  hexWithAlpha,
} from "../../src/utils/theme";

export default function SkinsScreen() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const setServerOrigin = useAuthStore((s) => s.setServerOrigin);
  const logout = useAuthStore((s) => s.logout);
  const appMode = useAuthStore((s) => s.appMode);
  const switchMode = useAuthStore((s) => s.switchMode);

  const skins = useSkinStore((s) => s.skins);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const isLoading = useSkinStore((s) => s.isLoading);
  const error = useSkinStore((s) => s.error);
  const loadSkins = useSkinStore((s) => s.loadSkins);
  const activateSkin = useSkinStore((s) => s.activateSkin);
  const removeSkin = useSkinStore((s) => s.removeSkin);

  const [activatingId, setActivatingId] = useState<string | null>(null);
  const [editingSkin, setEditingSkin] = useState<Skin | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [serverInput, setServerInput] = useState(serverOrigin);

  const accent = getSkinAccent(activeSkin);

  const handleActivate = async (skin: Skin) => {
    setActivatingId(skin.id);
    try {
      await activateSkin(skin.id, Boolean(user));
    } catch (err) {
      showAlert("Ошибка", extractApiError(err, "Не удалось активировать скин"));
    } finally {
      setActivatingId(null);
    }
  };

  const handleDeleteCustom = (skin: Skin) => {
    showAlert(
      "Удалить скин?",
      `Скин «${skin.name}» будет удалён безвозвратно.`,
      [
        { text: "Отмена", style: "cancel" },
        {
          text: "Удалить",
          style: "destructive",
          onPress: async () => {
            try {
              await skinsApi.deleteCustom(skin.id);
              removeSkin(skin.id);
            } catch (err) {
              showAlert("Ошибка", extractApiError(err, "Не удалось удалить скин"));
            }
          },
        },
      ]
    );
  };

  const handleSaveServer = async () => {
    const saved = await setServerOrigin(serverInput);
    setServerInput(saved);
    setShowSettings(false);
    void loadSkins(Boolean(user));
  };

  const presets = skins.filter((s) => s.is_preset);
  const customs = skins.filter((s) => !s.is_preset);

  const renderSkinCard = (skin: Skin) => {
    const isActive = activeSkin?.id === skin.id;
    const previewRaw = getBannerUrlForSlot(skin, "home");
    const previewUri = getImageSource(previewRaw, serverOrigin);
    const isOwner = Boolean(user && !skin.is_preset && skin.owner_id === user.id);

    return (
      <View
        key={skin.id}
        style={[
          styles.skinCard,
          isActive && { borderColor: skin.accent_color || accent, borderWidth: 1.5 },
        ]}
      >
        <View style={styles.skinPreviewWrap}>
          <LinearGradient
            colors={[
              hexWithAlpha(skin.accent_color || accent, 0.6),
              hexWithAlpha(skin.accent_secondary || "#7c3aed", 0.5),
              COLORS.surface,
            ]}
            start={{ x: 0, y: 0 }}
            end={{ x: 1, y: 1 }}
            style={StyleSheet.absoluteFill}
          />
          {previewUri ? (
            <Image
              source={previewUri}
              style={[StyleSheet.absoluteFill, styles.fillImage]}
              resizeMode="cover"
            />
          ) : null}
          <LinearGradient
            colors={["rgba(0,0,0,0.1)", "rgba(9,9,14,0.85)"]}
            style={StyleSheet.absoluteFill}
          />
          <View style={styles.previewTop}>
            <View style={styles.colorDots}>
              <View style={[styles.dot, { backgroundColor: skin.accent_color }]} />
              <View style={[styles.dot, { backgroundColor: skin.accent_secondary }]} />
            </View>
            {isActive ? (
              <View style={[styles.activeBadge, { backgroundColor: skin.accent_color || accent }]}>
                <Text style={styles.activeBadgeText}>Активен</Text>
              </View>
            ) : null}
          </View>
          <View style={styles.previewBottom}>
            <Text style={styles.skinName} numberOfLines={1}>
              {skin.name}
            </Text>
            <Text style={styles.skinMeta} numberOfLines={1}>
              Кнопки: {BUTTON_STYLE_LABELS[skin.button_style] || skin.button_style}
            </Text>
          </View>
        </View>

        {skin.description ? (
          <Text style={styles.skinDesc} numberOfLines={2}>
            {skin.description}
          </Text>
        ) : null}

        <View style={styles.skinActions}>
          <Pressable
            onPress={() => void handleActivate(skin)}
            disabled={isActive || activatingId === skin.id}
            style={[
              styles.activateBtn,
              isActive
                ? styles.activatedBtn
                : { backgroundColor: skin.accent_color || accent },
            ]}
          >
            {activatingId === skin.id ? (
              <ActivityIndicator size="small" color="#09090e" />
            ) : (
              <Text
                style={[
                  styles.activateText,
                  isActive && { color: COLORS.textMuted },
                ]}
              >
                {isActive ? "Выбран" : "Активировать"}
              </Text>
            )}
          </Pressable>

          {user ? (
            <Pressable
              onPress={() => setEditingSkin(skin)}
              style={styles.iconActionBtn}
            >
              <Ionicons name="images-outline" size={18} color={COLORS.text} />
              <Text style={styles.iconActionText}>Баннеры</Text>
            </Pressable>
          ) : null}

          {isOwner ? (
            <Pressable
              onPress={() => handleDeleteCustom(skin)}
              style={styles.deleteBtn}
            >
              <Ionicons name="trash-outline" size={18} color={COLORS.danger} />
            </Pressable>
          ) : null}
        </View>
      </View>
    );
  };

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={
          <RefreshControl
            refreshing={isLoading}
            onRefresh={() => void loadSkins(Boolean(user))}
            tintColor={accent}
          />
        }
      >
        <View style={styles.topHeader}>
          <View style={{ flex: 1 }}>
            <Text style={styles.pageTitle}>Скины и темы</Text>
            <Text style={styles.pageSub}>
              {user
                ? appMode === "standalone" ? "Выберите оформление или создайте своё" : `Аккаунт: ${user.username}`
                : "Гостевой режим — предпросмотр 15 тем"}
            </Text>
          </View>
          {/* В окне программы и в браузере сервера нет: ни режим, ни выход не нужны. */}
          {Platform.OS !== "web" ? (
            <>
          <Pressable
            onPress={() => setShowSettings((v) => !v)}
            style={styles.headerIconBtn}
          >
            <Ionicons name="settings-outline" size={20} color={COLORS.text} />
          </Pressable>
          <Pressable
            onPress={() => {
              void logout();
              router.replace("/(auth)/login");
            }}
            style={styles.headerIconBtn}
          >
            <Ionicons
              name={user ? "log-out-outline" : "log-in-outline"}
              size={20}
              color={user ? COLORS.danger : accent}
            />
          </Pressable>
            </>
          ) : null}
        </View>

        {showSettings ? (
          <View style={styles.settingsCard}>
            <Text style={styles.settingsTitle}>Режим работы</Text>
            <View style={styles.modeRow}>
              {(
                [
                  { id: "standalone", label: "Автономный (без ПК)", icon: "phone-portrait-outline" },
                  { id: "server", label: "Домашний сервер (ПК)", icon: "server-outline" },
                ] as { id: "standalone" | "server"; label: string; icon: ComponentProps<typeof Ionicons>["name"] }[]
              ).map((m) => {
                const active = appMode === m.id;
                return (
                  <Pressable
                    key={m.id}
                    onPress={() => {
                      if (active) return;
                      void switchMode(m.id).then(() => loadSkins(true));
                    }}
                    style={[
                      styles.modeOption,
                      active && { borderColor: accent, backgroundColor: hexWithAlpha(accent, 0.18) },
                    ]}
                  >
                    <Ionicons name={m.icon} size={18} color={active ? accent : COLORS.textMuted} />
                    <Text style={[styles.modeOptionText, active && { color: accent }]}>{m.label}</Text>
                  </Pressable>
                );
              })}
            </View>
            <Text style={styles.modeHint}>
              {appMode === "standalone"
                ? "Сейчас: автономный режим. Скины, баннеры и обложки внутри приложения, музыка и импорт — напрямую из Jamendo, библиотека хранится в памяти телефона."
                : "Сейчас: домашний сервер " + serverOrigin}
            </Text>
            {appMode === "server" ? (
              <>
            <Text style={styles.settingsTitle}>Адрес Go-сервера</Text>
            <TextInput
              value={serverInput}
              onChangeText={setServerInput}
              placeholder="http://192.168.1.100:8080"
              placeholderTextColor={COLORS.textDim}
              autoCapitalize="none"
              autoCorrect={false}
              style={styles.input}
            />
            <Pressable
              onPress={() => void handleSaveServer()}
              style={[styles.saveBtn, getThemedButtonStyle(activeSkin, "primary")]}
            >
              <Text
                style={[
                  styles.saveBtnText,
                  { color: getThemedButtonTextColor(activeSkin, "primary") },
                ]}
              >
                Сохранить и обновить
              </Text>
            </Pressable>
              </>
            ) : null}
          </View>
        ) : null}

        {user ? (
          <Pressable
            onPress={() => setCreateOpen(true)}
            style={[styles.createBtn, getThemedButtonStyle(activeSkin, "primary")]}
          >
            <Ionicons
              name="sparkles"
              size={18}
              color={getThemedButtonTextColor(activeSkin, "primary")}
            />
            <Text
              style={[
                styles.createBtnText,
                { color: getThemedButtonTextColor(activeSkin, "primary") },
              ]}
            >
              Создать свой скин из 1–4 фото
            </Text>
          </Pressable>
        ) : (
          <View style={styles.guestNotice}>
            <Ionicons name="information-circle-outline" size={18} color={accent} />
            <Text style={styles.guestNoticeText}>
              Войдите в аккаунт, чтобы загружать свои фото на 4 баннера и создавать собственные скины.
            </Text>
          </View>
        )}

        {error ? <Text style={styles.error}>{error}</Text> : null}

        {customs.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Мои скины ({customs.length})</Text>
            {customs.map(renderSkinCard)}
          </View>
        ) : null}

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>
            Встроенные темы ({presets.length})
          </Text>
          {presets.map(renderSkinCard)}
        </View>
      </ScrollView>

      <SkinBannerEditorModal
        skin={editingSkin}
        onClose={() => setEditingSkin(null)}
      />
      <CreateCustomSkinModal
        visible={createOpen}
        onClose={() => setCreateOpen(false)}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  modeRow: {
    flexDirection: "row",
    gap: 8,
    marginTop: 8,
    marginBottom: 8,
  },
  modeOption: {
    flex: 1,
    alignItems: "center",
    gap: 4,
    paddingVertical: 10,
    paddingHorizontal: 6,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: COLORS.surfaceElevated,
  },
  modeOptionText: {
    color: COLORS.textMuted,
    fontSize: 12,
    fontWeight: "700",
    textAlign: "center",
  },
  modeHint: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginBottom: 10,
  },
  safe: {
    flex: 1,
    backgroundColor: COLORS.bg,
  },
  scroll: {
    padding: 16,
    paddingBottom: 32,
  },
  topHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    marginBottom: 14,
  },
  pageTitle: {
    color: COLORS.text,
    fontSize: 24,
    fontWeight: "900",
  },
  pageSub: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginTop: 2,
  },
  headerIconBtn: {
    width: 40,
    height: 40,
    borderRadius: 12,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
    alignItems: "center",
    justifyContent: "center",
  },
  settingsCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 14,
    padding: 14,
    marginBottom: 14,
    borderWidth: 1,
    borderColor: COLORS.border,
    gap: 10,
  },
  settingsTitle: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "700",
  },
  input: {
    backgroundColor: COLORS.surfaceElevated,
    color: COLORS.text,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  saveBtn: {
    paddingVertical: 10,
    alignItems: "center",
  },
  saveBtnText: {
    fontSize: 14,
    fontWeight: "700",
  },
  createBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 13,
    marginBottom: 16,
  },
  createBtnText: {
    fontSize: 15,
    fontWeight: "800",
  },
  guestNotice: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    padding: 12,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  guestNoticeText: {
    flex: 1,
    color: COLORS.textMuted,
    fontSize: 13,
  },
  error: {
    color: COLORS.danger,
    fontSize: 13,
    marginBottom: 12,
  },
  section: {
    marginBottom: 20,
    gap: 12,
  },
  sectionTitle: {
    color: COLORS.text,
    fontSize: 18,
    fontWeight: "800",
    marginBottom: 2,
  },
  skinCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    overflow: "hidden",
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 12,
    gap: 10,
  },
  skinPreviewWrap: {
    height: 108,
    borderRadius: 12,
    overflow: "hidden",
    justifyContent: "space-between",
    padding: 10,
  },
  previewTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  colorDots: {
    flexDirection: "row",
    gap: 6,
  },
  dot: {
    width: 14,
    height: 14,
    borderRadius: 7,
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.4)",
  },
  activeBadge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 999,
  },
  activeBadgeText: {
    color: "#09090e",
    fontSize: 11,
    fontWeight: "800",
  },
  previewBottom: {},
  skinName: {
    color: COLORS.text,
    fontSize: 17,
    fontWeight: "800",
  },
  skinMeta: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 1,
  },
  skinDesc: {
    color: COLORS.textMuted,
    fontSize: 13,
  },
  skinActions: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  activateBtn: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 10,
    alignItems: "center",
  },
  activatedBtn: {
    backgroundColor: COLORS.surfaceElevated,
  },
  activateText: {
    color: "#09090e",
    fontSize: 14,
    fontWeight: "800",
  },
  iconActionBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: COLORS.surfaceElevated,
  },
  iconActionText: {
    color: COLORS.text,
    fontSize: 13,
    fontWeight: "600",
  },
  deleteBtn: {
    padding: 10,
    borderRadius: 10,
    backgroundColor: COLORS.surfaceElevated,
  },
  fillImage: {
    width: "100%",
    height: "100%",
  },
});
