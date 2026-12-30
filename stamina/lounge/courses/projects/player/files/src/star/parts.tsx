/** Форма аккаунта Star Typing, «Поделиться» с QR и «Все приложения». Общие для четырёх приложений (см. shared/README.md). */
import Ionicons from "@expo/vector-icons/Ionicons";
import React, { useEffect, useState } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Linking, Modal, Platform, Pressable, ScrollView, Share, StyleSheet, Text, TextInput, View } from "react-native";
import { AccountError, blockedByBrowser, serverInfo, type Form, type Info } from "./api";
import QR from "./qr.json";
import { text, TEXTS, type Key } from "./texts";

export type Look = { bg: string; surface: string; text: string; muted: string; accent: string; danger: string };
export type AppId = keyof typeof QR;
export type Props = { app: AppId; name: string; lang: string; look: Look };

const page = () => (Platform.OS === "web" && typeof location !== "undefined" ? location.protocol : "");

export function Sheet({ open, title, onClose, look, lang, children }: Props & { open: boolean; title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <Modal visible={open} transparent animationType="slide" onRequestClose={onClose}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={s.back}>
        <View accessibilityViewIsModal style={[s.card, { backgroundColor: look.surface, borderColor: look.accent }]}>
          <View style={s.head}>
            <Text accessibilityRole="header" style={[s.title, { color: look.text }]}>{title}</Text>
            <Pressable accessibilityRole="button" accessibilityLabel={text(lang, "close")} hitSlop={10} onPress={onClose} style={s.x}>
              <Ionicons name="close" size={24} color={look.muted} />
            </Pressable>
          </View>
          <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={s.body}>{children}</ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

export function Button({ label, look, main, busy, onPress }: { label: string; look: Look; main?: boolean; busy?: boolean; onPress: () => void }) {
  return (
    <Pressable
      accessibilityRole="button" accessibilityState={{ disabled: !!busy, busy: !!busy }} disabled={busy} onPress={onPress}
      style={({ pressed }) => [s.btn, { borderColor: look.accent, backgroundColor: main ? look.accent : "transparent", opacity: pressed ? 0.7 : 1 }]}
    >
      {busy ? <ActivityIndicator color={main ? look.bg : look.accent} /> : <Text style={[s.btnText, { color: main ? look.bg : look.accent }]}>{label}</Text>}
    </Pressable>
  );
}

function Field({ label, look, right, ...input }: { label: string; look: Look; right?: React.ReactNode } & React.ComponentProps<typeof TextInput>) {
  return (
    <View style={{ gap: 5 }}>
      <Text style={{ color: look.muted, fontSize: 13 }}>{label}</Text>
      <View style={[s.field, { borderColor: look.muted, backgroundColor: look.bg }]}>
        <TextInput accessibilityLabel={label} autoCapitalize="none" autoCorrect={false} placeholderTextColor={look.muted} {...input} style={[s.input, { color: look.text }]} />
        {right}
      </View>
    </View>
  );
}

type FormProps = Props & {
  server: string;
  /** Нет — приложение открыто с самого сервера, адрес менять незачем. */
  setServer?: (raw: string) => boolean | Promise<boolean>;
  enter: (mode: "login" | "reg", form: Form) => Promise<void>;
  onApps: () => void;
  onLater?: () => void;
  /** Дополнительные поля регистрации. */
  extra?: React.ReactNode;
};

export function AccountForm({ lang, look, name, server, setServer, enter, onApps, onLater, extra }: FormProps) {
  const tr = (k: Key, ...a: (string | number)[]) => text(lang, k, ...a);
  const [mode, setMode] = useState<"reg" | "login">("reg");
  const [address, setAddress] = useState<string | null>(server || !setServer ? null : ""); // null — поле скрыто
  const [info, setInfo] = useState<Info | null>(null);
  const [nick, setNick] = useState("");
  const [pass, setPass] = useState("");
  const [open, setOpen] = useState(false);
  const [consent, setConsent] = useState("");
  const [pin, setPin] = useState<string | null>(null);        // null — код доступа не нужен
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const say = (e: unknown) => {
    const err = e instanceof AccountError ? e : new AccountError("net");
    const key = `e_${err.code}`;
    setError(key in TEXTS.ru ? tr(key as Key, err.wait || 30) : tr("e_net"));
  };
  useEffect(() => {
    let alive = true;
    setInfo(null);
    if (!server && setServer) return;
    if (blockedByBrowser(server, page())) return setError(tr("e_https"));
    serverInfo(server).then((i) => { if (alive) setInfo(i); }, (e) => { if (alive) say(e); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [server]);

  const saveAddress = async () => {
    setError("");
    if (!(await setServer?.(address ?? ""))) return setError(tr("e_server"));
    setAddress(null);
  };
  const go = (m: typeof mode) => {
    setMode(m);
    setPass("");
    setPin(null);
    setError("");
  };
  const submit = async () => {
    if (busy) return;
    setError("");
    if (blockedByBrowser(server, page())) return setError(tr("e_https"));
    setBusy(true);
    try {
      // Возраст спрашивает только сервер в интернете: без ответа /info отправлять рано.
      const now = info ?? (await serverInfo(server));
      setInfo(now);
      if (mode === "reg" && now.public && !consent) throw new AccountError("consent_required");
      await enter(mode, { nickname: nick, password: pass, consent, pin, device: `${name} · ${Platform.OS}` });
      setPass("");
    } catch (e) {
      if (e instanceof AccountError && e.code === "pin_needed") setPin("");
      else say(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Text style={{ color: look.text, fontSize: 15, lineHeight: 21 }}>{tr("about")} {tr("optional")}</Text>
      <Pressable accessibilityRole="button" onPress={onApps} style={s.link}>
        <Text style={{ color: look.accent, fontSize: 14, fontWeight: "700", textDecorationLine: "underline" }}>{tr("one_account")}</Text>
      </Pressable>
      {address !== null ? (
        <>
          <Field look={look} label={tr("server")} value={address} onChangeText={setAddress} placeholder="192.168.0.104:8000" keyboardType="url" onSubmitEditing={() => void saveAddress()} />
          <Text style={{ color: look.muted, fontSize: 13 }}>{tr("server_hint")}</Text>
          <Button main look={look} label={tr("server_set")} onPress={() => void saveAddress()} />
        </>
      ) : (
        <>
          <View style={s.tabs} accessibilityRole="tablist">
            {(["reg", "login"] as const).map((m) => (
              <Pressable key={m} accessibilityRole="tab" accessibilityState={{ selected: mode === m }} onPress={() => go(m)}
                style={[s.tab, { borderColor: look.accent, backgroundColor: mode === m ? look.accent : "transparent" }]}>
                <Text style={[s.btnText, { color: mode === m ? look.bg : look.accent }]}>{tr(m)}</Text>
              </Pressable>
            ))}
          </View>
          <Field look={look} label={tr("nick")} value={nick} onChangeText={setNick} maxLength={32} autoComplete="username" />
          <Field
            look={look} label={tr(mode === "reg" ? "pass_new" : "pass_login")} value={pass} onChangeText={setPass} maxLength={128} secureTextEntry={!open}
            autoComplete={mode === "reg" ? "new-password" : "current-password"} onSubmitEditing={() => void submit()}
            right={
              <Pressable accessibilityRole="button" accessibilityLabel={tr(open ? "hide" : "show")} hitSlop={8} onPress={() => setOpen(!open)} style={s.eye}>
                <Ionicons name={open ? "eye-off-outline" : "eye-outline"} size={21} color={look.muted} />
              </Pressable>
            }
          />
          {mode === "reg" && info?.public ? (
            <View accessibilityRole="radiogroup" accessibilityLabel={tr("consent")} style={{ gap: 4 }}>
              {(["self", "parent"] as const).map((c) => (
                <Pressable key={c} accessibilityRole="radio" accessibilityState={{ checked: consent === c }} onPress={() => setConsent(c)} style={s.radio}>
                  <Ionicons name={consent === c ? "radio-button-on" : "radio-button-off"} size={21} color={look.accent} />
                  <Text style={{ color: look.text, fontSize: 15, flex: 1 }}>{tr(`consent_${c}`)}</Text>
                </Pressable>
              ))}
            </View>
          ) : null}
          {mode === "reg" ? extra : null}
          {mode === "reg" && pin !== null ? (
            <>
              <Text accessibilityRole="alert" style={{ color: look.text, fontSize: 14 }}>{tr("pin_about", nick.trim())}</Text>
              <Field look={look} label={tr("pin")} value={pin} onChangeText={setPin} secureTextEntry maxLength={64} />
            </>
          ) : null}
        </>
      )}
      {error ? <Text accessibilityRole="alert" style={{ color: look.danger, fontSize: 14 }}>{error}</Text> : null}
      {address === null ? (
        <>
          <Button main look={look} busy={busy} label={tr(mode)} onPress={() => void submit()} />
          {setServer ? <Pressable accessibilityRole="button" onPress={() => { setError(""); setAddress(server); }} style={s.link}>
            <Text style={{ color: look.muted, fontSize: 13, textAlign: "center" }}>{server} · <Text style={{ textDecorationLine: "underline" }}>{tr("server_edit")}</Text></Text>
          </Pressable> : null}
        </>
      ) : null}
      {onLater ? <Button look={look} label={tr("later")} onPress={onLater} /> : null}
    </>
  );
}

const SITE = "https://github.com/Teslyar75/My_Stamina#readme";
const ALL = [["radio", "radio-outline"], ["player", "musical-notes-outline"], ["reader", "book-outline"], ["languages", "language-outline"], ["desktop", "desktop-outline"]] as const;

/** Весь набор: получивший одно приложение видит остальные и основную программу. */
export function AllApps({ app, lang, look }: Props) {
  return (
    <>
      <Text style={{ color: look.text, fontSize: 15, lineHeight: 21 }}>{text(lang, "apps_lead")}</Text>
      {ALL.map(([id, icon]) => {
        const mine = id === app;
        return (
          <View key={id} style={[s.app, { borderColor: mine ? look.accent : look.muted, backgroundColor: look.bg }]}>
            <Ionicons name={icon} size={28} color={look.accent} />
            <View style={{ flex: 1, minWidth: 0 }}>
              <Text style={{ color: look.text, fontSize: 16, fontWeight: "800" }}>{text(lang, `app_${id}`)}</Text>
              <Text style={{ color: look.muted, fontSize: 13, lineHeight: 18 }}>{text(lang, `app_${id}_d`)}</Text>
              {mine ? <Text style={{ color: look.accent, fontSize: 14, fontWeight: "700", marginTop: 6 }}>✓ {text(lang, "have")}</Text> : (
                <Pressable
                  accessibilityRole="link" accessibilityLabel={`${text(lang, id === "desktop" ? "more" : "install")}: ${text(lang, `app_${id}`)}`} style={s.get}
                  onPress={() => void Linking.openURL(id === "desktop" ? SITE : `${QR[id].url}&lang=${lang}`).catch(() => undefined)}
                >
                  <Text style={{ color: look.accent, fontSize: 15, fontWeight: "800" }}>{text(lang, id === "desktop" ? "more" : "install")} ›</Text>
                </Pressable>
              )}
            </View>
          </View>
        );
      })}
    </>
  );
}

/** Тёмные клетки одной строки, склеенные в полоски: так их вдвое меньше. */
export function runs(row: string, size: number): [from: number, length: number][] {
  const bits = BigInt("0x" + row).toString(2).padStart(size, "0");
  return [...bits.matchAll(/1+/g)].map((m) => [m.index, m[0].length]);
}

export function ShareApp({ app, name, lang, look }: Props) {
  const { url, size, rows } = QR[app];
  const [copied, setCopied] = useState(false);
  const cell = 7;
  const send = async () => {
    const nav = (globalThis as { navigator?: Navigator }).navigator;
    try {
      if (Platform.OS !== "web" || typeof nav?.share === "function") {
        await Share.share({ title: name, message: Platform.OS === "web" ? name : `${name}\n${url}`, url });
        return;
      }
      await nav?.clipboard.writeText(url);
      setCopied(true);
    } catch {
      /* передумали отправлять */
    }
  };
  return (
    <View style={{ alignItems: "center", gap: 14 }}>
      <Text style={[s.big, { color: look.text }]}>{name}</Text>
      {/* Белое поле в четыре клетки требует стандарт QR; полпикселя внахлёст — чтобы между строками не было швов. */}
      <View accessible accessibilityRole="image" accessibilityLabel={`QR ${url}`} style={{ backgroundColor: "#fff", padding: cell * 4, borderRadius: 12 }}>
        <View style={{ width: cell * size, height: cell * size }}>
          {rows.map((row, y) => runs(row, size).map(([x, n]) => (
            <View key={`${y}-${x}`} style={{ position: "absolute", left: x * cell, top: y * cell, width: n * cell, height: cell + 0.5, backgroundColor: "#000" }} />
          )))}
        </View>
      </View>
      <Text style={{ color: look.muted, fontSize: 14, lineHeight: 20, textAlign: "center" }}>{text(lang, "share_hint")}</Text>
      <Text accessibilityRole="link" selectable onPress={() => void Linking.openURL(url).catch(() => undefined)} style={{ color: look.accent, fontSize: 13, textAlign: "center" }}>{url}</Text>
      <View style={{ alignSelf: "stretch" }}><Button main look={look} label={text(lang, copied ? "copied" : "send")} onPress={() => void send()} /></View>
    </View>
  );
}

const s = StyleSheet.create({
  back: { flex: 1, backgroundColor: "rgba(0,0,0,0.65)", justifyContent: "flex-end", alignItems: "center" },
  card: { width: "100%", maxWidth: 520, maxHeight: "94%", borderTopLeftRadius: 22, borderTopRightRadius: 22, borderTopWidth: 1 },
  head: { flexDirection: "row", alignItems: "center", paddingHorizontal: 18, paddingTop: 14 },
  title: { flex: 1, fontSize: 20, fontWeight: "800" },
  x: { width: 44, height: 44, alignItems: "center", justifyContent: "center", marginRight: -10 },
  body: { padding: 18, paddingBottom: 34, gap: 12 },
  big: { fontSize: 18, fontWeight: "800" },
  tabs: { flexDirection: "row", gap: 8 },
  tab: { flex: 1, minHeight: 44, borderRadius: 12, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  field: { flexDirection: "row", alignItems: "center", minHeight: 48, borderRadius: 12, borderWidth: 1 },
  input: { flex: 1, minWidth: 0, minHeight: 46, paddingHorizontal: 14, fontSize: 16 },
  eye: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  radio: { flexDirection: "row", alignItems: "center", gap: 10, minHeight: 44 },
  app: { flexDirection: "row", gap: 12, padding: 14, borderRadius: 14, borderWidth: 1 },
  get: { minHeight: 40, justifyContent: "center", alignSelf: "flex-start" },
  btn: { minHeight: 48, borderRadius: 12, borderWidth: 1, alignItems: "center", justifyContent: "center", paddingHorizontal: 14 },
  btnText: { fontSize: 15, fontWeight: "800", textAlign: "center" },
  link: { minHeight: 44, justifyContent: "center" },
});
