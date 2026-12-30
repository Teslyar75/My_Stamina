import React, { useState } from "react";
import {
  Image,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { AddToPlaylistModal } from "../../src/components/AddToPlaylistModal";
import { CreatePlaylistModal } from "../../src/components/CreatePlaylistModal";
import { PageBanner } from "../../src/components/PageBanner";
import { TrackRow } from "../../src/components/TrackRow";
import { useAuthStore } from "../../src/store/useAuthStore";
import { useLibraryStore } from "../../src/store/useLibraryStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { Track } from "../../src/types/api";
import { getImageSource } from "../../src/utils/format";
import {
  COLORS,
  getSkinAccent,
  getThemedButtonStyle,
  getThemedButtonTextColor,
  hexWithAlpha,
} from "../../src/utils/theme";

type LibrarySegment = "likes" | "albums" | "playlists" | "history";

const SEGMENTS: { key: LibrarySegment; label: string }[] = [
  { key: "likes", label: "Любимые" },
  { key: "albums", label: "Альбомы" },
  { key: "playlists", label: "Плейлисты" },
  { key: "history", label: "История" },
];

export default function LibraryScreen() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const standalone = useAuthStore((s) => s.appMode === "standalone");
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const logout = useAuthStore((s) => s.logout);
  const activeSkin = useSkinStore((s) => s.activeSkin);

  const likedTracks = useLibraryStore((s) => s.likedTracks);
  const savedAlbums = useLibraryStore((s) => s.savedAlbums);
  const playlists = useLibraryStore((s) => s.playlists);
  const history = useLibraryStore((s) => s.history);
  const isLoading = useLibraryStore((s) => s.isLoading);
  const loadLibrary = useLibraryStore((s) => s.loadLibrary);

  const [segment, setSegment] = useState<LibrarySegment>("likes");
  const [createVisible, setCreateVisible] = useState(false);
  const [playlistTrack, setPlaylistTrack] = useState<Track | null>(null);

  const accent = getSkinAccent(activeSkin);

  if (!user) {
    return (
      <SafeAreaView style={styles.safe} edges={["top"]}>
        <PageBanner
          slot="library"
          title="Библиотека"
          subtitle="Синхронизация лайков, альбомов и плейлистов"
        />
        <View style={styles.guestBox}>
          <Ionicons name="lock-closed-outline" size={44} color={COLORS.textMuted} />
          <Text style={styles.guestTitle}>Войдите в аккаунт</Text>
          <Text style={styles.guestSub}>
            Чтобы сохранять любимые треки, альбомы, плейлисты и историю между вебом и телефоном.
          </Text>
          <Pressable
            onPress={() => {
              void logout();
              router.replace("/(auth)/login");
            }}
            style={[styles.loginBtn, getThemedButtonStyle(activeSkin, "primary")]}
          >
            <Text
              style={[
                styles.loginBtnText,
                { color: getThemedButtonTextColor(activeSkin, "primary") },
              ]}
            >
              Перейти ко входу
            </Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  const historyTracks = history.map((h) => h.track);

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={
          <RefreshControl
            refreshing={isLoading}
            onRefresh={() => void loadLibrary()}
            tintColor={accent}
          />
        }
      >
        <PageBanner
          slot="library"
          title="Библиотека"
          subtitle={`Любимых: ${likedTracks.length} • Плейлистов: ${playlists.length}`}
          rightSlot={
            <Pressable
              onPress={() => setCreateVisible(true)}
              style={[styles.newPlBtn, getThemedButtonStyle(activeSkin, "primary")]}
            >
              <Ionicons
                name="add"
                size={18}
                color={getThemedButtonTextColor(activeSkin, "primary")}
              />
              <Text
                style={[
                  styles.newPlText,
                  { color: getThemedButtonTextColor(activeSkin, "primary") },
                ]}
              >
                Плейлист
              </Text>
            </Pressable>
          }
        />

        <View style={styles.segments}>
          {SEGMENTS.map((seg) => {
            const active = segment === seg.key;
            return (
              <Pressable
                key={seg.key}
                onPress={() => setSegment(seg.key)}
                style={[
                  styles.segBtn,
                  active && {
                    backgroundColor: hexWithAlpha(accent, 0.2),
                    borderColor: accent,
                  },
                ]}
              >
                <Text
                  style={[
                    styles.segText,
                    active && { color: accent },
                  ]}
                  numberOfLines={1}
                >
                  {seg.label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {segment === "likes" ? (
          likedTracks.length === 0 ? (
            <Text style={styles.emptyText}>
              Пока нет любимых треков. Нажмите сердечко рядом с любым треком.
            </Text>
          ) : (
            <View style={styles.listBox}>
              {likedTracks.map((t) => (
                <TrackRow
                  key={t.id}
                  track={t}
                  queue={likedTracks}
                  onAddToPlaylist={(tr) => setPlaylistTrack(tr)}
                />
              ))}
            </View>
          )
        ) : null}

        {segment === "albums" ? (
          savedAlbums.length === 0 ? (
            <Text style={styles.emptyText}>
              У вас пока нет сохранённых альбомов.
            </Text>
          ) : (
            <View style={styles.cardsList}>
              {savedAlbums.map((album) => {
                const uri = getImageSource(album.image_url, serverOrigin);
                return (
                  <Pressable
                    key={album.id}
                    onPress={() => router.push(`/album/${album.id}`)}
                    style={styles.albumRow}
                  >
                    {uri ? (
                      <Image source={uri} style={styles.albumCover} />
                    ) : (
                      <View style={[styles.albumCover, styles.coverFallback]}>
                        <Ionicons name="disc" size={24} color={COLORS.textMuted} />
                      </View>
                    )}
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle} numberOfLines={1}>
                        {album.title}
                      </Text>
                      <Text style={styles.rowSub} numberOfLines={1}>
                        {album.artist} • {album.release_year}
                      </Text>
                    </View>
                    <Ionicons name="chevron-forward" size={18} color={COLORS.textMuted} />
                  </Pressable>
                );
              })}
            </View>
          )
        ) : null}

        {segment === "playlists" ? (
          playlists.length === 0 ? (
            <Text style={styles.emptyText}>
              У вас пока нет плейлистов. Нажмите «+ Плейлист», чтобы создать первый.
            </Text>
          ) : (
            <View style={styles.cardsList}>
              {playlists.map((pl) => {
                const uri = getImageSource(pl.image_url, serverOrigin);
                return (
                  <Pressable
                    key={pl.id}
                    onPress={() => router.push(`/playlist/${pl.id}`)}
                    style={styles.albumRow}
                  >
                    {uri ? (
                      <Image source={uri} style={styles.albumCover} />
                    ) : (
                      <View style={[styles.albumCover, styles.coverFallback]}>
                        <Ionicons name="list" size={24} color={accent} />
                      </View>
                    )}
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle} numberOfLines={1}>
                        {pl.name}
                      </Text>
                      <Text style={styles.rowSub} numberOfLines={1}>
                        {pl.description || (pl.is_public && !standalone ? "Публичный плейлист" : "Личный плейлист")}
                      </Text>
                    </View>
                    <Ionicons name="chevron-forward" size={18} color={COLORS.textMuted} />
                  </Pressable>
                );
              })}
            </View>
          )
        ) : null}

        {segment === "history" ? (
          history.length === 0 ? (
            <Text style={styles.emptyText}>
              История прослушиваний пока пуста.
            </Text>
          ) : (
            <View style={styles.listBox}>
              {history.map((item) => (
                <TrackRow
                  key={item.id}
                  track={item.track}
                  queue={historyTracks}
                  onAddToPlaylist={(tr) => setPlaylistTrack(tr)}
                />
              ))}
            </View>
          )
        ) : null}
      </ScrollView>

      <CreatePlaylistModal
        visible={createVisible}
        onClose={() => setCreateVisible(false)}
      />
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
  scroll: {
    paddingBottom: 24,
  },
  guestBox: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 28,
    gap: 10,
  },
  guestTitle: {
    color: COLORS.text,
    fontSize: 20,
    fontWeight: "800",
  },
  guestSub: {
    color: COLORS.textMuted,
    fontSize: 14,
    textAlign: "center",
  },
  loginBtn: {
    paddingHorizontal: 24,
    paddingVertical: 12,
    marginTop: 8,
  },
  loginBtnText: {
    fontSize: 15,
    fontWeight: "700",
  },
  newPlBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  newPlText: {
    fontSize: 13,
    fontWeight: "700",
  },
  segments: {
    flexDirection: "row",
    paddingHorizontal: 16,
    gap: 6,
    marginBottom: 14,
  },
  segBtn: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: 10,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
    alignItems: "center",
  },
  segText: {
    color: COLORS.textMuted,
    fontSize: 12,
    fontWeight: "700",
  },
  listBox: {
    paddingHorizontal: 6,
  },
  cardsList: {
    paddingHorizontal: 16,
    gap: 10,
  },
  albumRow: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: COLORS.surface,
    borderRadius: 14,
    padding: 10,
    gap: 12,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  albumCover: {
    width: 54,
    height: 54,
    borderRadius: 10,
    backgroundColor: COLORS.surfaceElevated,
  },
  coverFallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  rowTitle: {
    color: COLORS.text,
    fontSize: 15,
    fontWeight: "700",
  },
  rowSub: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 2,
  },
  emptyText: {
    color: COLORS.textMuted,
    fontSize: 14,
    textAlign: "center",
    paddingHorizontal: 24,
    paddingVertical: 32,
  },
});
