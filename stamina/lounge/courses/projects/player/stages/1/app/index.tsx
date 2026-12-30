import React from "react";
import { StyleSheet, Text, View } from "react-native";

export default function FirstScreen() {
  return (
    <View style={styles.screen}>
      <Text style={styles.title}>Мой проигрыватель</Text>
      <Text style={styles.note}>Экран открылся — всё готово к работе.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, alignItems: "center", justifyContent: "center", gap: 12, backgroundColor: "#09090e" },
  title: { color: "#1db954", fontSize: 28, fontWeight: "700" },
  note: { color: "#9a9ab0", fontSize: 16 },
});
