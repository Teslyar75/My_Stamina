import React, { useState } from "react";
import {
  ActivityIndicator,
  Image,
  KeyboardAvoidingView,
  Platform,
  Pressable,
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
import { useAuthStore } from "../../src/store/useAuthStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import {
  COLORS,
  getSkinAccent,
  getSkinSecondary,
  getThemedButtonStyle,
  getThemedButtonTextColor,
  hexWithAlpha,
} from "../../src/utils/theme";

export default function LoginScreen() {
  const router = useRouter();
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const isLoading = useAuthStore((s) => s.isLoading);
  const error = useAuthStore((s) => s.error);
  const login = useAuthStore((s) => s.login);
  const register = useAuthStore((s) => s.register);
  const setServerOrigin = useAuthStore((s) => s.setServerOrigin);
  const enterGuestMode = useAuthStore((s) => s.enterGuestMode);
  const enterStandaloneMode = useAuthStore((s) => s.enterStandaloneMode);
  const clearError = useAuthStore((s) => s.clearError);

  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [serverInput, setServerInput] = useState(serverOrigin);
  const [showServerBox, setShowServerBox] = useState(false);
  const [serverSavedMsg, setServerSavedMsg] = useState<string | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);

  const accent = getSkinAccent(activeSkin);
  const secondary = getSkinSecondary(activeSkin);

  const handleSaveServer = async () => {
    const saved = await setServerOrigin(serverInput);
    setServerInput(saved);
    setServerSavedMsg(`Сервер сохранён: ${saved}`);
    setTimeout(() => setServerSavedMsg(null), 2500);
  };

  const handleSubmit = async () => {
    setLocalError(null);
    clearError();
    if (!email.trim() || !password) {
      setLocalError("Введите email и пароль.");
      return;
    }
    if (mode === "register" && password.length < 6) {
      setLocalError("Пароль должен быть не короче 6 символов.");
      return;
    }
    try {
      if (serverInput.trim() && serverInput.trim() !== serverOrigin) {
        await setServerOrigin(serverInput);
      }
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, password, username);
      }
      router.replace("/(tabs)");
    } catch {
      // error is displayed from store
    }
  };

  const handleStandalone = async () => {
    setLocalError(null);
    clearError();
    await enterStandaloneMode();
    router.replace("/(tabs)");
  };

  const handleGuest = async () => {
    if (serverInput.trim() && serverInput.trim() !== serverOrigin) {
      await setServerOrigin(serverInput);
    }
    enterGuestMode();
    router.replace("/(tabs)/skins");
  };

  return (
    <SafeAreaView style={styles.safe}>
      <LinearGradient
        colors={[hexWithAlpha(accent, 0.25), hexWithAlpha(secondary, 0.16), COLORS.bg]}
        style={StyleSheet.absoluteFill}
      />
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView
          contentContainerStyle={styles.scroll}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.logoWrap}>
            <Image
              source={require("../../assets/icon.png")}
              style={styles.logoImage}
              resizeMode="cover"
            />
            <Text style={styles.brand}>Мой проигрыватель</Text>
            <Text style={styles.tagline}>
              Музыка, 15 тем оформления и синхронизация с Go-сервером
            </Text>
          </View>

          <Pressable
            onPress={() => void handleStandalone()}
            style={({ pressed }) => [
              styles.standaloneBtn,
              { borderColor: accent, backgroundColor: hexWithAlpha(accent, 0.16) },
              pressed && { opacity: 0.8 },
            ]}
          >
            <View style={[styles.standaloneIcon, { backgroundColor: accent }]}>
              <Ionicons name="phone-portrait" size={24} color="#09090e" />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.standaloneTitle}>Автономный режим (без ПК)</Text>
              <Text style={styles.standaloneSub}>Все 15 скинов внутри + музыка из Jamendo</Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={accent} />
          </Pressable>

          <View style={styles.card}>
            <Text style={styles.serverLoginHint}>Или войдите на домашний Go-сервер (ПК):</Text>
            <View style={styles.modeTabs}>
              <Pressable
                onPress={() => {
                  setMode("login");
                  setLocalError(null);
                  clearError();
                }}
                style={[
                  styles.modeTab,
                  mode === "login" && { backgroundColor: hexWithAlpha(accent, 0.2), borderColor: accent },
                ]}
              >
                <Text
                  style={[
                    styles.modeTabText,
                    mode === "login" && { color: accent },
                  ]}
                >
                  Вход
                </Text>
              </Pressable>
              <Pressable
                onPress={() => {
                  setMode("register");
                  setLocalError(null);
                  clearError();
                }}
                style={[
                  styles.modeTab,
                  mode === "register" && { backgroundColor: hexWithAlpha(accent, 0.2), borderColor: accent },
                ]}
              >
                <Text
                  style={[
                    styles.modeTabText,
                    mode === "register" && { color: accent },
                  ]}
                >
                  Регистрация
                </Text>
              </Pressable>
            </View>

            {mode === "register" ? (
              <>
                <Text style={styles.label}>Имя пользователя</Text>
                <TextInput
                  value={username}
                  onChangeText={setUsername}
                  placeholder="Например: Sergey"
                  placeholderTextColor={COLORS.textDim}
                  autoCapitalize="none"
                  style={styles.input}
                />
              </>
            ) : null}

            <Text style={styles.label}>Email</Text>
            <TextInput
              value={email}
              onChangeText={setEmail}
              placeholder="name@example.com"
              placeholderTextColor={COLORS.textDim}
              autoCapitalize="none"
              keyboardType="email-address"
              style={styles.input}
            />

            <Text style={styles.label}>Пароль</Text>
            <TextInput
              value={password}
              onChangeText={setPassword}
              placeholder="••••••••"
              placeholderTextColor={COLORS.textDim}
              secureTextEntry
              style={styles.input}
            />

            {localError || error ? (
              <Text style={styles.error}>{localError || error}</Text>
            ) : null}

            <Pressable
              onPress={() => void handleSubmit()}
              disabled={isLoading}
              style={[styles.primaryBtn, getThemedButtonStyle(activeSkin, "primary")]}
            >
              {isLoading ? (
                <ActivityIndicator color={getThemedButtonTextColor(activeSkin, "primary")} />
              ) : (
                <Text
                  style={[
                    styles.primaryBtnText,
                    { color: getThemedButtonTextColor(activeSkin, "primary") },
                  ]}
                >
                  {mode === "login" ? "Войти" : "Создать аккаунт"}
                </Text>
              )}
            </Pressable>

            <Pressable onPress={() => void handleGuest()} style={styles.guestBtn}>
              <Ionicons name="color-palette-outline" size={18} color={COLORS.textMuted} />
              <Text style={styles.guestBtnText}>Войти как гость (посмотреть скины)</Text>
            </Pressable>
          </View>

          <View style={styles.serverCard}>
            <Pressable
              onPress={() => setShowServerBox((v) => !v)}
              style={styles.serverHeader}
            >
              <View style={styles.serverHeaderLeft}>
                <Ionicons name="server-outline" size={18} color={accent} />
                <View>
                  <Text style={styles.serverTitle}>Адрес Go-сервера</Text>
                  <Text style={styles.serverCurrent} numberOfLines={1}>
                    {serverOrigin}
                  </Text>
                </View>
              </View>
              <Ionicons
                name={showServerBox ? "chevron-up" : "chevron-down"}
                size={18}
                color={COLORS.textMuted}
              />
            </Pressable>

            {showServerBox ? (
              <View style={styles.serverBody}>
                <Text style={styles.serverHint}>
                  Укажите IP вашего ПК в локальной сети Wi-Fi, например http://192.168.1.100:8080
                </Text>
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
                  style={[styles.saveServerBtn, { borderColor: accent }]}
                >
                  <Text style={[styles.saveServerText, { color: accent }]}>
                    Сохранить адрес сервера
                  </Text>
                </Pressable>
                {serverSavedMsg ? (
                  <Text style={styles.savedOk}>{serverSavedMsg}</Text>
                ) : null}
              </View>
            ) : null}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: COLORS.bg,
  },
  scroll: {
    flexGrow: 1,
    justifyContent: "center",
    padding: 20,
    gap: 18,
  },
  logoWrap: {
    alignItems: "center",
    marginBottom: 4,
  },
  logoImage: {
    width: 84,
    height: 84,
    borderRadius: 22,
    marginBottom: 10,
  },
  standaloneBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderRadius: 18,
    borderWidth: 1.5,
    padding: 14,
  },
  standaloneIcon: {
    width: 44,
    height: 44,
    borderRadius: 14,
    alignItems: "center",
    justifyContent: "center",
  },
  standaloneTitle: {
    color: COLORS.text,
    fontSize: 16,
    fontWeight: "800",
  },
  standaloneSub: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 2,
  },
  serverLoginHint: {
    color: COLORS.textMuted,
    fontSize: 12,
    fontWeight: "600",
    marginBottom: 10,
  },
  brand: {
    color: COLORS.text,
    fontSize: 30,
    fontWeight: "900",
    letterSpacing: 0.5,
  },
  tagline: {
    color: COLORS.textMuted,
    fontSize: 13,
    textAlign: "center",
    marginTop: 4,
  },
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: 20,
    padding: 18,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  modeTabs: {
    flexDirection: "row",
    gap: 8,
    marginBottom: 12,
  },
  modeTab: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: 12,
    alignItems: "center",
    backgroundColor: COLORS.surfaceElevated,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  modeTabText: {
    color: COLORS.textMuted,
    fontSize: 14,
    fontWeight: "700",
  },
  label: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginTop: 10,
    marginBottom: 6,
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
  error: {
    color: COLORS.danger,
    fontSize: 13,
    marginTop: 12,
  },
  primaryBtn: {
    paddingVertical: 14,
    alignItems: "center",
    marginTop: 16,
  },
  primaryBtnText: {
    fontSize: 16,
    fontWeight: "800",
  },
  guestBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 12,
    marginTop: 10,
  },
  guestBtnText: {
    color: COLORS.textMuted,
    fontSize: 14,
    fontWeight: "600",
  },
  serverCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 14,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  serverHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  serverHeaderLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    flex: 1,
  },
  serverTitle: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "700",
  },
  serverCurrent: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 1,
  },
  serverBody: {
    marginTop: 12,
    gap: 8,
  },
  serverHint: {
    color: COLORS.textMuted,
    fontSize: 12,
  },
  saveServerBtn: {
    paddingVertical: 10,
    borderRadius: 10,
    borderWidth: 1,
    alignItems: "center",
    marginTop: 4,
  },
  saveServerText: {
    fontSize: 14,
    fontWeight: "700",
  },
  savedOk: {
    color: COLORS.success,
    fontSize: 12,
    fontWeight: "600",
  },
});
