import React, { useEffect, useState } from "react";
import { Button, FlatList, StyleSheet, Text, TextInput, View } from "react-native";
import { checkJamendoKey, searchJamendoDirect, type JamendoDirectTrack } from "../src/api/jamendo";
import { jamendoClientId, PROBLEM_TEXT, useJamendoAccess } from "../src/api/jamendoKey";
import { cleanClientId } from "../src/utils/text";

export default function JamendoScreen() {
  const [key, setKey] = useState("");
  const [query, setQuery] = useState("");
  const [note, setNote] = useState("");
  const [tracks, setTracks] = useState<JamendoDirectTrack[]>([]);
  const saveKey = useJamendoAccess((s) => s.save);

  useEffect(() => {
    void jamendoClientId().then(setKey);
  }, []);

  const connect = async () => {
    const id = cleanClientId(key);
    const problem = id ? await checkJamendoKey(id) : "invalid";
    if (!problem) await saveKey(id);
    setNote(!problem ? "Ключ работает" : problem === "network" ? "Нет связи с Jamendo" : PROBLEM_TEXT[problem]);
  };

  const search = async () => {
    setNote("Ищу…");
    try {
      const found = await searchJamendoDirect({ query });
      setTracks(found);
      setNote(`Найдено: ${found.length}`);
    } catch (e) {
      setNote(e instanceof Error ? e.message : "Не получилось");
    }
  };

  return (
    <View style={styles.screen}>
      <TextInput style={styles.input} value={key} onChangeText={setKey} placeholder="Client ID" placeholderTextColor="#68687d" />
      <Button title="Подключить ключ" onPress={connect} />
      <TextInput style={styles.input} value={query} onChangeText={setQuery} placeholder="Что найти" placeholderTextColor="#68687d" />
      <Button title="Искать" onPress={search} />
      <Text style={styles.note}>{note}</Text>
      <FlatList
        data={tracks}
        keyExtractor={(t) => t.id}
        renderItem={({ item }) => <Text style={styles.track}>{`${item.name} — ${item.artist_name}`}</Text>}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, paddingTop: 56, gap: 10, backgroundColor: "#09090e" },
  input: { color: "#f5f5f7", backgroundColor: "#1a1a26", borderRadius: 10, padding: 12 },
  note: { color: "#9a9ab0" },
  track: { color: "#f5f5f7", paddingVertical: 10 },
});
