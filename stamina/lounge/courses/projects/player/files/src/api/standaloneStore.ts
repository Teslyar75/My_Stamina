import AsyncStorage from "@react-native-async-storage/async-storage";
import * as FileSystem from "expo-file-system/legacy";
import { PRESET_SKINS } from "../data/bundledAssets";
import { keepWebFile, loadWebFiles } from "../utils/webFiles";
import type {
  Album,
  BannerSlot,
  HistoryItem,
  Playlist,
  Skin,
  SkinBanners,
  Track,
} from "../types/api";

const DATA_KEY = "lobstars_standalone_data_v1";
export const LOCAL_OWNER_ID = "local-admin";

export interface StandaloneData {
  tracks: Track[];
  albums: Album[];
  playlists: Playlist[];
  /** playlist id -> ordered track ids */
  playlistTracks: Record<string, string[]>;
  likedTrackIds: string[];
  savedAlbumIds: string[];
  /** user-created skins */
  customSkins: Skin[];
  /** per-skin banner overrides (works for presets too) */
  skinBannerOverrides: Record<string, SkinBanners>;
  activeSkinId: string | null;
  history: HistoryItem[];
}

function emptyData(): StandaloneData {
  return {
    tracks: [],
    albums: [],
    playlists: [],
    playlistTracks: {},
    likedTrackIds: [],
    savedAlbumIds: [],
    customSkins: [],
    skinBannerOverrides: {},
    activeSkinId: null,
    history: [],
  };
}

let cache: StandaloneData | null = null;
let loading: Promise<StandaloneData> | null = null;
let writeChain: Promise<void> = Promise.resolve();

export function newId(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 9)}`;
}

export function nowIso(): string {
  return new Date().toISOString();
}

async function load(): Promise<StandaloneData> {
  if (cache) return cache;
  if (!loading) {
    loading = (async () => {
      let data = emptyData();
      await loadWebFiles();
      try {
        const raw = await AsyncStorage.getItem(DATA_KEY);
        if (raw) {
          const parsed = JSON.parse(raw) as Partial<StandaloneData>;
          data = { ...emptyData(), ...parsed };
        }
      } catch {
        // corrupted storage -> start fresh
      }
      cache = data;
      return data;
    })();
  }
  return loading;
}

async function persist(): Promise<void> {
  const snapshot = JSON.stringify(cache ?? emptyData());
  writeChain = writeChain
    .catch(() => undefined)
    .then(() => AsyncStorage.setItem(DATA_KEY, snapshot))
    .catch(() => undefined);
  await writeChain;
}

export async function getData(): Promise<StandaloneData> {
  return load();
}

/** Mutate the local DB and persist it. Mutations are serialized. */
let mutationChain: Promise<unknown> = Promise.resolve();
export function mutate<T>(fn: (data: StandaloneData) => T | Promise<T>): Promise<T> {
  const run = mutationChain.then(async () => {
    const data = await load();
    const result = await fn(data);
    await persist();
    return result;
  });
  mutationChain = run.catch(() => undefined);
  return run;
}

/**
 * Copies a picked gallery/document file into the app's document directory so it
 * survives cache cleanups. Returns a stable file:// URI (or the original URI).
 */
export async function persistLocalFile(uri: string, nameHint = "file"): Promise<string> {
  if (/^(blob|data):/i.test(uri)) return keepWebFile(uri, newId("media"));
  if (!uri || !/^(file|content):\/\//i.test(uri)) return uri;
  try {
    const base = FileSystem.documentDirectory;
    if (!base) return uri;
    const dir = `${base}lobstars-media/`;
    const info = await FileSystem.getInfoAsync(dir);
    if (!info.exists) {
      await FileSystem.makeDirectoryAsync(dir, { intermediates: true });
    }
    if (uri.startsWith(dir)) return uri;
    const extMatch = /\.([a-zA-Z0-9]{2,5})(?:\?|$)/.exec(nameHint) || /\.([a-zA-Z0-9]{2,5})(?:\?|$)/.exec(uri);
    const ext = extMatch ? extMatch[1].toLowerCase() : "jpg";
    const dest = `${dir}${newId("media")}.${ext}`;
    await FileSystem.copyAsync({ from: uri, to: dest });
    return dest;
  } catch {
    return uri;
  }
}

// ---------- skins ----------

function cloneSkin(s: Skin): Skin {
  return { ...s, banners: { ...(s.banners || {}) }, custom_banners: { ...(s.custom_banners || {}) } };
}

export function applyOverrides(skin: Skin, overrides: Record<string, SkinBanners>): Skin {
  const out = cloneSkin(skin);
  const ov = overrides[skin.id];
  if (ov && Object.keys(ov).length > 0) {
    out.custom_banners = { ...ov };
    out.banners = { ...out.banners, ...ov };
    if (ov.home) out.banner_url = ov.home;
  }
  return out;
}

export async function listLocalSkins(): Promise<Skin[]> {
  const data = await load();
  const presets = PRESET_SKINS.map((s) => applyOverrides(s, data.skinBannerOverrides));
  const customs = data.customSkins.map((s) => applyOverrides(s, data.skinBannerOverrides));
  return [...presets, ...customs];
}

export async function listLocalPresets(): Promise<Skin[]> {
  return PRESET_SKINS.map(cloneSkin);
}

export async function getLocalSkin(id: string): Promise<Skin | null> {
  const all = await listLocalSkins();
  return all.find((s) => s.id === id) || null;
}

export async function getLocalActiveSkin(): Promise<Skin> {
  const data = await load();
  const all = await listLocalSkins();
  return (
    (data.activeSkinId && all.find((s) => s.id === data.activeSkinId)) ||
    all.find((s) => s.name === "Стандартный") ||
    all[0]
  );
}

export async function setLocalActiveSkin(id: string): Promise<Skin> {
  await mutate((data) => {
    data.activeSkinId = id;
  });
  const skin = await getLocalSkin(id);
  if (!skin) throw new Error("Скин не найден");
  return skin;
}

export async function setLocalBannerOverride(
  skinId: string,
  slot: BannerSlot,
  uri: string | null
): Promise<Skin> {
  const stored = uri ? await persistLocalFile(uri, uri) : null;
  await mutate((data) => {
    const ov = { ...(data.skinBannerOverrides[skinId] || {}) };
    if (stored) ov[slot] = stored;
    else delete ov[slot];
    data.skinBannerOverrides[skinId] = ov;
  });
  const skin = await getLocalSkin(skinId);
  if (!skin) throw new Error("Скин не найден");
  return skin;
}

// ---------- tracks / albums helpers ----------

export function withAlbumTracks(album: Album, tracks: Track[]): Album {
  return { ...album, tracks: tracks.filter((t) => t.album_id === album.id) };
}

export function playlistWithTracks(data: StandaloneData, pl: Playlist): Playlist {
  const ids = data.playlistTracks[pl.id] || [];
  const byId = new Map(data.tracks.map((t) => [t.id, t]));
  const tracks = ids.map((id) => byId.get(id)).filter((t): t is Track => Boolean(t));
  return { ...pl, tracks, image_url: pl.image_url || tracks[0]?.image_url || "" };
}
