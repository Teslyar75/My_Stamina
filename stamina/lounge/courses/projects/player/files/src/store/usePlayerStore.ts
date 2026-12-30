import {
  createAudioPlayer,
  requestNotificationPermissionsAsync,
  setAudioModeAsync,
  type AudioPlayer,
  type AudioStatus,
} from "expo-audio";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { create } from "zustand";
import { getAccessTokenSync, getServerOrigin } from "../api/client";
import { playerApi } from "../api/endpoints";
import { isStandalone } from "../api/standalone";
import { postToHost } from "../integration/host";
import { useLibraryStore } from "./useLibraryStore";
import type { JamendoTrack, Track } from "../types/api";
import { bundledImageKey, resolveMediaUrl } from "../utils/format";
import { Asset } from "expo-asset";
import { BUNDLED_IMAGES } from "../data/bundledAssets";
import type { AudioMetadata } from "expo-audio";

export type RepeatMode = "off" | "all" | "one";

interface PlayerState {
  currentTrack: Track | null;
  queue: Track[];
  currentIndex: number;
  isPlaying: boolean;
  isLoading: boolean;
  positionMillis: number;
  durationMillis: number;
  shuffle: boolean;
  repeatMode: RepeatMode;
  error: string | null;

  playTrack: (track: Track, queue?: Track[]) => Promise<void>;
  playJamendoTrack: (track: JamendoTrack, list?: JamendoTrack[]) => Promise<void>;
  togglePlayPause: () => Promise<void>;
  next: (autoAdvance?: boolean) => Promise<void>;
  prev: () => Promise<void>;
  seekTo: (millis: number) => Promise<void>;
  toggleShuffle: () => void;
  cycleRepeat: () => void;
  playFromQueue: (index: number) => Promise<void>;
  stopAndClear: () => Promise<void>;
  /** Громкость в окне программы и в браузере; на телефоне — кнопками телефона. */
  volume: number;
  setVolume: (v: number) => void;
}

let activePlayer: AudioPlayer | null = null;
let activeSubscription: { remove: () => void } | null = null;
let audioModeConfigured = false;
let loadSequence = 0;

async function ensureAudioMode() {
  if (audioModeConfigured) return;
  try {
    await setAudioModeAsync({
      shouldPlayInBackground: true,
      playsInSilentMode: true,
      // Required by expo-audio for lock-screen / notification media controls,
      // which on Android keep playback alive in the background (foreground service).
      interruptionMode: "doNotMix",
      shouldRouteThroughEarpiece: false,
    });
    audioModeConfigured = true;
    try {
      // Android 13+: the media notification needs POST_NOTIFICATIONS.
      await requestNotificationPermissionsAsync();
    } catch {
      // ignore
    }
  } catch {
    // ignore on unsupported environments
  }
}

function lockScreenMetadata(track: Track): AudioMetadata {
  let artwork = resolveMediaUrl(track.image_url, getServerOrigin());
  const bundledKey = bundledImageKey(track.image_url);
  if (bundledKey) {
    try {
      // Bundled cover: hand the lock screen the local asset URI.
      const asset = Asset.fromModule(BUNDLED_IMAGES[bundledKey]);
      artwork = asset.localUri || asset.uri || artwork;
    } catch {
      // keep resolved url
    }
  }
  return {
    title: track.title,
    artist: track.artist,
    albumTitle: track.genre || "Мой проигрыватель",
    artworkUrl: artwork || undefined,
  };
}

const LOCK_SCREEN_OPTIONS = {
  showSeekForward: true,
  showSeekBackward: true,
  seekForwardIntervalSeconds: 10,
  seekBackwardIntervalSeconds: 10,
};

function activateLockScreen(player: AudioPlayer, track: Track) {
  try {
    player.setActiveForLockScreen(true, lockScreenMetadata(track), LOCK_SCREEN_OPTIONS);
  } catch {
    // Lock-screen controls are unavailable in Expo Go on some platforms / web.
  }
}

function releasePlayer(player: AudioPlayer | null, subscription: { remove: () => void } | null) {
  try {
    subscription?.remove();
  } catch {
    // ignore
  }
  if (!player) return;
  try {
    player.clearLockScreenControls();
  } catch {
    // ignore
  }
  try {
    player.pause();
  } catch {
    // ignore
  }
  try {
    player.remove();
  } catch {
    // ignore
  }
}

function releaseActivePlayer() {
  const player = activePlayer;
  const subscription = activeSubscription;
  activePlayer = null;
  activeSubscription = null;
  releasePlayer(player, subscription);
}

const toMillis = (seconds: number | undefined | null) =>
  Number.isFinite(seconds) ? Math.max(0, Math.round((seconds as number) * 1000)) : 0;

export function jamendoToTrack(jt: JamendoTrack): Track {
  return {
    id: `jamendo:${jt.id}`,
    title: jt.name,
    artist: jt.artist_name,
    album_id: null,
    duration: jt.duration,
    file_url: jt.audio,
    image_url: jt.image,
    genre: jt.genre || "Jamendo",
    play_count: 0,
    jamendo_id: jt.id,
    created_at: new Date().toISOString(),
  };
}

const VOLUME_KEY = "lobstars_volume";

export const usePlayerStore = create<PlayerState>((set, get) => {
  const loadAndPlayTrack = async (track: Track) => {
    const seq = ++loadSequence;
    postToHost("playing"); // программа остановит своё радио
    set({
      currentTrack: track,
      isLoading: true,
      isPlaying: false,
      positionMillis: 0,
      durationMillis: (track.duration || 0) * 1000,
      error: null,
    });

    await ensureAudioMode();

    if (seq !== loadSequence) return;

    releaseActivePlayer();

    const audioUrl = resolveMediaUrl(track.file_url, getServerOrigin());
    if (!audioUrl) {
      if (seq === loadSequence) {
        set({ isLoading: false, error: "Аудиофайл трека недоступен" });
      }
      return;
    }

    try {
      const onPlaybackStatusUpdate = (status: AudioStatus) => {
        if (seq !== loadSequence) return;
        if (status.error) {
          set({ isLoading: false, isPlaying: false, error: status.error });
          return;
        }
        set({
          isPlaying: status.playing,
          isLoading: !status.isLoaded || (status.isBuffering && !status.playing),
          positionMillis: toMillis(status.currentTime),
          durationMillis: status.duration
            ? toMillis(status.duration)
            : (track.duration || 0) * 1000,
        });
        if (status.didJustFinish && !status.loop) {
          void get().next(true);
        }
      };

      const player = createAudioPlayer(
        { uri: audioUrl },
        { updateInterval: 500 }
      );
      const subscription = player.addListener(
        "playbackStatusUpdate",
        onPlaybackStatusUpdate
      );

      if (seq !== loadSequence) {
        releasePlayer(player, subscription);
        return;
      }

      player.volume = get().volume;
      activePlayer = player;
      activeSubscription = subscription;
      activateLockScreen(player, track);
      player.play();
      set({ isPlaying: true, isLoading: false });

      if (isStandalone() || (getAccessTokenSync() && !track.id.startsWith("jamendo:"))) {
        playerApi
          .recordPlay(track.id)
          .then(() => useLibraryStore.getState().refreshHistory())
          .catch(() => {});
      }
    } catch (err) {
      if (seq === loadSequence) {
        set({
          isLoading: false,
          isPlaying: false,
          error: err instanceof Error ? err.message : "Ошибка воспроизведения",
        });
      }
    }
  };

  return {
    currentTrack: null,
    queue: [],
    currentIndex: -1,
    isPlaying: false,
    isLoading: false,
    positionMillis: 0,
    durationMillis: 0,
    shuffle: false,
    repeatMode: "off",
    error: null,
    volume: 1,

    setVolume: (v) => {
      const volume = Math.max(0, Math.min(1, v));
      if (activePlayer) activePlayer.volume = volume;
      set({ volume });
      void AsyncStorage.setItem(VOLUME_KEY, String(volume)).catch(() => undefined);
    },

    playTrack: async (track: Track, queue?: Track[]) => {
      const nextQueue = queue && queue.length > 0 ? queue : [track];
      const idx = Math.max(
        0,
        nextQueue.findIndex((t) => t.id === track.id)
      );
      set({ queue: nextQueue, currentIndex: idx });
      await loadAndPlayTrack(nextQueue[idx]);
    },

    playJamendoTrack: async (track: JamendoTrack, list?: JamendoTrack[]) => {
      const mapped = jamendoToTrack(track);
      const mappedQueue = list && list.length > 0 ? list.map(jamendoToTrack) : [mapped];
      await get().playTrack(mapped, mappedQueue);
    },

    togglePlayPause: async () => {
      const { currentTrack } = get();
      if (!currentTrack) return;
      if (!activePlayer) {
        await loadAndPlayTrack(currentTrack);
        return;
      }
      try {
        activateLockScreen(activePlayer, currentTrack);
        if (activePlayer.playing) {
          activePlayer.pause();
          set({ isPlaying: false });
        } else {
          postToHost("playing");
          activePlayer.play();
          set({ isPlaying: true });
        }
      } catch {
        await loadAndPlayTrack(currentTrack);
      }
    },

    next: async (autoAdvance = false) => {
      const { queue, currentIndex, shuffle, repeatMode, currentTrack } = get();
      if (queue.length === 0) return;

      if (autoAdvance && repeatMode === "one" && currentTrack) {
        if (activePlayer) {
          try {
            await activePlayer.seekTo(0);
            activePlayer.play();
            set({ isPlaying: true, positionMillis: 0 });
            return;
          } catch {
            // fallback to reload
          }
        }
        await loadAndPlayTrack(currentTrack);
        return;
      }

      let nextIndex = currentIndex + 1;
      if (shuffle && queue.length > 1) {
        let candidate = currentIndex;
        while (candidate === currentIndex) {
          candidate = Math.floor(Math.random() * queue.length);
        }
        nextIndex = candidate;
      } else if (nextIndex >= queue.length) {
        if (repeatMode === "all" || !autoAdvance) {
          nextIndex = 0;
        } else {
          set({ isPlaying: false });
          return;
        }
      }

      set({ currentIndex: nextIndex });
      await loadAndPlayTrack(queue[nextIndex]);
    },

    prev: async () => {
      const { queue, currentIndex, positionMillis } = get();
      if (queue.length === 0) return;

      if (positionMillis > 3500 && activePlayer) {
        try {
          await activePlayer.seekTo(0);
          set({ positionMillis: 0 });
          return;
        } catch {
          // ignore
        }
      }

      const prevIndex = currentIndex <= 0 ? queue.length - 1 : currentIndex - 1;
      set({ currentIndex: prevIndex });
      await loadAndPlayTrack(queue[prevIndex]);
    },

    seekTo: async (millis: number) => {
      if (!activePlayer) return;
      const clamped = Math.max(0, Math.min(millis, get().durationMillis || millis));
      set({ positionMillis: clamped });
      try {
        await activePlayer.seekTo(clamped / 1000);
      } catch {
        // ignore
      }
    },

    toggleShuffle: () => set((s) => ({ shuffle: !s.shuffle })),

    cycleRepeat: () =>
      set((s) => ({
        repeatMode:
          s.repeatMode === "off" ? "all" : s.repeatMode === "all" ? "one" : "off",
      })),

    playFromQueue: async (index: number) => {
      const { queue } = get();
      if (index < 0 || index >= queue.length) return;
      set({ currentIndex: index });
      await loadAndPlayTrack(queue[index]);
    },

    stopAndClear: async () => {
      loadSequence++;
      releaseActivePlayer();
      set({
        currentTrack: null,
        queue: [],
        currentIndex: -1,
        isPlaying: false,
        isLoading: false,
        positionMillis: 0,
        durationMillis: 0,
        error: null,
      });
    },
  };
});

void AsyncStorage.getItem(VOLUME_KEY)
  .then((v) => {
    if (v !== null && Number.isFinite(Number(v))) usePlayerStore.setState({ volume: Math.max(0, Math.min(1, Number(v))) });
  })
  .catch(() => undefined);
