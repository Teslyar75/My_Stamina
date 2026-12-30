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
import { playlistsApi } from "../../src/api/endpoints";
import { MiniPlayer } from "../../src/components/MiniPlayer";
import { TrackRow } from "../../src/components/TrackRow";
import { useAuthStore } from "../../src/store/useAuthStore";
import { useLibraryStore } from "../../src/store/useLibraryStore";
import { usePlayerStore } from "../../src/store/usePlayerStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { Playlist, Track } from "../../src/types/api";
import { showAlert } from "../../src/utils/dialog";
import { extractApiError, getImageSource } from "../../src/utils/format";
import {
  COLORS,
  getSkinAccent,
  getThemedButtonStyle,
  getThemedButtonTextColor,
} from "../../src/utils/theme";

export default function PlaylistDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();

  const user = useAuthStore((s) => s.user);
  const standalone = useAuthStore((s) => s.appMode === "standalone");
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const deletePlaylistFromStore = useLibraryStore((s) => s.deletePlaylist);

  const [playlist, setPlaylist] = useState<Playlist | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const accent = getSkinAccent(activeSkin);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    setError(null);
    playlistsApi
      .get(id)
      .then((data) => setPlaylist(data))
      .catch((err) => setError(extractApiError(err, "Не удалось загрузить плейлист")))
      .finally(() => setLoading(false));
  }, [id]);

  const isOwner = Boolean(
    user && playlist && (playlist.owner_id === user.id || user.is_admin)
  );
  const tracks = playlist?.tracks ?? [];
  const coverUri = getImageSource(playlist?.image_url, serverOrigin);

  const handleRemoveTrack = (track: Track) => {
    if (!playlist) return;
    showAlert(
      "Убрать трек?",
      `Удалить «${track.title}» из плейлиста «${playlist.name}»?`,
      [
        { text: "Отмена", style: "cancel" },
        {
          text: "Удалить",
          style: "destructive",
          onPress: async () => {
            try {
              await playlistsApi.removeTrack(playlist.id, track.id);
              setPlaylist((prev) =>
                prev
                  ? {
                      ...prev,
                      tracks: (prev.tracks ?? []).filter((t) => t.id !== track.id),
                    }
                  : prev
              );
            } catch (err) {
              showAlert("Ошибка", extractApiError(err, "Не удалось убрать трек"));
            }
          },
        },
      ]
    );
  };

  const handleDeletePlaylist = () => {
    if (!playlist) return;
    showAlert(
      "Удалить плейлист?",
      `Плейлист «${playlist.name}» будет удалён безвозвратно.`,
      [
        { text: "Отмена", style: "cancel" },
        {
          text: "Удалить",
          style: "destructive",
          onPress: async () => {
            try {
              await deletePlaylistFromStore(playlist.id);
              router.back();
            } catch (err) {
              showAlert("Ошибка", extractApiError(err, "Не удалось удалить плейлист"));
            }
          },
        },
      ]
    );
  };

  return (
    <SafeAreaView style={styles.safe} edges={["top", "bottom"]}>
      <View style={styles.topBar}>
        <Pressable onPress={() => router.back()} hitSlop={10} style={styles.backBtn}>
          <Ionicons name="arrow-back" size={22} color={COLORS.text} />
        </Pressable>
        <Text style={styles.topTitle} numberOfLines={1}>
          {playlist?.name || "Плейлист"}
        </Text>
        {isOwner ? (
          <Pressable onPress={handleDeletePlaylist} hitSlop={10} style={styles.backBtn}>
            <Ionicons name="trash-outline" size={20} color={COLORS.danger} />
          </Pressable>
        ) : (
          <View style={{ width: 38 }} />
        )}
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={accent} />
        </View>
      ) : error || !playlist ? (
        <View style={styles.center}>
          <Text style={styles.error}>{error || "Плейлист не найден"}</Text>
        </View>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <View style={styles.header}>
            {coverUri ? (
              <Image source={coverUri} style={styles.cover} />
            ) : (
              <View style={[styles.cover, styles.coverFallback]}>
                <Ionicons name="list" size={54} color={accent} />
              </View>
            )}
            <Text style={styles.title}>{playlist.name}</Text>
            {playlist.description ? (
              <Text style={styles.desc}>{playlist.description}</Text>
            ) : null}
            <Text style={styles.meta}>
              Треков: {tracks.length}{standalone ? "" : playlist.is_public ? " • Публичный" : " • Личный"}
            </Text>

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
                  Воспроизвести
                </Text>
              </Pressable>
            ) : null}
          </View>

          <View style={styles.listBox}>
            {tracks.length === 0 ? (
              <Text style={styles.emptyText}>
                В плейлисте пока нет треков. Добавляйте их кнопкой «+» на главной или в поиске.
              </Text>
            ) : (
              tracks.map((track, idx) => (
                <TrackRow
                  key={track.id}
                  track={track}
                  queue={tracks}
                  index={idx}
                  onRemove={isOwner ? handleRemoveTrack : undefined}
                />
              ))
            )}
          </View>
        </ScrollView>
      )}

      <MiniPlayer />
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
    width: 180,
    height: 180,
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
  desc: {
    color: COLORS.textMuted,
    fontSize: 14,
    textAlign: "center",
    marginTop: 4,
  },
  meta: {
    color: COLORS.textDim,
    fontSize: 12,
    marginTop: 6,
  },
  playBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 22,
    paddingVertical: 11,
    marginTop: 16,
  },
  playBtnText: {
    fontSize: 15,
    fontWeight: "800",
  },
  listBox: {
    paddingHorizontal: 6,
  },
  emptyText: {
    color: COLORS.textMuted,
    textAlign: "center",
    paddingHorizontal: 24,
    paddingVertical: 24,
    fontSize: 14,
  },
});
