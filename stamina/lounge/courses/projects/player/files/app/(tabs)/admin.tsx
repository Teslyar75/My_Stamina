import React, { useCallback, useEffect, useMemo, useState } from "react";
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
import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { getServerOrigin } from "../../src/api/client";
import {
  adminApi,
  albumsApi,
  jamendoApi,
  songsApi,
  type AlbumPayload,
  type TrackPayload,
} from "../../src/api/endpoints";
import { useAuthStore } from "../../src/store/useAuthStore";
import { usePlayerStore } from "../../src/store/usePlayerStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { Album, JamendoTrack, Track } from "../../src/types/api";
import { isWebFile } from "../../src/utils/webFiles";
import { showAlert } from "../../src/utils/dialog";
import { extractApiError, formatDuration, getImageSource } from "../../src/utils/format";
import { COLORS, getSkinAccent } from "../../src/utils/theme";

/** Адрес своего файла в памяти браузера человеку ничего не говорит. */
const shownUrl = (url: string) => (isWebFile(url) ? "Файл загружен" : url);

type AdminTab = "tracks" | "albums" | "jamendo";

function Cover({ url, icon }: { url?: string | null; icon: React.ComponentProps<typeof Ionicons>["name"] }) {
  const resolved = getImageSource(url, getServerOrigin());
  if (resolved) {
    return <Image source={resolved} style={styles.cover} />;
  }
  return (
    <View style={[styles.cover, styles.coverPlaceholder]}>
      <Ionicons name={icon} size={20} color={COLORS.textMuted} />
    </View>
  );
}

export default function AdminScreen() {
  const insets = useSafeAreaInsets();
  const user = useAuthStore((s) => s.user);
  const own = useAuthStore((s) => s.appMode === "standalone");
  const isAdmin = Boolean(user?.is_admin);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const accent = getSkinAccent(activeSkin);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const playJamendoTrack = usePlayerStore((s) => s.playJamendoTrack);

  const [tab, setTab] = useState<AdminTab>("tracks");
  const [tracks, setTracks] = useState<Track[]>([]);
  const [albums, setAlbums] = useState<Album[]>([]);
  const [loading, setLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [uploading, setUploading] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // Track form
  const [trackFormOpen, setTrackFormOpen] = useState(false);
  const [editingTrackId, setEditingTrackId] = useState<string | null>(null);
  const [tTitle, setTTitle] = useState("");
  const [tArtist, setTArtist] = useState("");
  const [tAlbumId, setTAlbumId] = useState<string | null>(null);
  const [tGenre, setTGenre] = useState("Electronic");
  const [tDuration, setTDuration] = useState("180");
  const [tFileUrl, setTFileUrl] = useState("");
  const [tImageUrl, setTImageUrl] = useState("");
  const [trackFilter, setTrackFilter] = useState("");

  // Album form
  const [albumFormOpen, setAlbumFormOpen] = useState(false);
  const [editingAlbumId, setEditingAlbumId] = useState<string | null>(null);
  const [aTitle, setATitle] = useState("");
  const [aArtist, setAArtist] = useState("");
  const [aYear, setAYear] = useState(String(new Date().getFullYear()));
  const [aImageUrl, setAImageUrl] = useState("");
  const [albumFilter, setAlbumFilter] = useState("");

  // Jamendo
  const [jQuery, setJQuery] = useState("");
  const [jTags, setJTags] = useState("");
  const [jResults, setJResults] = useState<JamendoTrack[]>([]);
  const [jLoading, setJLoading] = useState(false);
  const [jSearched, setJSearched] = useState(false);
  const [importingId, setImportingId] = useState<string | null>(null);
  const [importedIds, setImportedIds] = useState<Record<string, boolean>>({});

  const notify = (ok: string | null, err: string | null = null) => {
    setStatusMsg(ok);
    setErrorMsg(err);
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const all: Track[] = [];
      for (let offset = 0; offset < 5000; offset += 200) {
        const page = await songsApi.list({ limit: 200, offset });
        all.push(...page);
        if (page.length < 200) break;
      }
      setTracks(all);
    } catch {
      // keep previous list
    }
    try {
      setAlbums(await albumsApi.list());
    } catch {
      // keep previous list
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    if (isAdmin) void loadData();
  }, [isAdmin, loadData]);

  const filteredTracks = useMemo(() => {
    const q = trackFilter.trim().toLowerCase();
    if (!q) return tracks;
    return tracks.filter(
      (t) =>
        t.title.toLowerCase().includes(q) ||
        t.artist.toLowerCase().includes(q) ||
        (t.genre || "").toLowerCase().includes(q)
    );
  }, [tracks, trackFilter]);

  const filteredAlbums = useMemo(() => {
    const q = albumFilter.trim().toLowerCase();
    if (!q) return albums;
    return albums.filter(
      (a) => a.title.toLowerCase().includes(q) || a.artist.toLowerCase().includes(q)
    );
  }, [albums, albumFilter]);

  const albumTitle = (id: string | null) => {
    if (!id) return "";
    const a = albums.find((x) => x.id === id);
    return a ? a.title : "";
  };

  const pickImage = async (): Promise<{ uri: string; name: string; type: string } | null> => {
    // Android 13+ uses the system Photo Picker, which needs no media permission;
    // requesting one can wrongly report "denied" and block the picker.
    if (Platform.OS !== "android") {
      const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!perm.granted) {
        notify(null, "Нужен доступ к галерее, чтобы выбрать изображение.");
        return null;
      }
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      allowsEditing: true,
      aspect: [1, 1],
      quality: 0.9,
    });
    if (result.canceled || !result.assets[0]) return null;
    const asset = result.assets[0];
    return {
      uri: asset.uri,
      name: asset.fileName || "cover.jpg",
      type: asset.mimeType || "image/jpeg",
    };
  };

  const uploadImage = async (target: "track" | "album") => {
    const file = await pickImage();
    if (!file) return;
    setUploading(target === "track" ? "trackImage" : "albumImage");
    notify(null, null);
    try {
      const res = await adminApi.upload("image", file);
      if (target === "track") setTImageUrl(res.url);
      else setAImageUrl(res.url);
      notify("Обложка загружена.");
    } catch (err) {
      notify(null, extractApiError(err, "Ошибка загрузки изображения."));
    } finally {
      setUploading(null);
    }
  };

  const uploadAudio = async () => {
    const result = await DocumentPicker.getDocumentAsync({
      type: "audio/*",
      copyToCacheDirectory: true,
      multiple: false,
    });
    if (result.canceled || !result.assets?.[0]) return;
    const asset = result.assets[0];
    setUploading("audio");
    notify(null, null);
    try {
      const res = await adminApi.upload("audio", {
        uri: asset.uri,
        name: asset.name || "track.mp3",
        type: asset.mimeType || "audio/mpeg",
      });
      setTFileUrl(res.url);
      notify("Аудиофайл загружен.");
    } catch (err) {
      notify(null, extractApiError(err, "Ошибка загрузки аудио."));
    } finally {
      setUploading(null);
    }
  };

  const resetTrackForm = () => {
    setEditingTrackId(null);
    setTTitle("");
    setTArtist("");
    setTAlbumId(null);
    setTGenre("Electronic");
    setTDuration("180");
    setTFileUrl("");
    setTImageUrl("");
  };

  const startEditTrack = (t: Track) => {
    setEditingTrackId(t.id);
    setTTitle(t.title);
    setTArtist(t.artist);
    setTAlbumId(t.album_id);
    setTGenre(t.genre || "");
    setTDuration(String(t.duration || 0));
    setTFileUrl(t.file_url || "");
    setTImageUrl(t.image_url || "");
    setTrackFormOpen(true);
    notify(null, null);
  };

  const submitTrack = async () => {
    if (!tTitle.trim() || !tArtist.trim()) {
      notify(null, "Укажите название и исполнителя.");
      return;
    }
    if (!tFileUrl.trim()) {
      notify(null, "Укажите ссылку на аудио или загрузите аудиофайл.");
      return;
    }
    const payload: TrackPayload = {
      title: tTitle.trim(),
      artist: tArtist.trim(),
      album_id: tAlbumId || null,
      genre: tGenre.trim() || "Other",
      duration: Math.max(0, Math.round(Number(tDuration) || 0)),
      file_url: tFileUrl.trim(),
      image_url: tImageUrl.trim(),
    };
    setSaving(true);
    notify(null, null);
    try {
      if (editingTrackId) {
        await adminApi.updateTrack(editingTrackId, payload);
        notify("Трек обновлён.");
      } else {
        await adminApi.createTrack(payload);
        notify("Трек создан.");
      }
      resetTrackForm();
      setTrackFormOpen(false);
      await loadData();
    } catch (err) {
      notify(null, extractApiError(err, "Не удалось сохранить трек."));
    } finally {
      setSaving(false);
    }
  };

  const confirmDeleteTrack = (t: Track) => {
    showAlert("Удалить трек?", `«${t.title}» — ${t.artist}`, [
      { text: "Отмена", style: "cancel" },
      {
        text: "Удалить",
        style: "destructive",
        onPress: async () => {
          try {
            await adminApi.deleteTrack(t.id);
            setTracks((prev) => prev.filter((x) => x.id !== t.id));
            if (editingTrackId === t.id) {
              resetTrackForm();
              setTrackFormOpen(false);
            }
            notify("Трек удалён.");
          } catch (err) {
            notify(null, extractApiError(err, "Не удалось удалить трек."));
          }
        },
      },
    ]);
  };

  const resetAlbumForm = () => {
    setEditingAlbumId(null);
    setATitle("");
    setAArtist("");
    setAYear(String(new Date().getFullYear()));
    setAImageUrl("");
  };

  const startEditAlbum = (a: Album) => {
    setEditingAlbumId(a.id);
    setATitle(a.title);
    setAArtist(a.artist);
    setAYear(String(a.release_year || new Date().getFullYear()));
    setAImageUrl(a.image_url || "");
    setAlbumFormOpen(true);
    notify(null, null);
  };

  const submitAlbum = async () => {
    if (!aTitle.trim() || !aArtist.trim()) {
      notify(null, "Укажите название альбома и исполнителя.");
      return;
    }
    const payload: AlbumPayload = {
      title: aTitle.trim(),
      artist: aArtist.trim(),
      release_year: Number(aYear) || new Date().getFullYear(),
      image_url: aImageUrl.trim(),
    };
    setSaving(true);
    notify(null, null);
    try {
      if (editingAlbumId) {
        await adminApi.updateAlbum(editingAlbumId, payload);
        notify("Альбом обновлён.");
      } else {
        await adminApi.createAlbum(payload);
        notify("Альбом создан.");
      }
      resetAlbumForm();
      setAlbumFormOpen(false);
      await loadData();
    } catch (err) {
      notify(null, extractApiError(err, "Не удалось сохранить альбом."));
    } finally {
      setSaving(false);
    }
  };

  const confirmDeleteAlbum = (a: Album) => {
    showAlert("Удалить альбом?", `«${a.title}» — ${a.artist}`, [
      { text: "Отмена", style: "cancel" },
      {
        text: "Удалить",
        style: "destructive",
        onPress: async () => {
          try {
            await adminApi.deleteAlbum(a.id);
            setAlbums((prev) => prev.filter((x) => x.id !== a.id));
            if (editingAlbumId === a.id) {
              resetAlbumForm();
              setAlbumFormOpen(false);
            }
            notify("Альбом удалён.");
          } catch (err) {
            notify(null, extractApiError(err, "Не удалось удалить альбом."));
          }
        },
      },
    ]);
  };

  const searchJamendo = async () => {
    setJLoading(true);
    notify(null, null);
    try {
      const items = await jamendoApi.search({
        q: jQuery.trim() || undefined,
        tags: jTags.trim() || undefined,
        limit: 20,
      });
      setJResults(items || []);
      setJSearched(true);
    } catch (err) {
      notify(null, extractApiError(err, "Ошибка поиска Jamendo."));
    } finally {
      setJLoading(false);
    }
  };

  const importJamendo = async (jt: JamendoTrack) => {
    setImportingId(jt.id);
    notify(null, null);
    try {
      await jamendoApi.importTrack({
        jamendo_id: jt.id,
        title: jt.name,
        artist: jt.artist_name,
        duration: jt.duration,
        audio_url: jt.audio,
        image_url: jt.image,
        genre: jt.genre || "Jamendo",
        album_name: jt.album_name,
      });
      setImportedIds((prev) => ({ ...prev, [jt.id]: true }));
      notify(`Импортирован трек «${jt.name}».`);
      await loadData();
    } catch (err) {
      notify(null, extractApiError(err, "Не удалось импортировать трек."));
    } finally {
      setImportingId(null);
    }
  };

  if (!isAdmin) {
    return (
      <View style={[styles.container, styles.center, { paddingTop: insets.top }]}>
        <Ionicons name="shield-outline" size={44} color="#f59e0b" />
        <Text style={styles.deniedTitle}>Доступ только для администраторов</Text>
        <Text style={styles.deniedText}>
          Ваш email должен быть указан в переменной ADMIN_EMAILS на сервере.
        </Text>
      </View>
    );
  }

  const inputProps = {
    placeholderTextColor: COLORS.textDim,
    style: styles.input,
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView
        contentContainerStyle={[styles.content, { paddingTop: insets.top + 12 }]}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.headerRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.title}>{own ? "Мои треки" : "Админ-панель"}</Text>
            <Text style={styles.subtitle}>
              Треки, альбомы, загрузка медиа и импорт из Jamendo.
            </Text>
          </View>
          <Pressable onPress={() => void loadData()} style={styles.iconBtn} hitSlop={8}>
            {loading ? (
              <ActivityIndicator color={accent} size="small" />
            ) : (
              <Ionicons name="refresh" size={20} color={COLORS.text} />
            )}
          </Pressable>
        </View>

        {statusMsg ? (
          <View style={[styles.banner, styles.bannerOk]}>
            <Text style={styles.bannerOkText}>{statusMsg}</Text>
          </View>
        ) : null}
        {errorMsg ? (
          <View style={[styles.banner, styles.bannerErr]}>
            <Text style={styles.bannerErrText}>{errorMsg}</Text>
          </View>
        ) : null}

        <View style={styles.segment}>
          {(
            [
              { id: "tracks", label: `Треки (${tracks.length})` },
              { id: "albums", label: `Альбомы (${albums.length})` },
              { id: "jamendo", label: "Jamendo" },
            ] as { id: AdminTab; label: string }[]
          ).map((s) => {
            const active = tab === s.id;
            return (
              <Pressable
                key={s.id}
                onPress={() => setTab(s.id)}
                style={[styles.segmentItem, active && { backgroundColor: accent }]}
              >
                <Text style={[styles.segmentText, active && styles.segmentTextActive]}>
                  {s.label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {tab === "tracks" && (
          <View style={styles.section}>
            {!trackFormOpen ? (
              <Pressable
                style={[styles.primaryBtn, { backgroundColor: accent }]}
                onPress={() => {
                  resetTrackForm();
                  setTrackFormOpen(true);
                  notify(null, null);
                }}
              >
                <Ionicons name="add" size={18} color="#000" />
                <Text style={styles.primaryBtnText}>Добавить трек</Text>
              </Pressable>
            ) : (
              <View style={styles.card}>
                <Text style={styles.cardTitle}>
                  {editingTrackId ? "Редактировать трек" : "Добавить трек"}
                </Text>
                <TextInput {...inputProps} value={tTitle} onChangeText={setTTitle} placeholder="Название трека" />
                <TextInput {...inputProps} value={tArtist} onChangeText={setTArtist} placeholder="Исполнитель" />
                <View style={styles.row}>
                  <TextInput
                    {...inputProps}
                    style={[styles.input, { flex: 1 }]}
                    value={tGenre}
                    onChangeText={setTGenre}
                    placeholder="Жанр"
                  />
                  <TextInput
                    {...inputProps}
                    style={[styles.input, { flex: 1 }]}
                    value={tDuration}
                    onChangeText={setTDuration}
                    keyboardType="number-pad"
                    placeholder="Длительность (сек)"
                  />
                </View>

                <Text style={styles.label}>Альбом</Text>
                <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
                  <Pressable
                    onPress={() => setTAlbumId(null)}
                    style={[styles.chip, !tAlbumId && { borderColor: accent, backgroundColor: "rgba(255,255,255,0.08)" }]}
                  >
                    <Text style={styles.chipText}>Без альбома</Text>
                  </Pressable>
                  {albums.map((a) => (
                    <Pressable
                      key={a.id}
                      onPress={() => setTAlbumId(a.id)}
                      style={[styles.chip, tAlbumId === a.id && { borderColor: accent, backgroundColor: "rgba(255,255,255,0.08)" }]}
                    >
                      <Text style={styles.chipText} numberOfLines={1}>
                        {a.title} — {a.artist}
                      </Text>
                    </Pressable>
                  ))}
                </ScrollView>

                <Text style={styles.label}>Аудио</Text>
                <TextInput
                  {...inputProps}
                  value={shownUrl(tFileUrl)}
                  onChangeText={(v) => setTFileUrl(v.startsWith("Файл загруже") ? "" : v)}
                  placeholder="Ссылка на аудио (/media/... или https://...)"
                  autoCapitalize="none"
                  autoCorrect={false}
                />
                <Pressable
                  style={styles.secondaryBtn}
                  onPress={() => void uploadAudio()}
                  disabled={uploading !== null}
                >
                  {uploading === "audio" ? (
                    <ActivityIndicator size="small" color={COLORS.text} />
                  ) : (
                    <Ionicons name="cloud-upload-outline" size={18} color={COLORS.text} />
                  )}
                  <Text style={styles.secondaryBtnText}>Загрузить аудиофайл</Text>
                </Pressable>

                <Text style={styles.label}>Обложка</Text>
                <View style={styles.row}>
                  <Cover url={tImageUrl} icon="image-outline" />
                  <TextInput
                    {...inputProps}
                    style={[styles.input, { flex: 1 }]}
                    value={shownUrl(tImageUrl)}
                    onChangeText={(v) => setTImageUrl(v.startsWith("Файл загруже") ? "" : v)}
                    placeholder="Ссылка на обложку"
                    autoCapitalize="none"
                    autoCorrect={false}
                  />
                </View>
                <Pressable
                  style={styles.secondaryBtn}
                  onPress={() => void uploadImage("track")}
                  disabled={uploading !== null}
                >
                  {uploading === "trackImage" ? (
                    <ActivityIndicator size="small" color={COLORS.text} />
                  ) : (
                    <Ionicons name="image-outline" size={18} color={COLORS.text} />
                  )}
                  <Text style={styles.secondaryBtnText}>Выбрать обложку из галереи</Text>
                </Pressable>

                <View style={styles.row}>
                  <Pressable
                    style={[styles.primaryBtn, { backgroundColor: accent, flex: 1 }]}
                    onPress={() => void submitTrack()}
                    disabled={saving || uploading !== null}
                  >
                    {saving ? (
                      <ActivityIndicator size="small" color="#000" />
                    ) : (
                      <Text style={styles.primaryBtnText}>
                        {editingTrackId ? "Сохранить" : "Создать"}
                      </Text>
                    )}
                  </Pressable>
                  <Pressable
                    style={[styles.secondaryBtn, { flex: 1 }]}
                    onPress={() => {
                      resetTrackForm();
                      setTrackFormOpen(false);
                    }}
                  >
                    <Text style={styles.secondaryBtnText}>Отмена</Text>
                  </Pressable>
                </View>
              </View>
            )}

            <TextInput
              {...inputProps}
              value={trackFilter}
              onChangeText={setTrackFilter}
              placeholder="Поиск по трекам, исполнителям, жанрам"
            />

            {filteredTracks.length === 0 && !loading ? (
              <Text style={styles.empty}>Треки не найдены.</Text>
            ) : null}

            {filteredTracks.map((t) => (
              <View key={t.id} style={styles.listItem}>
                <Pressable onPress={() => void playTrack(t, filteredTracks)} style={styles.listMain}>
                  <Cover url={t.image_url} icon="musical-notes-outline" />
                  <View style={{ flex: 1 }}>
                    <Text style={styles.itemTitle} numberOfLines={1}>
                      {t.title}
                    </Text>
                    <Text style={styles.itemSub} numberOfLines={1}>
                      {t.artist} • {t.genre || "—"} • {formatDuration(t.duration)}
                      {albumTitle(t.album_id) ? ` • ${albumTitle(t.album_id)}` : ""}
                    </Text>
                  </View>
                </Pressable>
                <Pressable onPress={() => startEditTrack(t)} style={styles.iconBtn} hitSlop={6}>
                  <Ionicons name="pencil" size={18} color={COLORS.text} />
                </Pressable>
                <Pressable onPress={() => confirmDeleteTrack(t)} style={styles.iconBtn} hitSlop={6}>
                  <Ionicons name="trash-outline" size={18} color={COLORS.danger} />
                </Pressable>
              </View>
            ))}
          </View>
        )}

        {tab === "albums" && (
          <View style={styles.section}>
            {!albumFormOpen ? (
              <Pressable
                style={[styles.primaryBtn, { backgroundColor: accent }]}
                onPress={() => {
                  resetAlbumForm();
                  setAlbumFormOpen(true);
                  notify(null, null);
                }}
              >
                <Ionicons name="add" size={18} color="#000" />
                <Text style={styles.primaryBtnText}>Добавить альбом</Text>
              </Pressable>
            ) : (
              <View style={styles.card}>
                <Text style={styles.cardTitle}>
                  {editingAlbumId ? "Редактировать альбом" : "Добавить альбом"}
                </Text>
                <TextInput {...inputProps} value={aTitle} onChangeText={setATitle} placeholder="Название альбома" />
                <TextInput {...inputProps} value={aArtist} onChangeText={setAArtist} placeholder="Исполнитель" />
                <TextInput
                  {...inputProps}
                  value={aYear}
                  onChangeText={setAYear}
                  keyboardType="number-pad"
                  placeholder="Год выпуска"
                />
                <Text style={styles.label}>Обложка</Text>
                <View style={styles.row}>
                  <Cover url={aImageUrl} icon="disc-outline" />
                  <TextInput
                    {...inputProps}
                    style={[styles.input, { flex: 1 }]}
                    value={shownUrl(aImageUrl)}
                    onChangeText={(v) => setAImageUrl(v.startsWith("Файл загруже") ? "" : v)}
                    placeholder="Ссылка на обложку"
                    autoCapitalize="none"
                    autoCorrect={false}
                  />
                </View>
                <Pressable
                  style={styles.secondaryBtn}
                  onPress={() => void uploadImage("album")}
                  disabled={uploading !== null}
                >
                  {uploading === "albumImage" ? (
                    <ActivityIndicator size="small" color={COLORS.text} />
                  ) : (
                    <Ionicons name="image-outline" size={18} color={COLORS.text} />
                  )}
                  <Text style={styles.secondaryBtnText}>Выбрать обложку из галереи</Text>
                </Pressable>
                <View style={styles.row}>
                  <Pressable
                    style={[styles.primaryBtn, { backgroundColor: accent, flex: 1 }]}
                    onPress={() => void submitAlbum()}
                    disabled={saving || uploading !== null}
                  >
                    {saving ? (
                      <ActivityIndicator size="small" color="#000" />
                    ) : (
                      <Text style={styles.primaryBtnText}>
                        {editingAlbumId ? "Сохранить" : "Создать"}
                      </Text>
                    )}
                  </Pressable>
                  <Pressable
                    style={[styles.secondaryBtn, { flex: 1 }]}
                    onPress={() => {
                      resetAlbumForm();
                      setAlbumFormOpen(false);
                    }}
                  >
                    <Text style={styles.secondaryBtnText}>Отмена</Text>
                  </Pressable>
                </View>
              </View>
            )}

            <TextInput
              {...inputProps}
              value={albumFilter}
              onChangeText={setAlbumFilter}
              placeholder="Поиск по альбомам"
            />

            {filteredAlbums.length === 0 && !loading ? (
              <Text style={styles.empty}>Альбомы не найдены.</Text>
            ) : null}

            {filteredAlbums.map((a) => (
              <View key={a.id} style={styles.listItem}>
                <View style={styles.listMain}>
                  <Cover url={a.image_url} icon="disc-outline" />
                  <View style={{ flex: 1 }}>
                    <Text style={styles.itemTitle} numberOfLines={1}>
                      {a.title}
                    </Text>
                    <Text style={styles.itemSub} numberOfLines={1}>
                      {a.artist} • {a.release_year || "—"}
                    </Text>
                  </View>
                </View>
                <Pressable onPress={() => startEditAlbum(a)} style={styles.iconBtn} hitSlop={6}>
                  <Ionicons name="pencil" size={18} color={COLORS.text} />
                </Pressable>
                <Pressable onPress={() => confirmDeleteAlbum(a)} style={styles.iconBtn} hitSlop={6}>
                  <Ionicons name="trash-outline" size={18} color={COLORS.danger} />
                </Pressable>
              </View>
            ))}
          </View>
        )}

        {tab === "jamendo" && (
          <View style={styles.section}>
            <View style={styles.card}>
              <Text style={styles.cardTitle}>Импорт из Jamendo</Text>
              <TextInput
                {...inputProps}
                value={jQuery}
                onChangeText={setJQuery}
                placeholder="Поиск: название или исполнитель"
                returnKeyType="search"
                onSubmitEditing={() => void searchJamendo()}
              />
              <TextInput
                {...inputProps}
                value={jTags}
                onChangeText={setJTags}
                placeholder="Теги (например: rock, jazz)"
                autoCapitalize="none"
                returnKeyType="search"
                onSubmitEditing={() => void searchJamendo()}
              />
              <Pressable
                style={[styles.primaryBtn, { backgroundColor: accent }]}
                onPress={() => void searchJamendo()}
                disabled={jLoading}
              >
                {jLoading ? (
                  <ActivityIndicator size="small" color="#000" />
                ) : (
                  <>
                    <Ionicons name="search" size={18} color="#000" />
                    <Text style={styles.primaryBtnText}>Найти в Jamendo</Text>
                  </>
                )}
              </Pressable>
            </View>

            {jSearched && jResults.length === 0 && !jLoading ? (
              <Text style={styles.empty}>Ничего не найдено.</Text>
            ) : null}

            {jResults.map((jt) => {
              const imported = importedIds[jt.id];
              return (
                <View key={jt.id} style={styles.listItem}>
                  <Pressable onPress={() => void playJamendoTrack(jt, jResults)} style={styles.listMain}>
                    <Cover url={jt.image} icon="musical-notes-outline" />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.itemTitle} numberOfLines={1}>
                        {jt.name}
                      </Text>
                      <Text style={styles.itemSub} numberOfLines={1}>
                        {jt.artist_name} • {formatDuration(jt.duration)}
                      </Text>
                    </View>
                  </Pressable>
                  <Pressable
                    onPress={() => void importJamendo(jt)}
                    disabled={importingId !== null || imported}
                    style={[styles.importBtn, imported && { opacity: 0.6 }]}
                  >
                    {importingId === jt.id ? (
                      <ActivityIndicator size="small" color={COLORS.text} />
                    ) : (
                      <>
                        <Ionicons
                          name={imported ? "checkmark" : "download-outline"}
                          size={16}
                          color={COLORS.text}
                        />
                        <Text style={styles.importText}>{imported ? "Готово" : "Импорт"}</Text>
                      </>
                    )}
                  </Pressable>
                </View>
              );
            })}
          </View>
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.bg },
  center: { alignItems: "center", justifyContent: "center", padding: 24, gap: 10 },
  content: { paddingHorizontal: 16, paddingBottom: 40, gap: 12 },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  title: { color: COLORS.text, fontSize: 26, fontWeight: "800" },
  subtitle: { color: COLORS.textMuted, fontSize: 13, marginTop: 2 },
  deniedTitle: { color: COLORS.text, fontSize: 18, fontWeight: "700", textAlign: "center" },
  deniedText: { color: COLORS.textMuted, fontSize: 13, textAlign: "center" },
  banner: { borderRadius: 12, paddingHorizontal: 12, paddingVertical: 10, borderWidth: 1 },
  bannerOk: { backgroundColor: "rgba(34,197,94,0.12)", borderColor: "rgba(34,197,94,0.35)" },
  bannerOkText: { color: "#86efac", fontSize: 13 },
  bannerErr: { backgroundColor: "rgba(239,68,68,0.12)", borderColor: "rgba(239,68,68,0.35)" },
  bannerErrText: { color: "#fca5a5", fontSize: 13 },
  segment: {
    flexDirection: "row",
    backgroundColor: COLORS.surface,
    borderRadius: 14,
    padding: 4,
    gap: 4,
  },
  segmentItem: { flex: 1, alignItems: "center", paddingVertical: 9, borderRadius: 10 },
  segmentText: { color: COLORS.textMuted, fontSize: 13, fontWeight: "600" },
  segmentTextActive: { color: "#000" },
  section: { gap: 10 },
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: COLORS.border,
    padding: 14,
    gap: 10,
  },
  cardTitle: { color: COLORS.text, fontSize: 16, fontWeight: "700" },
  label: { color: COLORS.textMuted, fontSize: 12, fontWeight: "600", marginTop: 2 },
  input: {
    backgroundColor: COLORS.surfaceElevated,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
    color: COLORS.text,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    minWidth: 0, // в браузере у поля своя ширина, и ряд вылезал за край
  },
  row: { flexDirection: "row", alignItems: "center", gap: 8 },
  chips: { gap: 8, paddingVertical: 2 },
  chip: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 7,
    maxWidth: 220,
  },
  chipText: { color: COLORS.text, fontSize: 12 },
  primaryBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 14,
  },
  primaryBtnText: { color: "#000", fontWeight: "700", fontSize: 14 },
  secondaryBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    borderRadius: 12,
    paddingVertical: 11,
    paddingHorizontal: 14,
    backgroundColor: "rgba(255,255,255,0.08)",
  },
  secondaryBtnText: { color: COLORS.text, fontWeight: "600", fontSize: 13 },
  listItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    backgroundColor: COLORS.surface,
    borderRadius: 14,
    padding: 8,
  },
  listMain: { flex: 1, flexDirection: "row", alignItems: "center", gap: 10 },
  cover: { width: 46, height: 46, borderRadius: 8, backgroundColor: COLORS.surfaceElevated },
  coverPlaceholder: { alignItems: "center", justifyContent: "center" },
  itemTitle: { color: COLORS.text, fontSize: 14, fontWeight: "600" },
  itemSub: { color: COLORS.textMuted, fontSize: 12, marginTop: 2 },
  iconBtn: {
    width: 36,
    height: 36,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(255,255,255,0.05)",
  },
  importBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    borderRadius: 10,
    paddingHorizontal: 10,
    paddingVertical: 8,
    backgroundColor: "rgba(255,255,255,0.08)",
    minWidth: 84,
    justifyContent: "center",
  },
  importText: { color: COLORS.text, fontSize: 12, fontWeight: "600" },
  empty: { color: COLORS.textMuted, textAlign: "center", paddingVertical: 16 },
});
