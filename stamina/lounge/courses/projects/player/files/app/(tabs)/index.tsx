import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { SafeAreaView } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { jamendoApi, recommendationsApi, songsApi } from "../../src/api/endpoints";
import { localJamendo } from "../../src/api/standaloneApi";
import { useLibraryStore } from "../../src/store/useLibraryStore";
import { AddToPlaylistModal } from "../../src/components/AddToPlaylistModal";
import { JamendoNotice } from "../../src/components/JamendoAccessModal";
import { useJamendoAccess } from "../../src/api/jamendoKey";
import { isEmbedded } from "../../src/integration/host";
import { useAccount } from "../../src/star/store";
import { text } from "../../src/star/texts";
import { PageBanner } from "../../src/components/PageBanner";
import { TrackCard } from "../../src/components/TrackCard";
import { TrackRow } from "../../src/components/TrackRow";
import { useAuthStore } from "../../src/store/useAuthStore";
import { usePlayerStore } from "../../src/store/usePlayerStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { GenreCount, JamendoTrack, Track } from "../../src/types/api";
import { extractApiError } from "../../src/utils/format";
import { COLORS, getSkinAccent, hexWithAlpha } from "../../src/utils/theme";

const JAMENDO_BATCH = 6;

export default function HomeScreen() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const appMode = useAuthStore((s) => s.appMode);
  const standalone = appMode === "standalone";
  const playlists = useLibraryStore((s) => s.playlists);
  const loadLibrary = useLibraryStore((s) => s.loadLibrary);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const currentTrack = usePlayerStore((s) => s.currentTrack);
  const playTrack = usePlayerStore((s) => s.playTrack);
  const playJamendoTrack = usePlayerStore((s) => s.playJamendoTrack);

  const [featured, setFeatured] = useState<Track[]>([]);
  const [madeForYou, setMadeForYou] = useState<Track[]>([]);
  const [trending, setTrending] = useState<Track[]>([]);
  const [recommendations, setRecommendations] = useState<Track[]>([]);
  const [genres, setGenres] = useState<GenreCount[]>([]);
  const [selectedGenre, setSelectedGenre] = useState<string | null>(null);
  const [genreTracks, setGenreTracks] = useState<Track[]>([]);
  const [genreLoading, setGenreLoading] = useState(false);

  const [jamendoPool, setJamendoPool] = useState<JamendoTrack[]>([]);
  const [jamendoOffset, setJamendoOffset] = useState(0);
  const [jamendoTags, setJamendoTags] = useState("");
  const [jamendoLoading, setJamendoLoading] = useState(false);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [playlistTrack, setPlaylistTrack] = useState<Track | null>(null);
  const [popular, setPopular] = useState<JamendoTrack[]>([]);
  const [popularLoading, setPopularLoading] = useState(false);
  const [importedJamendo, setImportedJamendo] = useState<Record<string, boolean>>({});
  const [importMsg, setImportMsg] = useState<string | null>(null);

  const accent = getSkinAccent(activeSkin);
  const jamendoProblem = useJamendoAccess((s) => s.problem);
  const ownKey = useJamendoAccess((s) => s.own);
  const account = useAccount((s) => s.profile);

  const loadJamendo = useCallback(async (skinName?: string) => {
    setJamendoLoading(true);
    try {
      const res = await jamendoApi.discover({ skin: skinName, limit: 24 });
      setJamendoPool(res.tracks || []);
      setJamendoTags(res.tags || "");
      setJamendoOffset(0);
    } catch {
      // Jamendo is optional
    } finally {
      setJamendoLoading(false);
    }
  }, []);

  const loadAll = useCallback(async () => {
    setError(null);
    try {
      const [feat, mfy, trend, genreList, recs] = await Promise.all([
        songsApi.featured().catch(() => [] as Track[]),
        songsApi.madeForYou().catch(() => [] as Track[]),
        songsApi.trending().catch(() => [] as Track[]),
        songsApi.browseByGenre().catch(() => [] as GenreCount[]),
        user ? recommendationsApi.get(12).catch(() => [] as Track[]) : Promise.resolve([] as Track[]),
      ]);
      setFeatured(feat);
      setMadeForYou(mfy);
      setTrending(trend);
      setGenres(genreList);
      setRecommendations(recs);
    } catch (err) {
      setError(extractApiError(err, "Не удалось загрузить главную"));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [user]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const loadPopular = useCallback(async () => {
    if (!standalone) return;
    setPopularLoading(true);
    try {
      setPopular(await localJamendo.popular(24));
    } catch {
      // offline — keep whatever we had
    } finally {
      setPopularLoading(false);
    }
  }, [standalone]);

  // Подключили или убрали свой ключ Jamendo — полки загружаются заново.
  useEffect(() => {
    void loadPopular();
  }, [loadPopular, ownKey]);

  useEffect(() => {
    if (!standalone) return;
    songsApi
      .list({ limit: 5000 })
      .then((list) => {
        const map: Record<string, boolean> = {};
        for (const t of list) if (t.jamendo_id) map[t.jamendo_id] = true;
        setImportedJamendo(map);
      })
      .catch(() => undefined);
  }, [standalone, featured, trending]);

  const importJamendo = async (jt: JamendoTrack) => {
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
      setImportedJamendo((prev) => ({ ...prev, [jt.id]: true }));
      setImportMsg("«" + jt.name + "» добавлен в библиотеку");
      setTimeout(() => setImportMsg(null), 2500);
      void loadAll();
      void loadLibrary();
    } catch (err) {
      setImportMsg(extractApiError(err, "Не удалось добавить трек"));
      setTimeout(() => setImportMsg(null), 3000);
    }
  };

  useEffect(() => {
    void loadJamendo(activeSkin?.name);
  }, [activeSkin?.name, loadJamendo, ownKey]);

  const handleSelectGenre = async (genre: string) => {
    if (selectedGenre === genre) {
      setSelectedGenre(null);
      setGenreTracks([]);
      return;
    }
    setSelectedGenre(genre);
    setGenreLoading(true);
    try {
      const list = await songsApi.list({ genre, limit: 20 });
      setGenreTracks(list);
    } catch {
      setGenreTracks([]);
    } finally {
      setGenreLoading(false);
    }
  };

  // Не показываем одно и то же в двух полках подряд.
  const shown = new Set(popular.map((t) => t.id));
  const fresh = jamendoPool.filter((t) => !shown.has(t.id));
  const discover = fresh.length >= JAMENDO_BATCH ? fresh : jamendoPool;

  const handleRotateJamendo = () => {
    if (discover.length <= JAMENDO_BATCH) {
      void loadJamendo(activeSkin?.name);
      return;
    }
    setJamendoOffset((prev) => (prev + JAMENDO_BATCH) % discover.length);
  };

  const visibleJamendo: JamendoTrack[] = [];
  if (discover.length > 0) {
    const count = Math.min(JAMENDO_BATCH, discover.length);
    for (let i = 0; i < count; i++) {
      visibleJamendo.push(discover[(jamendoOffset + i) % discover.length]);
    }
  }

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              void loadAll();
              void loadJamendo(activeSkin?.name);
              void loadPopular();
            }}
            tintColor={accent}
          />
        }
      >
        <PageBanner
          slot="home"
          title={user ? `Привет, ${user.username}` : "Мой проигрыватель"}
          subtitle="Подборки, тренды, рекомендации и открытия Jamendo"
        />

        {isEmbedded() ? null : (
          <View style={styles.starRow}>
            {([["account", "person-circle-outline", account?.nickname ?? text("ru", "account")], ["apps", "apps-outline", text("ru", "apps")], ["share", "qr-code-outline", text("ru", "share")]] as const).map(([id, icon, label]) => (
              <Pressable key={id} accessibilityRole="button" accessibilityLabel={label} onPress={() => useAccount.getState().show(id)} style={[styles.starBtn, { borderColor: accent }]}>
                <Ionicons name={icon} size={17} color={accent} />
                <Text numberOfLines={1} style={{ color: accent, fontSize: 14, fontWeight: "700", flexShrink: 1 }}>{label}</Text>
              </Pressable>
            ))}
          </View>
        )}

        {error ? <Text style={styles.error}>{error}</Text> : null}
        {importMsg ? <Text style={[styles.importMsg, { color: accent }]}>{importMsg}</Text> : null}

        {standalone ? <JamendoNotice /> : null}

        {loading ? (
          <View style={styles.loader}>
            <ActivityIndicator size="large" color={accent} />
          </View>
        ) : (
          <>
            {standalone && featured.length === 0 && !loading ? (
              <View style={styles.standaloneHint}>
                <Ionicons name="cloud-download-outline" size={22} color={accent} />
                <Text style={styles.standaloneHintText}>
                  Библиотека пока пуста. Нажмите «+» на треке ниже, чтобы добавить его к себе.
                </Text>
              </View>
            ) : null}

            {standalone && playlists.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Мои плейлисты</Text>
                <FlatList
                  data={playlists}
                  keyExtractor={(item) => item.id}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => (
                    <TrackCard
                      title={item.name}
                      subtitle={"Треков: " + (item.tracks?.length ?? 0)}
                      imageUrl={item.image_url}
                      onPress={() => router.push(("/playlist/" + item.id) as never)}
                    />
                  )}
                />
              </View>
            ) : null}

            {standalone ? (
              <View style={styles.section}>
                <View style={styles.sectionHeader}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.headTitle}>Популярное в Jamendo</Text>
                    <Text style={styles.sectionSub}>Нажмите на трек, чтобы слушать • «+» — в библиотеку</Text>
                  </View>
                  <Pressable
                    onPress={() => void loadPopular()}
                    disabled={popularLoading}
                    style={[styles.rotateBtn, { borderColor: accent }]}
                  >
                    <Ionicons name="refresh" size={14} color={accent} />
                    <Text style={[styles.rotateText, { color: accent }]}>Обновить</Text>
                  </Pressable>
                </View>
                {popularLoading && popular.length === 0 ? (
                  <ActivityIndicator color={accent} style={{ marginVertical: 16 }} />
                ) : popular.length > 0 ? (
                  <FlatList
                    data={popular}
                    keyExtractor={(item) => "popular-" + item.id}
                    horizontal
                    showsHorizontalScrollIndicator={false}
                    contentContainerStyle={styles.carousel}
                    renderItem={({ item }) => (
                      <TrackCard
                        title={item.name}
                        subtitle={item.artist_name}
                        imageUrl={item.image}
                        badge="Jamendo"
                        isActive={currentTrack?.id === "jamendo:" + item.id}
                        onPress={() => void playJamendoTrack(item, popular)}
                        onAdd={() => void importJamendo(item)}
                        added={Boolean(importedJamendo[item.id])}
                      />
                    )}
                  />
                ) : (
                  <Text style={styles.emptyText}>
                    {jamendoProblem ? "Музыка появится, когда Jamendo снова даст доступ." : "Jamendo недоступен — проверьте подключение к интернету."}
                  </Text>
                )}
              </View>
            ) : null}

            {featured.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>{standalone ? "Моя библиотека" : "Избранное"}</Text>
                <FlatList
                  data={featured}
                  keyExtractor={(item) => item.id}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => (
                    <TrackCard
                      title={item.title}
                      subtitle={item.artist}
                      imageUrl={item.image_url}
                      isActive={currentTrack?.id === item.id}
                      onPress={() => void playTrack(item, featured)}
                    />
                  )}
                />
              </View>
            ) : null}

            {madeForYou.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Сделано для вас</Text>
                <FlatList
                  data={madeForYou}
                  keyExtractor={(item) => item.id}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => (
                    <TrackCard
                      title={item.title}
                      subtitle={item.artist}
                      imageUrl={item.image_url}
                      isActive={currentTrack?.id === item.id}
                      onPress={() => void playTrack(item, madeForYou)}
                    />
                  )}
                />
              </View>
            ) : null}

            {trending.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>В тренде</Text>
                <View style={styles.listBox}>
                  {trending.slice(0, 8).map((track, idx) => (
                    <TrackRow
                      key={track.id}
                      track={track}
                      queue={trending}
                      index={idx}
                      onAddToPlaylist={(t) => setPlaylistTrack(t)}
                    />
                  ))}
                </View>
              </View>
            ) : null}

            {recommendations.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Рекомендации</Text>
                <FlatList
                  data={recommendations}
                  keyExtractor={(item) => item.id}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => (
                    <TrackCard
                      title={item.title}
                      subtitle={item.artist}
                      imageUrl={item.image_url}
                      isActive={currentTrack?.id === item.id}
                      onPress={() => void playTrack(item, recommendations)}
                    />
                  )}
                />
              </View>
            ) : null}

            <View style={styles.section}>
              <View style={styles.sectionHeader}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.headTitle}>Открытия Jamendo</Text>
                  {jamendoTags ? (
                    <Text style={styles.sectionSub} numberOfLines={1}>
                      Под настроение темы: {jamendoTags}
                    </Text>
                  ) : null}
                </View>
                <Pressable
                  onPress={handleRotateJamendo}
                  disabled={jamendoLoading}
                  style={[styles.rotateBtn, { borderColor: accent }]}
                >
                  <Ionicons name="shuffle" size={14} color={accent} />
                  <Text style={[styles.rotateText, { color: accent }]}>
                    Показать другие
                  </Text>
                </Pressable>
              </View>

              {jamendoLoading ? (
                <ActivityIndicator color={accent} style={{ marginVertical: 16 }} />
              ) : visibleJamendo.length > 0 ? (
                <FlatList
                  data={visibleJamendo}
                  keyExtractor={(item) => item.id}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => (
                    <TrackCard
                      title={item.name}
                      subtitle={item.artist_name}
                      imageUrl={item.image}
                      badge="Jamendo"
                      isActive={currentTrack?.id === `jamendo:${item.id}`}
                      onPress={() => void playJamendoTrack(item, visibleJamendo)}
                      onAdd={standalone ? () => void importJamendo(item) : undefined}
                      added={Boolean(importedJamendo[item.id])}
                    />
                  )}
                />
              ) : (
                <Text style={styles.emptyText}>
                  {standalone
                    ? "Треки Jamendo пока недоступны — проверьте подключение к интернету."
                    : "Треки Jamendo пока недоступны (проверьте JAMENDO_CLIENT_ID на сервере)."}
                </Text>
              )}
            </View>

            {genres.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Жанры</Text>
                <View style={styles.genresWrap}>
                  {genres.map((g) => {
                    const active = selectedGenre === g.genre;
                    return (
                      <Pressable
                        key={g.genre}
                        onPress={() => void handleSelectGenre(g.genre)}
                        style={[
                          styles.genreChip,
                          active && {
                            backgroundColor: hexWithAlpha(accent, 0.2),
                            borderColor: accent,
                          },
                        ]}
                      >
                        <Text
                          style={[
                            styles.genreText,
                            active && { color: accent },
                          ]}
                        >
                          {g.genre}
                        </Text>
                        <Text style={styles.genreCount}>{g.count}</Text>
                      </Pressable>
                    );
                  })}
                </View>

                {selectedGenre ? (
                  <View style={styles.genreResults}>
                    <Text style={styles.genreHeading}>
                      Жанр: {selectedGenre}
                    </Text>
                    {genreLoading ? (
                      <ActivityIndicator color={accent} style={{ marginVertical: 12 }} />
                    ) : genreTracks.length === 0 ? (
                      <Text style={styles.emptyText}>Треков не найдено</Text>
                    ) : (
                      genreTracks.map((t) => (
                        <TrackRow
                          key={t.id}
                          track={t}
                          queue={genreTracks}
                          onAddToPlaylist={(tr) => setPlaylistTrack(tr)}
                        />
                      ))
                    )}
                  </View>
                ) : null}
              </View>
            ) : null}
            {standalone ? (
              <Pressable
                accessibilityRole="button"
                onPress={() => useJamendoAccess.getState().show(true)}
                style={styles.standaloneHint}
              >
                <Ionicons name="key-outline" size={20} color={accent} />
                <Text style={styles.standaloneHintText}>
                  {ownKey ? "Jamendo: подключён ваш ключ" : "Свой доступ к Jamendo: договор напрямую и свой лимит"}
                </Text>
                <Ionicons name="chevron-forward" size={18} color={COLORS.textMuted} />
              </Pressable>
            ) : null}
          </>
        )}
      </ScrollView>

      <AddToPlaylistModal
        track={playlistTrack}
        onClose={() => setPlaylistTrack(null)}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  starRow: { flexDirection: "row", flexWrap: "wrap", gap: 8, paddingHorizontal: 16, marginBottom: 18 },
  starBtn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, maxWidth: "100%", paddingHorizontal: 14, borderRadius: 999, borderWidth: 1 },
  safe: {
    flex: 1,
    backgroundColor: COLORS.bg,
  },
  scroll: {
    paddingBottom: 24,
  },
  loader: {
    paddingVertical: 48,
    alignItems: "center",
  },
  error: {
    color: COLORS.danger,
    marginHorizontal: 16,
    marginBottom: 12,
    fontSize: 13,
  },
  section: {
    marginBottom: 22,
  },
  sectionHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    marginBottom: 10,
    gap: 10,
  },
  sectionTitle: {
    color: COLORS.text,
    fontSize: 19,
    fontWeight: "800",
    paddingHorizontal: 16,
    marginBottom: 10,
  },
  headTitle: {
    color: COLORS.text,
    fontSize: 19,
    fontWeight: "800",
  },
  sectionSub: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 2,
  },
  carousel: {
    paddingHorizontal: 16,
    gap: 12,
  },
  listBox: {
    paddingHorizontal: 6,
  },
  rotateBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
  },
  rotateText: {
    fontSize: 12,
    fontWeight: "700",
  },
  genresWrap: {
    flexDirection: "row",
    flexWrap: "wrap",
    paddingHorizontal: 16,
    gap: 8,
  },
  genreChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 12,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  genreText: {
    color: COLORS.text,
    fontSize: 13,
    fontWeight: "600",
  },
  genreCount: {
    color: COLORS.textDim,
    fontSize: 12,
  },
  genreResults: {
    marginTop: 12,
    paddingHorizontal: 6,
  },
  genreHeading: {
    color: COLORS.textMuted,
    fontSize: 13,
    fontWeight: "700",
    paddingHorizontal: 12,
    marginBottom: 6,
  },
  importMsg: {
    marginHorizontal: 16,
    marginBottom: 10,
    fontSize: 13,
    fontWeight: "700",
  },
  standaloneHint: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    marginHorizontal: 16,
    marginBottom: 18,
    padding: 12,
    borderRadius: 14,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  standaloneHintText: {
    flex: 1,
    color: COLORS.textMuted,
    fontSize: 13,
  },
  emptyText: {
    color: COLORS.textMuted,
    fontSize: 13,
    paddingHorizontal: 16,
  },
});
