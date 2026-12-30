import React, { useEffect, useState } from "react";
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from "react-native";
import { searchJamendoDirect, type JamendoDirectTrack } from "../src/api/jamendo";
import { initAppMode } from "../src/api/standalone";
import { useLibraryStore } from "../src/store/useLibraryStore";
import { usePlayerStore } from "../src/store/usePlayerStore";
import { formatMillis } from "../src/utils/format";

export default function ListenScreen() {
  const [query, setQuery] = useState("");
  const [tracks, setTracks] = useState<JamendoDirectTrack[]>([]);
  const [problem, setProblem] = useState("");
  const player = usePlayerStore();
  const history = useLibraryStore((s) => s.history);

  useEffect(() => {
    void initAppMode().then(() => useLibraryStore.getState().loadLibrary());
  }, []);

  useEffect(() => {
    let stale = false;
    const timer = setTimeout(() => {
      searchJamendoDirect({ query })
        .then((found) => !stale && (setTracks(found), setProblem("")))
        .catch((e) => !stale && setProblem(e instanceof Error ? e.message : "Не получилось"));
    }, 350);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <View style={styles.screen}>
      <TextInput style={styles.input} value={query} onChangeText={setQuery} placeholder="Что найти" placeholderTextColor="#68687d" />
      {problem ? <Text style={styles.note}>{problem}</Text> : null}
      <FlatList
        data={tracks}
        keyExtractor={(t) => t.id}
        renderItem={({ item }) => (
          <Pressable onPress={() => void player.playJamendoTrack(item, tracks)}>
            <Text style={styles.track}>{`${item.name} — ${item.artist_name}`}</Text>
          </Pressable>
        )}
      />
      {player.currentTrack ? (
        <View style={styles.bar}>
          <Text style={styles.track}>{player.currentTrack.title}</Text>
          <Text style={styles.note}>
            {`${formatMillis(player.positionMillis)} / ${formatMillis(player.durationMillis)} · прослушано: ${history.length}`}
          </Text>
          <View style={styles.row}>
            <Pressable onPress={() => void player.prev()}><Text style={styles.key}>⏮</Text></Pressable>
            <Pressable onPress={() => void player.togglePlayPause()}>
              <Text style={styles.key}>{player.isPlaying ? "❚❚" : "▶"}</Text>
            </Pressable>
            <Pressable onPress={() => void player.next()}><Text style={styles.key}>⏭</Text></Pressable>
          </View>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, paddingTop: 56, gap: 10, backgroundColor: "#09090e" },
  input: { color: "#f5f5f7", backgroundColor: "#1a1a26", borderRadius: 10, padding: 12 },
  note: { color: "#9a9ab0" },
  track: { color: "#f5f5f7", paddingVertical: 8 },
  bar: { backgroundColor: "#12121a", borderRadius: 14, padding: 14 },
  row: { flexDirection: "row", gap: 36, justifyContent: "center" },
  key: { color: "#1db954", fontSize: 28 },
});
