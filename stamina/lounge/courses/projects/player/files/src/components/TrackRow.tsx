import React from "react";
import { Image, Pressable, StyleSheet, Text, View } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useAuthStore } from "../store/useAuthStore";
import { useLibraryStore } from "../store/useLibraryStore";
import { usePlayerStore } from "../store/usePlayerStore";
import { useSkinStore } from "../store/useSkinStore";
import type { Track } from "../types/api";
import { formatDuration, getImageSource } from "../utils/format";
import { COLORS, getSkinAccent, hexWithAlpha } from "../utils/theme";

interface TrackRowProps {
  track: Track;
  queue?: Track[];
  index?: number;
  showLike?: boolean;
  onAddToPlaylist?: (track: Track) => void;
  onRemove?: (track: Track) => void;
}

export function TrackRow({
  track,
  queue,
  index,
  showLike = true,
  onAddToPlaylist,
  onRemove,
}: TrackRowProps) {
  const user = useAuthStore((s) => s.user);
  const standalone = useAuthStore((s) => s.appMode === "standalone");
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const currentTrack = usePlayerStore((s) => s.currentTrack);
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const togglePlayPause = usePlayerStore((s) => s.togglePlayPause);
  const liked = useLibraryStore((s) => Boolean(s.likedIds[track.id]));
  const toggleLike = useLibraryStore((s) => s.toggleLike);

  const jamendo = track.id.startsWith("jamendo:") && !standalone;
  const isCurrent = currentTrack?.id === track.id;
  const accent = getSkinAccent(activeSkin);
  const coverUri = getImageSource(track.image_url, serverOrigin);

  const handlePress = () => {
    if (isCurrent) {
      void togglePlayPause();
    } else {
      void playTrack(track, queue);
    }
  };

  return (
    <Pressable
      onPress={handlePress}
      style={({ pressed }) => [
        styles.row,
        isCurrent && { backgroundColor: hexWithAlpha(accent, 0.12) },
        pressed && styles.pressed,
      ]}
    >
      {typeof index === "number" ? (
        <Text style={[styles.index, isCurrent && { color: accent }]}>
          {index + 1}
        </Text>
      ) : null}

      <View style={styles.coverWrap}>
        {coverUri ? (
          <Image source={coverUri} style={styles.cover} />
        ) : (
          <View style={[styles.cover, styles.coverFallback]}>
            <Ionicons name="musical-notes" size={20} color={COLORS.textMuted} />
          </View>
        )}
        {isCurrent ? (
          <View style={styles.playingBadge}>
            <Ionicons
              name={isPlaying ? "pause" : "play"}
              size={14}
              color="#fff"
            />
          </View>
        ) : null}
      </View>

      <View style={styles.info}>
        <Text
          style={[styles.title, isCurrent && { color: accent }]}
          numberOfLines={1}
        >
          {track.title}
        </Text>
        <Text style={styles.artist} numberOfLines={1}>
          {track.artist}
          {track.genre ? ` • ${track.genre}` : ""}
        </Text>
      </View>

      <Text style={styles.duration}>{formatDuration(track.duration)}</Text>

      {showLike && user && !jamendo ? (
        <Pressable
          onPress={() => void toggleLike(track)}
          accessibilityRole="button"
          accessibilityLabel={liked ? "Убрать из любимых" : "В любимые"}
          hitSlop={8}
          style={styles.iconBtn}
        >
          <Ionicons
            name={liked ? "heart" : "heart-outline"}
            size={20}
            color={liked ? accent : COLORS.textMuted}
          />
        </Pressable>
      ) : null}

      {onAddToPlaylist && user && !jamendo ? (
        <Pressable
          onPress={() => onAddToPlaylist(track)}
          accessibilityRole="button"
          accessibilityLabel="Добавить в плейлист"
          hitSlop={8}
          style={styles.iconBtn}
        >
          <Ionicons name="add-circle-outline" size={20} color={COLORS.textMuted} />
        </Pressable>
      ) : null}

      {onRemove ? (
        <Pressable
          onPress={() => onRemove(track)}
          accessibilityRole="button"
          accessibilityLabel="Убрать"
          hitSlop={8}
          style={styles.iconBtn}
        >
          <Ionicons name="trash-outline" size={19} color={COLORS.danger} />
        </Pressable>
      ) : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: 9,
    paddingHorizontal: 14,
    borderRadius: 12,
    gap: 10,
  },
  pressed: {
    opacity: 0.75,
  },
  index: {
    width: 22,
    color: COLORS.textDim,
    fontSize: 13,
    textAlign: "center",
    fontWeight: "600",
  },
  coverWrap: {
    position: "relative",
  },
  cover: {
    width: 46,
    height: 46,
    borderRadius: 8,
    backgroundColor: COLORS.surfaceElevated,
  },
  coverFallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  playingBadge: {
    ...StyleSheet.absoluteFill,
    backgroundColor: "rgba(0,0,0,0.45)",
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  info: {
    flex: 1,
    minWidth: 0,
  },
  title: {
    color: COLORS.text,
    fontSize: 15,
    fontWeight: "600",
  },
  artist: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 2,
  },
  duration: {
    color: COLORS.textDim,
    fontSize: 12,
    fontVariant: ["tabular-nums"],
  },
  iconBtn: {
    padding: 4,
  },
});
