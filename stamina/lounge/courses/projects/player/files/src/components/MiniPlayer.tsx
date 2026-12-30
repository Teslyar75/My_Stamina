import React from "react";
import {
  ActivityIndicator,
  Image,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { useAuthStore } from "../store/useAuthStore";
import { usePlayerStore } from "../store/usePlayerStore";
import { useSkinStore } from "../store/useSkinStore";
import { getImageSource } from "../utils/format";
import { COLORS, getSkinAccent } from "../utils/theme";

export function MiniPlayer() {
  const router = useRouter();
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const currentTrack = usePlayerStore((s) => s.currentTrack);
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const isLoading = usePlayerStore((s) => s.isLoading);
  const positionMillis = usePlayerStore((s) => s.positionMillis);
  const durationMillis = usePlayerStore((s) => s.durationMillis);
  const togglePlayPause = usePlayerStore((s) => s.togglePlayPause);
  const next = usePlayerStore((s) => s.next);
  const error = usePlayerStore((s) => s.error);

  if (!currentTrack) return null;

  const accent = getSkinAccent(activeSkin);
  const coverUri = getImageSource(currentTrack.image_url, serverOrigin);
  const progress =
    durationMillis > 0 ? Math.min(1, positionMillis / durationMillis) : 0;

  return (
    <Pressable
      onPress={() => router.push("/player")}
      style={styles.wrapper}
    >
      <View style={styles.progressTrack}>
        <View
          style={[
            styles.progressFill,
            { width: `${Math.round(progress * 100)}%`, backgroundColor: accent },
          ]}
        />
      </View>
      <View style={styles.row}>
        {coverUri ? (
          <Image source={coverUri} style={styles.cover} />
        ) : (
          <View style={[styles.cover, styles.coverFallback]}>
            <Ionicons name="musical-note" size={18} color={COLORS.textMuted} />
          </View>
        )}

        <View style={styles.info}>
          <Text style={styles.title} numberOfLines={1}>
            {currentTrack.title}
          </Text>
          <Text style={[styles.artist, error ? { color: COLORS.danger } : null]} numberOfLines={1}>
            {error ? "Не удалось воспроизвести трек" : currentTrack.artist}
          </Text>
        </View>

        <Pressable
          onPress={(e) => {
            e.stopPropagation();
            void togglePlayPause();
          }}
          accessibilityRole="button"
          accessibilityLabel={isPlaying ? "Пауза" : "Слушать"}
          hitSlop={10}
          style={styles.ctrlBtn}
        >
          {isLoading ? (
            <ActivityIndicator size="small" color={accent} />
          ) : (
            <Ionicons
              name={isPlaying ? "pause" : "play"}
              size={24}
              color={COLORS.text}
            />
          )}
        </Pressable>

        <Pressable
          onPress={(e) => {
            e.stopPropagation();
            void next(false);
          }}
          accessibilityRole="button"
          accessibilityLabel="Следующий трек"
          hitSlop={10}
          style={styles.ctrlBtn}
        >
          <Ionicons name="play-skip-forward" size={22} color={COLORS.textMuted} />
        </Pressable>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    backgroundColor: COLORS.surfaceElevated,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  progressTrack: {
    height: 2,
    backgroundColor: "rgba(255,255,255,0.08)",
    width: "100%",
  },
  progressFill: {
    height: 2,
  },
  row: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 14,
    paddingVertical: 10,
    gap: 10,
  },
  cover: {
    width: 42,
    height: 42,
    borderRadius: 8,
    backgroundColor: COLORS.surface,
  },
  coverFallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  info: {
    flex: 1,
    minWidth: 0,
  },
  title: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "700",
  },
  artist: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 1,
  },
  ctrlBtn: {
    padding: 6,
  },
});
