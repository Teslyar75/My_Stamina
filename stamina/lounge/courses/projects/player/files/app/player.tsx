import React, { useState } from "react";
import {
  ActivityIndicator,
  Image,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import Slider from "@react-native-community/slider";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { useAuthStore } from "../src/store/useAuthStore";
import { useLibraryStore } from "../src/store/useLibraryStore";
import { usePlayerStore } from "../src/store/usePlayerStore";
import { useSkinStore } from "../src/store/useSkinStore";
import { formatMillis, getImageSource } from "../src/utils/format";
import {
  COLORS,
  getBannerUrlForSlot,
  getSkinAccent,
  getSkinSecondary,
  getThemedButtonStyle,
  getThemedButtonTextColor,
  hexWithAlpha,
} from "../src/utils/theme";

export default function PlayerScreen() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const activeSkin = useSkinStore((s) => s.activeSkin);

  const currentTrack = usePlayerStore((s) => s.currentTrack);
  const queue = usePlayerStore((s) => s.queue);
  const currentIndex = usePlayerStore((s) => s.currentIndex);
  const isPlaying = usePlayerStore((s) => s.isPlaying);
  const isLoading = usePlayerStore((s) => s.isLoading);
  const positionMillis = usePlayerStore((s) => s.positionMillis);
  const durationMillis = usePlayerStore((s) => s.durationMillis);
  const shuffle = usePlayerStore((s) => s.shuffle);
  const repeatMode = usePlayerStore((s) => s.repeatMode);
  const error = usePlayerStore((s) => s.error);
  const volume = usePlayerStore((s) => s.volume);
  const setVolume = usePlayerStore((s) => s.setVolume);
  const standalone = useAuthStore((s) => s.appMode === "standalone");

  const togglePlayPause = usePlayerStore((s) => s.togglePlayPause);
  const next = usePlayerStore((s) => s.next);
  const prev = usePlayerStore((s) => s.prev);
  const seekTo = usePlayerStore((s) => s.seekTo);
  const toggleShuffle = usePlayerStore((s) => s.toggleShuffle);
  const cycleRepeat = usePlayerStore((s) => s.cycleRepeat);
  const playFromQueue = usePlayerStore((s) => s.playFromQueue);

  const liked = useLibraryStore((s) =>
    currentTrack ? Boolean(s.likedIds[currentTrack.id]) : false
  );
  const toggleLike = useLibraryStore((s) => s.toggleLike);

  const [seeking, setSeeking] = useState(false);
  const [seekValue, setSeekValue] = useState(0);
  const [showQueue, setShowQueue] = useState(false);

  const accent = getSkinAccent(activeSkin);
  const secondary = getSkinSecondary(activeSkin);
  const bannerUri = getImageSource(
    getBannerUrlForSlot(activeSkin, "player"),
    serverOrigin
  );
  const coverUri = getImageSource(currentTrack?.image_url, serverOrigin);

  const sliderPos = seeking ? seekValue : positionMillis;
  const maxDuration = Math.max(durationMillis, 1000);

  return (
    <View style={styles.root}>
      <LinearGradient
        colors={[hexWithAlpha(accent, 0.45), hexWithAlpha(secondary, 0.35), COLORS.bg]}
        style={StyleSheet.absoluteFill}
      />
      {bannerUri ? (
        <Image
          source={bannerUri}
          style={[StyleSheet.absoluteFill, styles.fillImage, { opacity: 0.35 }]}
          resizeMode="cover"
        />
      ) : null}
      <LinearGradient
        colors={["rgba(9,9,14,0.35)", "rgba(9,9,14,0.8)", "rgba(9,9,14,0.98)"]}
        style={StyleSheet.absoluteFill}
      />

      <SafeAreaView style={styles.safe} edges={["top", "bottom"]}>
        <View style={styles.topBar}>
          <Pressable accessibilityRole="button" accessibilityLabel="Закрыть" onPress={() => (router.canGoBack() ? router.back() : router.replace("/"))} hitSlop={12} style={styles.topBtn}>
            <Ionicons name="chevron-down" size={26} color={COLORS.text} />
          </Pressable>
          <View style={styles.topCenter}>
            <Text style={styles.topLabel}>Сейчас играет</Text>
            {activeSkin ? (
              <Text style={[styles.topSkin, { color: accent }]} numberOfLines={1}>
                {activeSkin.name}
              </Text>
            ) : null}
          </View>
          <Pressable
            onPress={() => setShowQueue((v) => !v)}
            hitSlop={12}
            style={[
              styles.topBtn,
              showQueue && { backgroundColor: hexWithAlpha(accent, 0.25) },
            ]}
          >
            <Ionicons
              name="list"
              size={22}
              color={showQueue ? accent : COLORS.text}
            />
          </Pressable>
        </View>

        {!currentTrack ? (
          <View style={styles.empty}>
            <Ionicons name="musical-notes-outline" size={52} color={COLORS.textDim} />
            <Text style={styles.emptyText}>Выберите трек для воспроизведения</Text>
          </View>
        ) : showQueue ? (
          <ScrollView contentContainerStyle={styles.queueScroll}>
            <Text style={styles.queueHeading}>
              Очередь воспроизведения ({queue.length})
            </Text>
            {queue.map((item, idx) => {
              const isCurrent = idx === currentIndex;
              const uri = getImageSource(item.image_url, serverOrigin);
              return (
                <Pressable
                  key={`${item.id}-${idx}`}
                  onPress={() => void playFromQueue(idx)}
                  style={[
                    styles.queueRow,
                    isCurrent && { backgroundColor: hexWithAlpha(accent, 0.18) },
                  ]}
                >
                  {uri ? (
                    <Image source={uri} style={styles.queueCover} />
                  ) : (
                    <View style={[styles.queueCover, styles.coverFallback]}>
                      <Ionicons name="musical-note" size={16} color={COLORS.textMuted} />
                    </View>
                  )}
                  <View style={{ flex: 1 }}>
                    <Text
                      style={[styles.queueTitle, isCurrent && { color: accent }]}
                      numberOfLines={1}
                    >
                      {item.title}
                    </Text>
                    <Text style={styles.queueArtist} numberOfLines={1}>
                      {item.artist}
                    </Text>
                  </View>
                  {isCurrent ? (
                    <Ionicons name="volume-high" size={18} color={accent} />
                  ) : null}
                </Pressable>
              );
            })}
          </ScrollView>
        ) : (
          <View style={styles.main}>
            <View style={styles.artWrap}>
              {coverUri ? (
                <Image source={coverUri} style={styles.art} />
              ) : (
                <View style={[styles.art, styles.coverFallback]}>
                  <Ionicons name="musical-notes" size={72} color={COLORS.textMuted} />
                </View>
              )}
            </View>

            <View style={styles.trackMetaRow}>
              <View style={{ flex: 1 }}>
                <Text style={styles.trackTitle} numberOfLines={1}>
                  {currentTrack.title}
                </Text>
                <Text style={styles.trackArtist} numberOfLines={1}>
                  {currentTrack.artist}
                </Text>
              </View>
              {user && (standalone || !currentTrack.id.startsWith("jamendo:")) ? (
                <Pressable
                  onPress={() => void toggleLike(currentTrack)}
                  accessibilityRole="button"
                  accessibilityLabel={liked ? "Убрать из любимых" : "В любимые"}
                  hitSlop={10}
                  style={styles.likeBtn}
                >
                  <Ionicons
                    name={liked ? "heart" : "heart-outline"}
                    size={26}
                    color={liked ? accent : COLORS.textMuted}
                  />
                </Pressable>
              ) : null}
            </View>

            {error ? <Text style={styles.error}>Не удалось воспроизвести трек. Проверьте интернет или включите следующий.</Text> : null}

            <View style={styles.sliderWrap}>
              <Slider
                style={{ width: "100%", height: 36 }}
                minimumValue={0}
                maximumValue={maxDuration}
                value={Math.min(sliderPos, maxDuration)}
                minimumTrackTintColor={accent}
                maximumTrackTintColor="rgba(255,255,255,0.2)"
                thumbTintColor={accent}
                onSlidingStart={(val) => {
                  setSeeking(true);
                  setSeekValue(val);
                }}
                onValueChange={(val) => {
                  if (seeking) setSeekValue(val);
                }}
                onSlidingComplete={(val) => {
                  setSeeking(false);
                  void seekTo(val);
                }}
              />
              <View style={styles.timeRow}>
                <Text style={styles.timeText}>{formatMillis(sliderPos)}</Text>
                <Text style={styles.timeText}>{formatMillis(durationMillis)}</Text>
              </View>
            </View>

            <View style={styles.controls}>
              <Pressable accessibilityRole="button" accessibilityLabel="Вперемешку" onPress={toggleShuffle} hitSlop={10} style={styles.sideCtrl}>
                <Ionicons
                  name="shuffle"
                  size={22}
                  color={shuffle ? accent : COLORS.textMuted}
                />
              </Pressable>

              <Pressable accessibilityRole="button" accessibilityLabel="Предыдущий трек" onPress={() => void prev()} hitSlop={10} style={styles.sideCtrl}>
                <Ionicons name="play-skip-back" size={30} color={COLORS.text} />
              </Pressable>

              <Pressable
                onPress={() => void togglePlayPause()}
                accessibilityRole="button"
                accessibilityLabel={isPlaying ? "Пауза" : "Слушать"}
                style={[styles.playMainBtn, getThemedButtonStyle(activeSkin, "primary")]}
              >
                {isLoading ? (
                  <ActivityIndicator
                    size="small"
                    color={getThemedButtonTextColor(activeSkin, "primary")}
                  />
                ) : (
                  <Ionicons
                    name={isPlaying ? "pause" : "play"}
                    size={32}
                    color={getThemedButtonTextColor(activeSkin, "primary")}
                  />
                )}
              </Pressable>

              <Pressable accessibilityRole="button" accessibilityLabel="Следующий трек" onPress={() => void next(false)} hitSlop={10} style={styles.sideCtrl}>
                <Ionicons name="play-skip-forward" size={30} color={COLORS.text} />
              </Pressable>

              <Pressable accessibilityRole="button" accessibilityLabel="Повтор" onPress={cycleRepeat} hitSlop={10} style={styles.sideCtrl}>
                <View style={styles.repeatWrap}>
                  <Ionicons
                    name="repeat"
                    size={22}
                    color={repeatMode !== "off" ? accent : COLORS.textMuted}
                  />
                  {repeatMode === "one" ? (
                    <Text style={[styles.repeatOne, { color: accent }]}>1</Text>
                  ) : null}
                </View>
              </Pressable>
            </View>

            {Platform.OS === "web" ? (
              <View style={{ flexDirection: "row", alignItems: "center", gap: 10, marginTop: 18 }}>
                <Ionicons name="volume-low" size={18} color={COLORS.textMuted} />
                <Slider
                  style={{ flex: 1, height: 32 }}
                  minimumValue={0}
                  maximumValue={1}
                  value={volume}
                  onValueChange={setVolume}
                  minimumTrackTintColor={accent}
                  maximumTrackTintColor="rgba(255,255,255,0.2)"
                  thumbTintColor={accent}
                />
                <Ionicons name="volume-high" size={18} color={COLORS.textMuted} />
              </View>
            ) : null}
          </View>
        )}
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: COLORS.bg,
  },
  safe: {
    flex: 1,
  },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  topBtn: {
    width: 40,
    height: 40,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(255,255,255,0.07)",
  },
  topCenter: {
    alignItems: "center",
    flex: 1,
    paddingHorizontal: 8,
  },
  topLabel: {
    color: COLORS.textMuted,
    fontSize: 12,
    fontWeight: "600",
    textTransform: "uppercase",
    letterSpacing: 1,
  },
  topSkin: {
    fontSize: 12,
    fontWeight: "700",
    marginTop: 2,
  },
  empty: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
  },
  emptyText: {
    color: COLORS.textMuted,
    fontSize: 15,
  },
  main: {
    flex: 1,
    justifyContent: "space-evenly",
    paddingHorizontal: 24,
    paddingBottom: 16,
  },
  artWrap: {
    alignItems: "center",
  },
  art: {
    width: 280,
    height: 280,
    borderRadius: 22,
    backgroundColor: COLORS.surfaceElevated,
  },
  coverFallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  trackMetaRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  trackTitle: {
    color: COLORS.text,
    fontSize: 22,
    fontWeight: "900",
  },
  trackArtist: {
    color: COLORS.textMuted,
    fontSize: 15,
    marginTop: 4,
  },
  likeBtn: {
    padding: 6,
  },
  error: {
    color: COLORS.danger,
    fontSize: 13,
    textAlign: "center",
  },
  sliderWrap: {
    width: "100%",
  },
  timeRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginTop: -4,
  },
  timeText: {
    color: COLORS.textMuted,
    fontSize: 12,
    fontVariant: ["tabular-nums"],
  },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 4,
  },
  sideCtrl: {
    padding: 8,
  },
  playMainBtn: {
    width: 68,
    height: 68,
    alignItems: "center",
    justifyContent: "center",
  },
  repeatWrap: {
    position: "relative",
    alignItems: "center",
    justifyContent: "center",
  },
  repeatOne: {
    position: "absolute",
    top: -4,
    right: -6,
    fontSize: 10,
    fontWeight: "900",
  },
  queueScroll: {
    padding: 16,
    gap: 8,
  },
  queueHeading: {
    color: COLORS.text,
    fontSize: 17,
    fontWeight: "800",
    marginBottom: 6,
  },
  queueRow: {
    flexDirection: "row",
    alignItems: "center",
    padding: 10,
    borderRadius: 12,
    backgroundColor: "rgba(255,255,255,0.05)",
    gap: 10,
  },
  queueCover: {
    width: 42,
    height: 42,
    borderRadius: 8,
    backgroundColor: COLORS.surfaceElevated,
  },
  queueTitle: {
    color: COLORS.text,
    fontSize: 14,
    fontWeight: "700",
  },
  queueArtist: {
    color: COLORS.textMuted,
    fontSize: 12,
  },
  fillImage: {
    width: "100%",
    height: "100%",
  },
});
