import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useRouter } from "expo-router";
import { SafeAreaView } from "react-native-safe-area-context";
import { jamendoApi, searchApi } from "../../src/api/endpoints";
import { usePlayerStore } from "../../src/store/usePlayerStore";
import { AddToPlaylistModal } from "../../src/components/AddToPlaylistModal";
import { JamendoNotice } from "../../src/components/JamendoAccessModal";
import { PageBanner } from "../../src/components/PageBanner";
import { TrackCard } from "../../src/components/TrackCard";
import { TrackRow } from "../../src/components/TrackRow";
import { useAuthStore } from "../../src/store/useAuthStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import type { JamendoTrack, SearchResponse, Track } from "../../src/types/api";
import { showAlert } from "../../src/utils/dialog";
import { extractApiError, getImageSource } from "../../src/utils/format";
import { COLORS, getSkinAccent } from "../../src/utils/theme";

export default function SearchScreen() {
  const router = useRouter();
  const serverOrigin = useAuthStore((s) => s.serverOrigin);
  const standalone = useAuthStore((s) => s.appMode === "standalone");
  const playJamendoTrack = usePlayerStore((s) => s.playJamendoTrack);
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const accent = getSkinAccent(activeSkin);

  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [playlistTrack, setPlaylistTrack] = useState<Track | null>(null);
  const [importedJamendo, setImportedJamendo] = useState<Record<string, boolean>>({});
  const [importingId, setImportingId] = useState<string | null>(null);

  useEffect(() => {
    const trimmed = query.trim();
    if (!trimmed) {
      setResults(null);
      setError(null);
      setLoading(false);
      return;
    }

    let stale = false; // ответ на прежний запрос не затирает новый
    const timer = setTimeout(() => {
      setLoading(true);
      setError(null);
      searchApi
        .search(trimmed)
        .then((res) => !stale && setResults(res))
        .catch((err) => !stale && setError(extractApiError(err, "Ошибка поиска")))
        .finally(() => !stale && setLoading(false));
    }, 350);

    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [query]);

  const importJamendo = async (jt: JamendoTrack) => {
    setImportingId(jt.id);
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
    } catch (err) {
      showAlert("Не удалось добавить трек", extractApiError(err, ""));
    } finally {
      setImportingId(null);
    }
  };

  const hasAny =
    results &&
    (results.tracks.length > 0 ||
      results.albums.length > 0 ||
      results.artists.length > 0 ||
      (results.jamendo?.length ?? 0) > 0);

  return (
    <SafeAreaView style={styles.safe} edges={["top"]}>
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <PageBanner
          slot="search"
          title="Поиск"
          subtitle="Треки, альбомы и исполнители"
        />

        <View style={styles.searchBar}>
          <Ionicons name="search" size={20} color={COLORS.textMuted} />
          <TextInput
            value={query}
            onChangeText={setQuery}
            placeholder="Трек, альбом или исполнитель"
            placeholderTextColor={COLORS.textDim}
            style={styles.searchInput}
            returnKeyType="search"
          />
          {query.length > 0 ? (
            <Pressable onPress={() => setQuery("")} hitSlop={8}>
              <Ionicons name="close-circle" size={19} color={COLORS.textMuted} />
            </Pressable>
          ) : null}
        </View>

        {standalone && query.trim() ? <JamendoNotice /> : null}

        {loading ? (
          <ActivityIndicator size="large" color={accent} style={{ marginTop: 32 }} />
        ) : error ? (
          <Text style={styles.error}>{error}</Text>
        ) : !query.trim() ? (
          <View style={styles.emptyBox}>
            <Ionicons name="musical-notes-outline" size={44} color={COLORS.textDim} />
            <Text style={styles.emptyTitle}>Начните поиск</Text>
            <Text style={styles.emptySub}>
              {standalone
                ? "Ищем в вашей библиотеке и в Jamendo"
                : "Найдём треки, альбомы и исполнителей в вашей медиатеке"}
            </Text>
          </View>
        ) : !hasAny ? (
          <View style={styles.emptyBox}>
            <Ionicons name="search-outline" size={44} color={COLORS.textDim} />
            <Text style={styles.emptyTitle}>Ничего не найдено</Text>
            <Text style={styles.emptySub}>Попробуйте изменить запрос</Text>
          </View>
        ) : (
          <>
            {results.artists.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Исполнители</Text>
                <FlatList
                  data={results.artists}
                  keyExtractor={(item) => item.name}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => {
                    const uri = getImageSource(item.image_url, serverOrigin);
                    return (
                      <Pressable
                        onPress={() => setQuery(item.name)}
                        style={styles.artistCard}
                      >
                        {uri ? (
                          <Image source={uri} style={styles.artistAvatar} />
                        ) : (
                          <View style={[styles.artistAvatar, styles.avatarFallback]}>
                            <Ionicons name="person" size={28} color={COLORS.textMuted} />
                          </View>
                        )}
                        <Text style={styles.artistName} numberOfLines={1}>
                          {item.name}
                        </Text>
                        <Text style={styles.artistCount}>
                          Треков: {item.track_count}
                        </Text>
                      </Pressable>
                    );
                  }}
                />
              </View>
            ) : null}

            {results.albums.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Альбомы</Text>
                <FlatList
                  data={results.albums}
                  keyExtractor={(item) => item.id}
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.carousel}
                  renderItem={({ item }) => (
                    <TrackCard
                      title={item.title}
                      subtitle={`${item.artist} • ${item.release_year}`}
                      imageUrl={item.image_url}
                      onPress={() => router.push(`/album/${item.id}`)}
                    />
                  )}
                />
              </View>
            ) : null}

            {standalone && results.jamendo && results.jamendo.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>Найдено в Jamendo</Text>
                <View style={styles.listBox}>
                  {results.jamendo.map((jt) => {
                    const uri = getImageSource(jt.image, serverOrigin);
                    const added = Boolean(importedJamendo[jt.id]);
                    return (
                      <View key={"jamendo-" + jt.id} style={styles.jamendoRow}>
                        <Pressable
                          style={styles.jamendoMain}
                          onPress={() => void playJamendoTrack(jt, results.jamendo)}
                        >
                          {uri ? (
                            <Image source={uri} style={styles.jamendoCover} />
                          ) : (
                            <View style={[styles.jamendoCover, styles.avatarFallback]}>
                              <Ionicons name="musical-notes" size={20} color={COLORS.textMuted} />
                            </View>
                          )}
                          <View style={{ flex: 1, minWidth: 0 }}>
                            <Text style={styles.jamendoTitle} numberOfLines={1}>{jt.name}</Text>
                            <Text style={styles.jamendoArtist} numberOfLines={1}>
                              {jt.artist_name} • Jamendo
                            </Text>
                          </View>
                          <Ionicons name="play-circle" size={24} color={accent} />
                        </Pressable>
                        <Pressable
                          disabled={added || importingId === jt.id}
                          onPress={() => void importJamendo(jt)}
                          style={[styles.importBtn, { borderColor: added ? COLORS.border : accent }]}
                        >
                          {importingId === jt.id ? (
                            <ActivityIndicator size="small" color={accent} />
                          ) : (
                            <>
                              <Ionicons
                                name={added ? "checkmark" : "add"}
                                size={15}
                                color={added ? COLORS.textMuted : accent}
                              />
                              <Text style={[styles.importBtnText, { color: added ? COLORS.textMuted : accent }]}>
                                {added ? "В библиотеке" : "В библиотеку"}
                              </Text>
                            </>
                          )}
                        </Pressable>
                      </View>
                    );
                  })}
                </View>
              </View>
            ) : null}

            {results.tracks.length > 0 ? (
              <View style={styles.section}>
                <Text style={styles.sectionTitle}>{standalone ? "В моей библиотеке" : "Треки"}</Text>
                <View style={styles.listBox}>
                  {results.tracks.map((track) => (
                    <TrackRow
                      key={track.id}
                      track={track}
                      queue={results.tracks}
                      onAddToPlaylist={(t) => setPlaylistTrack(t)}
                    />
                  ))}
                </View>
              </View>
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
  safe: {
    flex: 1,
    backgroundColor: COLORS.bg,
  },
  scroll: {
    paddingBottom: 24,
  },
  searchBar: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: COLORS.surface,
    marginHorizontal: 16,
    marginBottom: 16,
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 10,
    gap: 10,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  searchInput: {
    flex: 1,
    color: COLORS.text,
    fontSize: 15,
  },
  error: {
    color: COLORS.danger,
    marginHorizontal: 16,
    fontSize: 14,
  },
  emptyBox: {
    alignItems: "center",
    paddingHorizontal: 32,
    paddingVertical: 48,
    gap: 8,
  },
  emptyTitle: {
    color: COLORS.text,
    fontSize: 18,
    fontWeight: "700",
  },
  emptySub: {
    color: COLORS.textMuted,
    fontSize: 13,
    textAlign: "center",
  },
  section: {
    marginBottom: 20,
  },
  sectionTitle: {
    color: COLORS.text,
    fontSize: 18,
    fontWeight: "800",
    paddingHorizontal: 16,
    marginBottom: 10,
  },
  carousel: {
    paddingHorizontal: 16,
    gap: 12,
  },
  listBox: {
    paddingHorizontal: 6,
  },
  artistCard: {
    width: 112,
    alignItems: "center",
    backgroundColor: COLORS.surface,
    borderRadius: 14,
    padding: 10,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  artistAvatar: {
    width: 64,
    height: 64,
    borderRadius: 32,
    backgroundColor: COLORS.surfaceElevated,
    marginBottom: 8,
  },
  avatarFallback: {
    alignItems: "center",
    justifyContent: "center",
  },
  artistName: {
    color: COLORS.text,
    fontSize: 13,
    fontWeight: "700",
  },
  artistCount: {
    color: COLORS.textMuted,
    fontSize: 11,
    marginTop: 2,
  },
  jamendoRow: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: 6,
    paddingHorizontal: 10,
    gap: 8,
  },
  jamendoMain: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    minWidth: 0,
  },
  jamendoCover: {
    width: 46,
    height: 46,
    borderRadius: 8,
    backgroundColor: COLORS.surfaceElevated,
  },
  jamendoTitle: {
    color: COLORS.text,
    fontSize: 15,
    fontWeight: "600",
  },
  jamendoArtist: {
    color: COLORS.textMuted,
    fontSize: 12,
    marginTop: 2,
  },
  importBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 3,
    paddingHorizontal: 8,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
    minWidth: 40,
    justifyContent: "center",
  },
  importBtnText: {
    fontSize: 11,
    fontWeight: "700",
  },
});
