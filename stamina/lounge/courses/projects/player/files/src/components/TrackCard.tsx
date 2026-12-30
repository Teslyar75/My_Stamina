import React from "react";
import { Image, Pressable, StyleSheet, Text, View } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useAuthStore } from "../store/useAuthStore";
import { usePlayerStore } from "../store/usePlayerStore";
import { useSkinStore } from "../store/useSkinStore";
import { getImageSource } from "../utils/format";
import { COLORS, getSkinAccent } from "../utils/theme";

interface TrackCardProps {
  title: string;
  subtitle: string;
  imageUrl?: string | null;
  isActive?: boolean;
  badge?: string;
  onPress: () => void;
  /** Optional "+" action (e.g. import a Jamendo track into the local library). */
  onAdd?: () => void;
  added?: boolean;
}

export function TrackCard({
  title,
  subtitle,
  imageUrl,
  isActive = false,
  badge,
  onPress,
  onAdd,
  added = false,
}: TrackCardProps) {
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const accent = getSkinAccent(activeSkin);
  const uri = getImageSource(imageUrl, serverOrigin);
  const playing = usePlayerStore((s) => isActive && s.isPlaying);
  const toggle = usePlayerStore((s) => s.togglePlayPause);

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${title}, ${subtitle}`}
      // Повторное нажатие на играющий трек — пауза, а не запуск сначала.
      onPress={isActive ? () => void toggle() : onPress}
      style={({ pressed }) => [
        styles.card,
        isActive && { borderColor: accent },
        pressed && styles.pressed,
      ]}
    >
      <View style={styles.imageWrap}>
        {uri ? (
          <Image source={uri} style={styles.image} />
        ) : (
          <View style={[styles.image, styles.fallback]}>
            <Ionicons name="musical-notes" size={32} color={COLORS.textMuted} />
          </View>
        )}
        {badge ? (
          <View style={[styles.badge, { backgroundColor: accent }]}>
            <Text style={styles.badgeText}>{badge}</Text>
          </View>
        ) : null}
        {onAdd ? (
          <Pressable
            onPress={(e) => {
              e.stopPropagation?.();
              if (!added) onAdd();
            }}
            hitSlop={8}
            accessibilityRole="button"
            accessibilityLabel={added ? "В библиотеке" : "Добавить в библиотеку"}
            style={[styles.addFab, added && { backgroundColor: accent, borderColor: accent }]}
          >
            <Ionicons name={added ? "checkmark" : "add"} size={18} color={added ? "#09090e" : "#fff"} />
          </Pressable>
        ) : null}
        <View style={[styles.playFab, { backgroundColor: accent }]}>
          <Ionicons name={playing ? "pause" : "play"} size={16} color="#09090e" />
        </View>
      </View>
      <Text
        style={[styles.title, isActive && { color: accent }]}
        numberOfLines={1}
      >
        {title}
      </Text>
      <Text style={styles.subtitle} numberOfLines={1}>
        {subtitle}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    width: 148,
    backgroundColor: COLORS.surface,
    borderRadius: 14,
    padding: 10,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  pressed: {
    opacity: 0.8,
  },
  imageWrap: {
    position: "relative",
    marginBottom: 8,
  },
  image: {
    width: "100%",
    aspectRatio: 1,
    borderRadius: 10,
    backgroundColor: COLORS.surfaceElevated,
  },
  fallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  badge: {
    position: "absolute",
    top: 6,
    left: 6,
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 6,
  },
  badgeText: {
    color: "#09090e",
    fontSize: 10,
    fontWeight: "800",
  },
  addFab: {
    position: "absolute",
    right: 6,
    top: 6,
    width: 28,
    height: 28,
    borderRadius: 14,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(0,0,0,0.65)",
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.5)",
  },
  playFab: {
    position: "absolute",
    right: 6,
    bottom: 6,
    width: 30,
    height: 30,
    borderRadius: 15,
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "700",
  },
  subtitle: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 2,
  },
});
