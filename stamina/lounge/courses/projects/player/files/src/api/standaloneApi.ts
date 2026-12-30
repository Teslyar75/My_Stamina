/**
 * Standalone ("Автономный режим — без ПК") implementation of every API call.
 * Data lives on the phone (AsyncStorage + files in documentDirectory), music is
 * searched / streamed / imported directly from Jamendo.
 */
import type {
  AlbumPayload,
  TrackPayload,
  UploadResponse,
} from "./endpoints";
import { searchJamendoDirect } from "./jamendo";
import { LOCAL_ADMIN_USER } from "./standalone";
import {
  getData,
  getLocalActiveSkin,
  getLocalSkin,
  listLocalPresets,
  listLocalSkins,
  LOCAL_OWNER_ID,
  mutate,
  newId,
  nowIso,
  persistLocalFile,
  playlistWithTracks,
  setLocalActiveSkin,
  setLocalBannerOverride,
  withAlbumTracks,
} from "./standaloneStore";
import type {
  Album,
  AnimationType,
  AuthResponse,
  BannerSlot,
  ButtonStyle,
  CreatePlaylistPayload,
  GenreCount,
  HistoryItem,
  ImportJamendoPayload,
  JamendoDiscoverResponse,
  JamendoTrack,
  Playlist,
  SearchResponse,
  Skin,
  SkinBanners,
  Track,
  UpdatePlaylistPayload,
  UploadFileAsset,
  UserInfo,
} from "../types/api";

function notFound(what: string): Error {
  return new Error(`${what} не найден(о) в локальной библиотеке`);
}

function localTokens() {
  return { access_token: "standalone", refresh_token: "standalone", token_type: "Bearer", expires_in: 0 };
}

const byNewest = <T extends { created_at: string }>(a: T, b: T) =>
  (b.created_at || "").localeCompare(a.created_at || "");

function shuffled<T>(arr: T[]): T[] {
  const out = [...arr];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

export const localAuth = {
  me: async (): Promise<UserInfo> => ({ ...LOCAL_ADMIN_USER }),
  login: async (): Promise<AuthResponse> => ({ user: { ...LOCAL_ADMIN_USER }, tokens: localTokens() }),
  logout: async () => undefined,
};

export const localSongs = {
  list: async (params?: { limit?: number; offset?: number; genre?: string }): Promise<Track[]> => {
    const data = await getData();
    let list = [...data.tracks].sort(byNewest);
    if (params?.genre) {
      const g = params.genre.toLowerCase();
      list = list.filter((t) => (t.genre || "").toLowerCase() === g);
    }
    const offset = params?.offset ?? 0;
    const limit = params?.limit ?? list.length;
    return list.slice(offset, offset + limit);
  },
  featured: async (): Promise<Track[]> => shuffled((await getData()).tracks).slice(0, 6),
  madeForYou: async (): Promise<Track[]> => {
    const data = await getData();
    const liked = new Set(data.likedTrackIds);
    const fav = data.tracks.filter((t) => liked.has(t.id));
    const rest = shuffled(data.tracks.filter((t) => !liked.has(t.id)));
    return [...fav, ...rest].slice(0, 8);
  },
  trending: async (): Promise<Track[]> =>
    [...(await getData()).tracks]
      .sort((a, b) => (b.play_count || 0) - (a.play_count || 0) || byNewest(a, b))
      .slice(0, 10),
  browseByGenre: async (): Promise<GenreCount[]> => {
    const counts = new Map<string, number>();
    for (const t of (await getData()).tracks) {
      const g = t.genre || "Other";
      counts.set(g, (counts.get(g) || 0) + 1);
    }
    return [...counts.entries()]
      .map(([genre, count]) => ({ genre, count }))
      .sort((a, b) => b.count - a.count);
  },
  get: async (id: string): Promise<Track> => {
    const t = (await getData()).tracks.find((x) => x.id === id);
    if (!t) throw notFound("Трек");
    return t;
  },
};

export const localAlbums = {
  list: async (): Promise<Album[]> => {
    const data = await getData();
    return [...data.albums].sort(byNewest);
  },
  get: async (id: string): Promise<Album> => {
    const data = await getData();
    const a = data.albums.find((x) => x.id === id);
    if (!a) throw notFound("Альбом");
    return withAlbumTracks(a, data.tracks);
  },
};

export const localPlaylists = {
  listPublic: async (): Promise<Playlist[]> => localPlaylists.listMine(),
  listMine: async (): Promise<Playlist[]> => {
    const data = await getData();
    return [...data.playlists].sort(byNewest).map((p) => playlistWithTracks(data, p));
  },
  get: async (id: string): Promise<Playlist> => {
    const data = await getData();
    const p = data.playlists.find((x) => x.id === id);
    if (!p) throw notFound("Плейлист");
    return playlistWithTracks(data, p);
  },
  create: async (payload: CreatePlaylistPayload): Promise<Playlist> =>
    mutate((data) => {
      const now = nowIso();
      const pl: Playlist = {
        id: newId("local-playlist"),
        name: payload.name,
        description: payload.description || "",
        image_url: payload.image_url || "",
        owner_id: LOCAL_OWNER_ID,
        is_public: payload.is_public ?? false,
        created_at: now,
        updated_at: now,
      };
      data.playlists.unshift(pl);
      data.playlistTracks[pl.id] = [];
      return { ...pl, tracks: [] };
    }),
  update: async (id: string, payload: UpdatePlaylistPayload): Promise<Playlist> => {
    await mutate((data) => {
      const p = data.playlists.find((x) => x.id === id);
      if (!p) throw notFound("Плейлист");
      if (payload.name !== undefined) p.name = payload.name;
      if (payload.description !== undefined) p.description = payload.description;
      if (payload.image_url !== undefined) p.image_url = payload.image_url;
      if (payload.is_public !== undefined) p.is_public = payload.is_public;
      p.updated_at = nowIso();
    });
    return localPlaylists.get(id);
  },
  delete: async (id: string) => {
    await mutate((data) => {
      data.playlists = data.playlists.filter((p) => p.id !== id);
      delete data.playlistTracks[id];
    });
  },
  addTrack: async (playlistId: string, trackId: string) => {
    // A Jamendo preview that is not imported yet gets imported automatically.
    const realId = await ensureLocalTrackId(trackId);
    await mutate((data) => {
      if (!data.playlists.some((p) => p.id === playlistId)) throw notFound("Плейлист");
      const ids = data.playlistTracks[playlistId] || [];
      if (!ids.includes(realId)) ids.push(realId);
      data.playlistTracks[playlistId] = ids;
    });
  },
  removeTrack: async (playlistId: string, trackId: string) => {
    await mutate((data) => {
      data.playlistTracks[playlistId] = (data.playlistTracks[playlistId] || []).filter(
        (id) => id !== trackId
      );
    });
  },
};

/** Jamendo previews currently shown in the UI, keyed by "jamendo:<id>" — lets likes/playlists import them. */
const jamendoPreviewCache = new Map<string, JamendoTrack>();
export function rememberJamendoPreviews(list: JamendoTrack[]) {
  for (const jt of list) jamendoPreviewCache.set(`jamendo:${jt.id}`, jt);
}

function jamendoPreviewToPayload(jt: JamendoTrack): ImportJamendoPayload {
  return {
    jamendo_id: jt.id,
    title: jt.name,
    artist: jt.artist_name,
    duration: jt.duration,
    audio_url: jt.audio,
    image_url: jt.image,
    genre: jt.genre || "Jamendo",
    album_name: jt.album_name,
  };
}

/** Трек Jamendo, который ещё не в библиотеке: из текущих списков или из истории. */
function previewTrack(data: { history: HistoryItem[] }, trackId: string): Track | null {
  const jt = jamendoPreviewCache.get(trackId);
  if (!jt) return data.history.find((h) => h.track.id === trackId)?.track ?? null;
  return {
    id: trackId,
    title: jt.name,
    artist: jt.artist_name,
    album_id: null,
    duration: jt.duration,
    file_url: jt.audio,
    image_url: jt.image,
    genre: jt.genre || "Jamendo",
    play_count: 0,
    jamendo_id: jt.id,
    created_at: nowIso(),
  };
}

async function ensureLocalTrackId(trackId: string): Promise<string> {
  if (!trackId.startsWith("jamendo:")) return trackId;
  const data = await getData();
  const jid = trackId.slice("jamendo:".length);
  const existing = data.tracks.find((t) => t.jamendo_id === jid);
  if (existing) return existing.id;
  const preview = jamendoPreviewCache.get(trackId);
  const old = preview ? null : previewTrack(data, trackId);
  if (!preview && !old) throw new Error("Сначала добавьте трек Jamendo в библиотеку (+)");
  const imported = await localJamendo.importTrack(
    preview
      ? jamendoPreviewToPayload(preview)
      : { jamendo_id: jid, title: old!.title, artist: old!.artist, duration: old!.duration, audio_url: old!.file_url, image_url: old!.image_url, genre: old!.genre }
  );
  return imported.id;
}

export const localLibrary = {
  listLikes: async (): Promise<Track[]> => {
    const data = await getData();
    const byId = new Map(data.tracks.map((t) => [t.id, t]));
    return data.likedTrackIds.map((id) => byId.get(id)).filter((t): t is Track => Boolean(t));
  },
  likeTrack: async (trackId: string) => {
    const realId = await ensureLocalTrackId(trackId);
    await mutate((data) => {
      data.likedTrackIds = [realId, ...data.likedTrackIds.filter((id) => id !== realId)];
    });
  },
  unlikeTrack: async (trackId: string) => {
    await mutate((data) => {
      const jid = trackId.startsWith("jamendo:") ? trackId.slice("jamendo:".length) : null;
      const real = jid ? data.tracks.find((t) => t.jamendo_id === jid)?.id : trackId;
      data.likedTrackIds = data.likedTrackIds.filter((id) => id !== real);
    });
  },
  listSavedAlbums: async (): Promise<Album[]> => {
    const data = await getData();
    const byId = new Map(data.albums.map((a) => [a.id, a]));
    return data.savedAlbumIds.map((id) => byId.get(id)).filter((a): a is Album => Boolean(a));
  },
  saveAlbum: async (albumId: string) => {
    await mutate((data) => {
      data.savedAlbumIds = [albumId, ...data.savedAlbumIds.filter((id) => id !== albumId)];
    });
  },
  unsaveAlbum: async (albumId: string) => {
    await mutate((data) => {
      data.savedAlbumIds = data.savedAlbumIds.filter((id) => id !== albumId);
    });
  },
};

export const localPlayer = {
  recordPlay: async (trackId: string) => {
    await mutate((data) => {
      const t = data.tracks.find((x) => x.id === trackId) || previewTrack(data, trackId);
      if (!t) return;
      t.play_count = (t.play_count || 0) + 1;
      data.history = [
        { id: newId("local-history"), played_at: nowIso(), track: { ...t } },
        ...data.history.filter((h) => h.track.id !== trackId),
      ].slice(0, 50);
    });
  },
  history: async (limit = 50): Promise<HistoryItem[]> => (await getData()).history.slice(0, limit),
};

export const localSearch = {
  search: async (q: string): Promise<SearchResponse> => {
    const query = q.trim().toLowerCase();
    const data = await getData();
    const tracks = data.tracks.filter(
      (t) =>
        t.title.toLowerCase().includes(query) ||
        t.artist.toLowerCase().includes(query) ||
        (t.genre || "").toLowerCase().includes(query)
    );
    const albums = data.albums.filter(
      (a) => a.title.toLowerCase().includes(query) || a.artist.toLowerCase().includes(query)
    );
    const artistCounts = new Map<string, { count: number; image: string }>();
    for (const t of data.tracks) {
      if (!t.artist.toLowerCase().includes(query)) continue;
      const cur = artistCounts.get(t.artist) || { count: 0, image: t.image_url };
      cur.count += 1;
      artistCounts.set(t.artist, cur);
    }
    let jamendo: JamendoTrack[] = [];
    try {
      const remote = await searchJamendoDirect({ query: q, limit: 25 });
      const imported = new Set(data.tracks.map((t) => t.jamendo_id).filter(Boolean));
      jamendo = remote.filter((jt) => !imported.has(jt.id));
      rememberJamendoPreviews(jamendo);
    } catch {
      // offline: local results only
    }
    return {
      query: q,
      tracks,
      albums,
      artists: [...artistCounts.entries()].map(([name, v]) => ({
        name,
        track_count: v.count,
        image_url: v.image,
      })),
      jamendo,
    };
  },
};

export const localRecommendations = {
  get: async (limit = 12): Promise<Track[]> => shuffled((await getData()).tracks).slice(0, limit),
};

const SKIN_TAGS: Record<string, [string, string]> = {
  "Стандартный": ["pop rock indie electronic", "pop rock"],
  "Классический зелёный": ["pop rock indie electronic", "pop rock"],
  "Неоновая Ночь": ["electronic synthwave cyberpunk techno", "electronic"],
  "Ретро Волны": ["synthwave electronic retro 80s", "electronic"],
  "Минимализм": ["ambient minimal piano classical", "ambient"],
  "Космос": ["ambient electronic space soundtrack", "ambient electronic"],
  "Закат": ["chillout lounge downtempo acoustic", "chillout"],
  "Броня гения": ["rock electronic metal industrial", "rock"],
  "Ночной город": ["rock electronic alternative indie", "rock"],
  "Бейкер-стрит": ["classical jazz acoustic instrumental", "jazz"],
  "Викинги": ["folk epic ambient soundtrack", "folk"],
  "Старый замок": ["orchestral cinematic epic soundtrack", "orchestral"],
  "Звёздный флот": ["electronic space ambient soundtrack", "electronic"],
  "Менталист": ["jazz acoustic instrumental ambient", "jazz"],
  "Косплей": ["anime jpop electronic dance", "electronic"],
};

export const localJamendo = {
  search: async (params: { q?: string; tags?: string; limit?: number }): Promise<JamendoTrack[]> => {
    const list = await searchJamendoDirect({ query: params.q, tags: params.tags, limit: params.limit ?? 15 });
    rememberJamendoPreviews(list);
    return list;
  },
  discover: async (params?: { skin?: string; limit?: number }): Promise<JamendoDiscoverResponse> => {
    const skin = params?.skin || "Стандартный";
    const limit = params?.limit ?? 24;
    const [primary, fallback] = SKIN_TAGS[skin] || ["pop rock indie", "pop rock"];
    let tracks = await searchJamendoDirect({ tags: primary, limit, order: "popularity_week" });
    let tags = primary;
    if (tracks.length < Math.min(limit, 6)) {
      const more = await searchJamendoDirect({ tags: fallback, limit, order: "popularity_total" });
      const seen = new Set(tracks.map((t) => t.id));
      tracks = [...tracks, ...more.filter((t) => !seen.has(t.id))];
      tags = tracks.length ? primary : fallback;
    }
    tracks = tracks.slice(0, limit);
    rememberJamendoPreviews(tracks);
    return { skin, tags, tracks };
  },
  /** Popular Jamendo tracks (home section "Популярное в Jamendo"). */
  popular: async (limit = 24): Promise<JamendoTrack[]> => {
    const list = await searchJamendoDirect({ limit, order: "popularity_total" });
    rememberJamendoPreviews(list);
    return list;
  },
  importTrack: async (payload: ImportJamendoPayload): Promise<Track> =>
    mutate((data) => {
      const existing = data.tracks.find((t) => t.jamendo_id && t.jamendo_id === payload.jamendo_id);
      if (existing) return existing;

      let albumId: string | null = null;
      const albumName = (payload.album_name || "").trim();
      if (albumName) {
        let album = data.albums.find(
          (a) =>
            a.title.toLowerCase() === albumName.toLowerCase() &&
            a.artist.toLowerCase() === (payload.artist || "").toLowerCase()
        );
        if (!album) {
          album = {
            id: newId("local-album"),
            title: albumName,
            artist: payload.artist || "Jamendo",
            image_url: payload.image_url || "",
            release_year: new Date().getFullYear(),
            created_at: nowIso(),
          };
          data.albums.unshift(album);
        }
        albumId = album.id;
      }

      const track: Track = {
        id: newId("local-track"),
        title: payload.title,
        artist: payload.artist,
        album_id: albumId,
        duration: payload.duration || 0,
        file_url: payload.audio_url,
        image_url: payload.image_url || "",
        genre: payload.genre || "Jamendo",
        play_count: 0,
        jamendo_id: payload.jamendo_id,
        created_at: nowIso(),
      };
      data.tracks.unshift(track);
      return track;
    }),
};

export const localSkins = {
  listPresets: listLocalPresets,
  listAll: listLocalSkins,
  getActive: getLocalActiveSkin,
  get: async (id: string): Promise<Skin> => {
    const s = await getLocalSkin(id);
    if (!s) throw notFound("Скин");
    return s;
  },
  activate: setLocalActiveSkin,
  uploadBanner: async (skinId: string, slot: BannerSlot, file: UploadFileAsset): Promise<Skin> =>
    setLocalBannerOverride(skinId, slot, file.uri),
  resetBanner: async (skinId: string, slot: BannerSlot): Promise<Skin> =>
    setLocalBannerOverride(skinId, slot, null),
  createCustom: async (params: {
    name: string;
    description?: string;
    button_style: ButtonStyle;
    animation_type?: AnimationType;
    accent_color?: string;
    accent_secondary?: string;
    files: Partial<Record<BannerSlot, UploadFileAsset>>;
  }): Promise<Skin> => {
    const banners: SkinBanners = {};
    const slots: BannerSlot[] = ["home", "search", "library", "player"];
    for (const slot of slots) {
      const f = params.files[slot];
      if (f) banners[slot] = await persistLocalFile(f.uri, f.name || f.uri);
    }
    // Fill missing slots with the first provided image so every page has a banner.
    const first = slots.map((s) => banners[s]).find(Boolean);
    for (const slot of slots) if (!banners[slot] && first) banners[slot] = first;
    const now = nowIso();
    const skin: Skin = {
      id: newId("local-skin"),
      name: params.name,
      description: params.description || "",
      banner_url: banners.home || "",
      background_url: "",
      thumbnail_url: banners.home || null,
      button_style: params.button_style,
      accent_color: params.accent_color || "#1DB954",
      accent_secondary: params.accent_secondary || "#1ed760",
      animation_type: params.animation_type || "none",
      is_public: false,
      is_preset: false,
      banners,
      owner_id: LOCAL_OWNER_ID,
      created_at: now,
      updated_at: now,
    };
    await mutate((data) => {
      data.customSkins.unshift(skin);
    });
    return skin;
  },
  deleteCustom: async (id: string) => {
    await mutate((data) => {
      data.customSkins = data.customSkins.filter((s) => s.id !== id);
      delete data.skinBannerOverrides[id];
      if (data.activeSkinId === id) data.activeSkinId = null;
    });
  },
};

export const localAdmin = {
  createTrack: async (payload: TrackPayload): Promise<Track> => {
    const file = await persistLocalFile(payload.file_url, payload.file_url);
    const image = await persistLocalFile(payload.image_url, payload.image_url);
    return mutate((data) => {
      const t: Track = {
        id: newId("local-track"),
        title: payload.title,
        artist: payload.artist,
        album_id: payload.album_id || null,
        duration: payload.duration || 0,
        file_url: file,
        image_url: image,
        genre: payload.genre || "Other",
        play_count: 0,
        jamendo_id: null,
        created_at: nowIso(),
      };
      data.tracks.unshift(t);
      return t;
    });
  },
  updateTrack: async (id: string, payload: TrackPayload): Promise<Track> => {
    const file = await persistLocalFile(payload.file_url, payload.file_url);
    const image = await persistLocalFile(payload.image_url, payload.image_url);
    return mutate((data) => {
      const t = data.tracks.find((x) => x.id === id);
      if (!t) throw notFound("Трек");
      Object.assign(t, {
        title: payload.title,
        artist: payload.artist,
        album_id: payload.album_id || null,
        duration: payload.duration || 0,
        file_url: file,
        image_url: image,
        genre: payload.genre || "Other",
      });
      return { ...t };
    });
  },
  deleteTrack: async (id: string) => {
    await mutate((data) => {
      data.tracks = data.tracks.filter((t) => t.id !== id);
      data.likedTrackIds = data.likedTrackIds.filter((x) => x !== id);
      for (const pid of Object.keys(data.playlistTracks)) {
        data.playlistTracks[pid] = data.playlistTracks[pid].filter((x) => x !== id);
      }
      data.history = data.history.filter((h) => h.track.id !== id);
    });
  },
  createAlbum: async (payload: AlbumPayload): Promise<Album> => {
    const image = await persistLocalFile(payload.image_url, payload.image_url);
    return mutate((data) => {
      const a: Album = {
        id: newId("local-album"),
        title: payload.title,
        artist: payload.artist,
        image_url: image,
        release_year: payload.release_year,
        created_at: nowIso(),
      };
      data.albums.unshift(a);
      return a;
    });
  },
  updateAlbum: async (id: string, payload: AlbumPayload): Promise<Album> => {
    const image = await persistLocalFile(payload.image_url, payload.image_url);
    return mutate((data) => {
      const a = data.albums.find((x) => x.id === id);
      if (!a) throw notFound("Альбом");
      Object.assign(a, {
        title: payload.title,
        artist: payload.artist,
        image_url: image,
        release_year: payload.release_year,
      });
      return { ...a };
    });
  },
  deleteAlbum: async (id: string) => {
    await mutate((data) => {
      data.albums = data.albums.filter((a) => a.id !== id);
      data.savedAlbumIds = data.savedAlbumIds.filter((x) => x !== id);
      for (const t of data.tracks) if (t.album_id === id) t.album_id = null;
    });
  },
  upload: async (_kind: "image" | "audio", file: UploadFileAsset): Promise<UploadResponse> => {
    const uri = await persistLocalFile(file.uri, file.name || file.uri);
    return { url: uri, path: uri };
  },
};
