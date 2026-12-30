import React, { useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Modal,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { useLibraryStore } from "../store/useLibraryStore";
import { useSkinStore } from "../store/useSkinStore";
import type { Track } from "../types/api";
import { extractApiError } from "../utils/format";
import { COLORS, getSkinAccent } from "../utils/theme";

interface AddToPlaylistModalProps {
  track: Track | null;
  onClose: () => void;
}

export function AddToPlaylistModal({ track, onClose }: AddToPlaylistModalProps) {
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const playlists = useLibraryStore((s) => s.playlists);
  const addTrackToPlaylist = useLibraryStore((s) => s.addTrackToPlaylist);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const accent = getSkinAccent(activeSkin);

  const handlePick = async (playlistId: string, playlistName: string) => {
    if (!track) return;
    setBusyId(playlistId);
    setMessage(null);
    try {
      await addTrackToPlaylist(playlistId, track.id);
      setMessage(`Добавлено в «${playlistName}»`);
      setTimeout(() => {
        setMessage(null);
        onClose();
      }, 700);
    } catch (err) {
      setMessage(extractApiError(err, "Не удалось добавить трек"));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <Modal visible={Boolean(track)} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Text style={styles.title}>Добавить в плейлист</Text>
              {track ? (
                <Text style={styles.subtitle} numberOfLines={1}>
                  {track.title} — {track.artist}
                </Text>
              ) : null}
            </View>
            <Pressable onPress={onClose} hitSlop={8}>
              <Ionicons name="close" size={24} color={COLORS.textMuted} />
            </Pressable>
          </View>

          {message ? (
            <Text style={[styles.message, { color: accent }]}>{message}</Text>
          ) : null}

          {playlists.length === 0 ? (
            <Text style={styles.empty}>
              У вас пока нет плейлистов. Создайте плейлист на вкладке «Библиотека».
            </Text>
          ) : (
            <FlatList
              data={playlists}
              keyExtractor={(item) => item.id}
              style={{ maxHeight: 320 }}
              renderItem={({ item }) => (
                <Pressable
                  onPress={() => void handlePick(item.id, item.name)}
                  disabled={busyId !== null}
                  style={styles.item}
                >
                  <Ionicons name="list" size={20} color={accent} />
                  <Text style={styles.itemText} numberOfLines={1}>
                    {item.name}
                  </Text>
                  {busyId === item.id ? (
                    <ActivityIndicator size="small" color={accent} />
                  ) : (
                    <Ionicons name="add" size={20} color={COLORS.textMuted} />
                  )}
                </Pressable>
              )}
            />
          )}
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.7)",
    justifyContent: "flex-end",
  },
  card: {
    backgroundColor: COLORS.surface,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 20,
    borderTopWidth: 1,
    borderColor: COLORS.border,
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 14,
    gap: 10,
  },
  title: {
    color: COLORS.text,
    fontSize: 18,
    fontWeight: "800",
  },
  subtitle: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginTop: 2,
  },
  message: {
    fontSize: 13,
    fontWeight: "600",
    marginBottom: 10,
  },
  empty: {
    color: COLORS.textMuted,
    fontSize: 14,
    paddingVertical: 18,
  },
  item: {
    flexDirection: "row",
    alignItems: "center",
    paddingVertical: 12,
    paddingHorizontal: 10,
    borderRadius: 12,
    backgroundColor: COLORS.surfaceElevated,
    marginBottom: 8,
    gap: 10,
  },
  itemText: {
    flex: 1,
    color: COLORS.text,
    fontSize: 15,
    fontWeight: "600",
  },
});
