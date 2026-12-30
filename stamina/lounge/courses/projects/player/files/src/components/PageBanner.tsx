import React, { useState } from "react";
import { Image, StyleSheet, Text, View } from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { useAuthStore } from "../store/useAuthStore";
import { useSkinStore } from "../store/useSkinStore";
import type { BannerSlot } from "../types/api";
import { getImageSource } from "../utils/format";
import {
  COLORS,
  getBannerUrlForSlot,
  getSkinAccent,
  getSkinSecondary,
  hexWithAlpha,
} from "../utils/theme";

interface PageBannerProps {
  slot: BannerSlot;
  title: string;
  subtitle?: string;
  height?: number;
  rightSlot?: React.ReactNode;
}

export function PageBanner({
  slot,
  title,
  subtitle,
  height = 148,
  rightSlot,
}: PageBannerProps) {
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const [imgError, setImgError] = useState(false);

  const rawBanner = getBannerUrlForSlot(activeSkin, slot);
  const bannerUri = getImageSource(rawBanner, serverOrigin);
  const accent = getSkinAccent(activeSkin);
  const secondary = getSkinSecondary(activeSkin);

  return (
    <View style={[styles.container, { height }]}>
      <LinearGradient
        colors={[hexWithAlpha(accent, 0.55), hexWithAlpha(secondary, 0.45), COLORS.surface]}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={StyleSheet.absoluteFill}
      />
      {bannerUri && !imgError ? (
        <Image
          source={bannerUri}
          style={[StyleSheet.absoluteFill, styles.fillImage]}
          resizeMode="cover"
          onError={() => setImgError(true)}
        />
      ) : null}
      <LinearGradient
        colors={["rgba(9,9,14,0.08)", "rgba(9,9,14,0.42)", "rgba(9,9,14,0.82)"]}
        style={[StyleSheet.absoluteFill, styles.fillImage]}
      />
      <View style={styles.content}>
        <View style={styles.textWrap}>
          {activeSkin ? (
            <Text style={[styles.skinTag, { color: accent }]} numberOfLines={1}>
              {activeSkin.name}
            </Text>
          ) : null}
          <Text style={styles.title} numberOfLines={1}>
            {title}
          </Text>
          {subtitle ? (
            <Text style={styles.subtitle} numberOfLines={2}>
              {subtitle}
            </Text>
          ) : null}
        </View>
        {rightSlot ? <View style={styles.rightSlot}>{rightSlot}</View> : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    borderRadius: 20,
    overflow: "hidden",
    marginHorizontal: 16,
    marginTop: 8,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: COLORS.border,
    justifyContent: "flex-end",
  },
  content: {
    flexDirection: "row",
    alignItems: "flex-end",
    justifyContent: "space-between",
    padding: 16,
    gap: 12,
  },
  textWrap: {
    flex: 1,
  },
  skinTag: {
    fontSize: 11,
    fontWeight: "700",
    textTransform: "uppercase",
    letterSpacing: 1,
    marginBottom: 4,
  },
  title: {
    color: COLORS.text,
    fontSize: 24,
    fontWeight: "800",
  },
  subtitle: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginTop: 2,
  },
  rightSlot: {
    alignItems: "flex-end",
  },
  fillImage: {
    width: "100%",
    height: "100%",
  },
});
