import React, { useState } from "react";
import { ActivityIndicator, Linking, Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { checkJamendoKey } from "../api/jamendo";
import { PROBLEM_TEXT, SHARED_CLIENT_ID, useJamendoAccess } from "../api/jamendoKey";
import { useSkinStore } from "../store/useSkinStore";
import { cleanClientId } from "../utils/text";
import { COLORS, getSkinAccent, getThemedButtonStyle, getThemedButtonTextColor } from "../utils/theme";

const PORTAL = "https://devportal.jamendo.com/";
const TERMS = "https://devportal.jamendo.com/api_terms_of_use";
const LICENSING = "https://licensing.jamendo.com/";
const go = (url: string) => void Linking.openURL(url).catch(() => undefined);

/** Предупреждение, когда Jamendo отказал: нажатие открывает настройку доступа. */
export function JamendoNotice() {
  const { problem, show } = useJamendoAccess();
  if (!problem) return null;
  return (
    <Pressable accessibilityRole="button" onPress={() => show(true)} style={s.notice}>
      <Ionicons name="key-outline" size={20} color={COLORS.danger} />
      <Text style={s.noticeText}>{PROBLEM_TEXT[problem]}</Text>
      <Ionicons name="chevron-forward" size={18} color={COLORS.textMuted} />
    </Pressable>
  );
}

export function JamendoAccessModal() {
  const { own, open, show, save } = useJamendoAccess();
  const skin = useSkinStore((x) => x.activeSkin);
  const accent = getSkinAccent(skin);
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const close = () => {
    setError("");
    setValue("");
    show(false);
  };

  const submit = async () => {
    const id = cleanClientId(value);
    if (!id) return setError("Это не похоже на Client ID. Скопируйте его целиком из своего кабинета Jamendo.");
    setBusy(true);
    setError("");
    const problem = await checkJamendoKey(id);
    setBusy(false);
    if (problem === "network") return setError("Нет связи с Jamendo. Проверьте интернет и попробуйте ещё раз.");
    if (problem) return setError(PROBLEM_TEXT[problem]);
    await save(id);
    close();
  };

  const link = (label: string, url: string) => (
    <Text accessibilityRole="link" onPress={() => go(url)} style={[s.link, { color: accent }]}>{label}</Text>
  );

  return (
    <Modal visible={open} transparent animationType="slide" onRequestClose={close}>
      <View style={s.backdrop}>
        <View style={s.card}>
          <View style={s.head}>
            <Text style={s.title}>Свой доступ к Jamendo</Text>
            <Pressable accessibilityRole="button" accessibilityLabel="Закрыть" onPress={close} hitSlop={8}>
              <Ionicons name="close" size={24} color={COLORS.textMuted} />
            </Pressable>
          </View>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ gap: 12, paddingBottom: 8 }}>
            <Text style={s.text}>
              {own
                ? `Подключён ваш ключ ${own.slice(0, 3)}•••. Музыка идёт по вашему договору с Jamendo.`
                : "Музыку даёт сервис Jamendo. Вы можете принять его условия сами и слушать по своему ключу, со своим лимитом."}
            </Text>
            <Text style={s.step}>1. {link("Зарегистрируйтесь на сайте Jamendo", PORTAL)} и примите {link("их условия", TERMS)}.</Text>
            <Text style={s.step}>2. В кабинете создайте приложение: имя любое, например «Мой проигрыватель».</Text>
            <Text style={s.step}>3. Скопируйте его Client ID и вставьте сюда.</Text>
            <TextInput
              value={value}
              onChangeText={setValue}
              placeholder="Client ID"
              placeholderTextColor={COLORS.textDim}
              accessibilityLabel="Client ID Jamendo"
              autoCapitalize="none"
              autoCorrect={false}
              style={s.input}
            />
            {error ? <Text accessibilityRole="alert" style={s.error}>{error}</Text> : null}
            <Pressable accessibilityRole="button" disabled={busy} onPress={() => void submit()} style={[s.btn, getThemedButtonStyle(skin, "primary")]}>
              {busy ? <ActivityIndicator color={getThemedButtonTextColor(skin, "primary")} />
                : <Text style={[s.btnText, { color: getThemedButtonTextColor(skin, "primary") }]}>Проверить и сохранить</Text>}
            </Pressable>
            {own ? (
              <Pressable accessibilityRole="button" onPress={() => void save("").then(close)} style={s.btn}>
                <Text style={[s.btnText, { color: COLORS.danger }]}>{SHARED_CLIENT_ID ? "Убрать мой ключ, вернуть общий" : "Убрать мой ключ"}</Text>
              </Pressable>
            ) : null}
            <Text style={s.small}>
              Бесплатный доступ — для личного, некоммерческого прослушивания. Для кафе, магазина, видео или рекламы нужна отдельная лицензия: {link("Jamendo Licensing", LICENSING)}.
            </Text>
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const s = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.65)", justifyContent: "flex-end" },
  card: { maxHeight: "92%", backgroundColor: COLORS.surface, borderTopLeftRadius: 22, borderTopRightRadius: 22, padding: 18, gap: 12 },
  head: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  title: { color: COLORS.text, fontSize: 19, fontWeight: "800" },
  text: { color: COLORS.text, fontSize: 15, lineHeight: 21 },
  step: { color: COLORS.text, fontSize: 15, lineHeight: 22 },
  link: { fontWeight: "700", textDecorationLine: "underline" },
  input: { height: 48, borderRadius: 12, borderWidth: 1, borderColor: COLORS.border, backgroundColor: COLORS.surfaceElevated, color: COLORS.text, paddingHorizontal: 14, fontSize: 16 },
  error: { color: COLORS.danger, fontSize: 14 },
  btn: { minHeight: 48, alignItems: "center", justifyContent: "center" },
  btnText: { fontSize: 15, fontWeight: "800" },
  small: { color: COLORS.textMuted, fontSize: 13, lineHeight: 19 },
  notice: { flexDirection: "row", alignItems: "center", gap: 10, marginHorizontal: 16, marginBottom: 18, padding: 12, borderRadius: 14, borderWidth: 1, borderColor: COLORS.danger, backgroundColor: COLORS.surface },
  noticeText: { flex: 1, color: COLORS.text, fontSize: 14 },
});
