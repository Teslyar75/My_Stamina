import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { albumsApi } from "../../src/api/endpoints";
import { AddToPlaylistModal } from "../../src/components/AddToPlaylistModal";
import { MiniPlayer } from "../../src/components/MiniPlayer";
import { TrackRow } from "../../src/components/TrackRow";
import { useAuthStore } from "../../src/store/useAuthStore";
import { useLibraryStore } from "../../src/store/useLibraryStore";
import { usePlayerStore } from "../../src/store/usePlayerStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { Album, Track } from "../../src/types/api";
import { extractApiError, getImageSource } from "../../src/utils/format";
import {
  COLORS,
  getSkinAccent,
  getThemedButtonStyle,
  getThemedButtonTextColor,
} from "../../src/utils/theme";

export default function AlbumDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();

  const user = useAuthStore((s) => s.user);
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const saved = useLibraryStore((s) => (id ? Boolean(s.savedAlbumIds[id]) : false));
  const toggleSaveAlbum = useLibraryStore((s) => s.toggleSaveAlbum);

  const [album, setAlbum] = useState<Album | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [playlistTrack, setPlaylistTrack] = useState<Track | null>(null);

  const accent = getSkinAccent(activeSkin);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    setError(null);
    albumsApi
      .get(id)
      .then((data) => setAlbum(data))
      .catch((err) => setError(extractApiError(err, "Не удалось загрузить альбом")))
      .finally(() => setLoading(false));
  }, [id]);

  const tracks = album?.tracks ?? [];
  const coverUri = getImageSource(album?.image_url, serverOrigin);

  return (
    <SafeAreaView style={styles.safe} edges={["top", "bottom"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} hitSlop={10} style={styles.backBtn}>
          <Ionicons name="arrow-back" size={22} color={COLORS.text} />
        </Pressable>
        <Text style={styles.topTitle} numberOfLines={1}>
          {album?.title || "Альбом"}
        </Text>
        <View style={{ width: 38 }} />
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={accent} />
        </View>
      ) : error || !album ? (
        <View style={styles.center}>
          <Text style={styles.error}>{error || "Альбом не найден"}</Text>
        </View>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <View style={styles.header}>
            {coverUri ? (
              <Image source={coverUri} style={styles.cover} />
            ) : (
              <View style={[styles.cover, styles.coverFallback]}>
                <Ionicons name="disc" size={54} color={COLORS.textMuted} />
              </View>
            )}
            <Text style={styles.title}>{album.title}</Text>
            <Text style={styles.artist}>
              {album.artist} • {album.release_year}
            </Text>

            <View style={styles.actions}>
              {tracks.length > 0 ? (
                <Pressable
                  onPress={() => void playTrack(tracks[0], tracks)}
                  style={[styles.playBtn, getThemedButtonStyle(activeSkin, "primary")]}
                >
                  <Ionicons
                    name="play"
                    size={18}
                    color={getThemedButtonTextColor(activeSkin, "primary")}
                  />
                  <Text
                    style={[
                      styles.playBtnText,
                      { color: getThemedButtonTextColor(activeSkin, "primary") },
                    ]}
                  >
                    Слушать
                  </Text>
                </Pressable>
              ) : null}

              {user ? (
                <Pressable
                  onPress={() => void toggleSaveAlbum(album)}
                  style={[styles.saveBtn, saved && { borderColor: accent }]}
                >
                  <Ionicons
                    name={saved ? "bookmark" : "bookmark-outline"}
                    size={18}
                    color={saved ? accent : COLORS.text}
                  />
                  <Text style={[styles.saveBtnText, saved && { color: accent }]}>
                    {saved ? "В библиотеке" : "Сохранить"}
                  </Text>
                </Pressable>
              ) : null}
            </View>
          </View>

          <View style={styles.listBox}>
            {tracks.length === 0 ? (
              <Text style={styles.emptyText}>В этом альбоме пока нет треков.</Text>
            ) : (
              tracks.map((track, idx) => (
                <TrackRow
                  key={track.id}
                  track={track}
                  queue={tracks}
                  index={idx}
                  onAddToPlaylist={(t) => setPlaylistTrack(t)}
                />
              ))
            )}
          </View>
        </ScrollView>
      )}

      <MiniPlayer />
      <AddToPlaylistModal
        track={playlistTrack}
        onClose={() => setPlaylistTrack(null)}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: COLORS.bg,
  },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 14,
    paddingVertical: 10,
    gap: 10,
  },
  backBtn: {
    width: 38,
    height: 38,
    borderRadius: 12,
    backgroundColor: COLORS.surface,
    alignItems: "center",
    justifyContent: "center",
  },
  topTitle: {
    flex: 1,
    color: COLORS.text,
    fontSize: 16,
    fontWeight: "700",
    textAlign: "center",
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  error: {
    color: COLORS.danger,
    fontSize: 14,
  },
  scroll: {
    paddingBottom: 24,
  },
  header: {
    alignItems: "center",
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: 20,
  },
  cover: {
    width: 196,
    height: 196,
    borderRadius: 16,
    backgroundColor: COLORS.surfaceElevated,
    marginBottom: 14,
  },
  coverFallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    color: COLORS.text,
    fontSize: 22,
    fontWeight: "800",
    textAlign: "center",
  },
  artist: {
    color: COLORS.textMuted,
    fontSize: 14,
    marginTop: 4,
  },
  actions: {
    flexDirection: "row",
    gap: 10,
    marginTop: 16,
  },
  playBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 22,
    paddingVertical: 11,
  },
  playBtnText: {
    fontSize: 15,
    fontWeight: "800",
  },
  saveBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 16,
    paddingVertical: 11,
    borderRadius: 12,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  saveBtnText: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "700",
  },
  listBox: {
    paddingHorizontal: 6,
  },
  emptyText: {
    color: COLORS.textMuted,
    textAlign: "center",
    paddingVertical: 24,
  },
});
