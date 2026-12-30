import { apiClient } from "./client";
import { isStandalone } from "./standalone";
import * as local from "./standaloneApi";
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
  TokenPair,
  Track,
  UpdatePlaylistPayload,
  UploadFileAsset,
  UserInfo,
} from "../types/api";

export const authApi = {
  register: async (payload: { email: string; password: string; username?: string }) => {
    if (isStandalone()) return local.localAuth.login();
    const { data } = await apiClient.post<AuthResponse>("/auth/register", payload);
    return data;
  },
  login: async (payload: { email: string; password: string }) => {
    if (isStandalone()) return local.localAuth.login();
    const { data } = await apiClient.post<AuthResponse>("/auth/login", payload);
    return data;
  },
  refresh: async (refresh_token: string) => {
    if (isStandalone()) return local.localAuth.login().then((r) => r.tokens);
    const { data } = await apiClient.post<TokenPair>("/auth/refresh", { refresh_token });
    return data;
  },
  logout: async () => {
    if (isStandalone()) return local.localAuth.logout();
    await apiClient.post("/auth/logout");
  },
  me: async () => {
    if (isStandalone()) return local.localAuth.me();
    const { data } = await apiClient.get<UserInfo>("/auth/me");
    return data;
  },
};

export const songsApi = {
  list: async (params?: { limit?: number; offset?: number; genre?: string }) => {
    if (isStandalone()) return local.localSongs.list(params);
    const { data } = await apiClient.get<Track[]>("/songs", { params });
    return data;
  },
  featured: async () => {
    if (isStandalone()) return local.localSongs.featured();
    const { data } = await apiClient.get<Track[]>("/songs/featured");
    return data;
  },
  madeForYou: async () => {
    if (isStandalone()) return local.localSongs.madeForYou();
    const { data } = await apiClient.get<Track[]>("/songs/made-for-you");
    return data;
  },
  trending: async () => {
    if (isStandalone()) return local.localSongs.trending();
    const { data } = await apiClient.get<Track[]>("/songs/trending");
    return data;
  },
  browseByGenre: async () => {
    if (isStandalone()) return local.localSongs.browseByGenre();
    const { data } = await apiClient.get<GenreCount[]>("/songs/browse-by-genre");
    return data;
  },
  get: async (id: string) => {
    if (isStandalone()) return local.localSongs.get(id);
    const { data } = await apiClient.get<Track>(`/songs/${id}`);
    return data;
  },
};

export const albumsApi = {
  list: async () => {
    if (isStandalone()) return local.localAlbums.list();
    const { data } = await apiClient.get<Album[]>("/albums");
    return data;
  },
  get: async (id: string) => {
    if (isStandalone()) return local.localAlbums.get(id);
    const { data } = await apiClient.get<Album>(`/albums/${id}`);
    return data;
  },
};

export const playlistsApi = {
  listPublic: async () => {
    if (isStandalone()) return local.localPlaylists.listPublic();
    const { data } = await apiClient.get<Playlist[]>("/playlists");
    return data;
  },
  listMine: async () => {
    if (isStandalone()) return local.localPlaylists.listMine();
    const { data } = await apiClient.get<Playlist[]>("/playlists/me");
    return data;
  },
  get: async (id: string) => {
    if (isStandalone()) return local.localPlaylists.get(id);
    const { data } = await apiClient.get<Playlist>(`/playlists/${id}`);
    return data;
  },
  create: async (payload: CreatePlaylistPayload) => {
    if (isStandalone()) return local.localPlaylists.create(payload);
    const { data } = await apiClient.post<Playlist>("/playlists", payload);
    return data;
  },
  update: async (id: string, payload: UpdatePlaylistPayload) => {
    if (isStandalone()) return local.localPlaylists.update(id, payload);
    const { data } = await apiClient.put<Playlist>(`/playlists/${id}`, payload);
    return data;
  },
  delete: async (id: string) => {
    if (isStandalone()) return local.localPlaylists.delete(id);
    await apiClient.delete(`/playlists/${id}`);
  },
  addTrack: async (playlistId: string, trackId: string) => {
    if (isStandalone()) return local.localPlaylists.addTrack(playlistId, trackId);
    await apiClient.post(`/playlists/${playlistId}/tracks`, { track_id: trackId });
  },
  removeTrack: async (playlistId: string, trackId: string) => {
    if (isStandalone()) return local.localPlaylists.removeTrack(playlistId, trackId);
    await apiClient.delete(`/playlists/${playlistId}/tracks/${trackId}`);
  },
};

export const libraryApi = {
  listLikes: async () => {
    if (isStandalone()) return local.localLibrary.listLikes();
    const { data } = await apiClient.get<Track[]>("/library/likes");
    return data;
  },
  likeTrack: async (trackId: string) => {
    if (isStandalone()) return local.localLibrary.likeTrack(trackId);
    await apiClient.post(`/library/likes/${trackId}`);
  },
  unlikeTrack: async (trackId: string) => {
    if (isStandalone()) return local.localLibrary.unlikeTrack(trackId);
    await apiClient.delete(`/library/likes/${trackId}`);
  },
  listSavedAlbums: async () => {
    if (isStandalone()) return local.localLibrary.listSavedAlbums();
    const { data } = await apiClient.get<Album[]>("/library/albums");
    return data;
  },
  saveAlbum: async (albumId: string) => {
    if (isStandalone()) return local.localLibrary.saveAlbum(albumId);
    await apiClient.post(`/library/albums/${albumId}`);
  },
  unsaveAlbum: async (albumId: string) => {
    if (isStandalone()) return local.localLibrary.unsaveAlbum(albumId);
    await apiClient.delete(`/library/albums/${albumId}`);
  },
};

export const playerApi = {
  recordPlay: async (trackId: string) => {
    if (isStandalone()) return local.localPlayer.recordPlay(trackId);
    await apiClient.post("/player/play", { track_id: trackId });
  },
  history: async (limit = 50) => {
    if (isStandalone()) return local.localPlayer.history(limit);
    const { data } = await apiClient.get<HistoryItem[]>("/player/history", { params: { limit } });
    return data;
  },
};

export const searchApi = {
  search: async (q: string) => {
    if (isStandalone()) return local.localSearch.search(q);
    const { data } = await apiClient.get<SearchResponse>("/search", { params: { q } });
    return data;
  },
};

export const recommendationsApi = {
  get: async (limit = 12) => {
    if (isStandalone()) return local.localRecommendations.get(limit);
    const { data } = await apiClient.get<Track[]>("/recommendations", { params: { limit } });
    return data;
  },
};

export const skinsApi = {
  listPresets: async () => {
    if (isStandalone()) return local.localSkins.listPresets();
    const { data } = await apiClient.get<Skin[]>("/skins/presets");
    return data;
  },
  listAll: async () => {
    if (isStandalone()) return local.localSkins.listAll();
    const { data } = await apiClient.get<Skin[]>("/skins");
    return data;
  },
  getActive: async () => {
    if (isStandalone()) return local.localSkins.getActive();
    const { data } = await apiClient.get<Skin>("/skins/active");
    return data;
  },
  get: async (id: string) => {
    if (isStandalone()) return local.localSkins.get(id);
    const { data } = await apiClient.get<Skin>(`/skins/${id}`);
    return data;
  },
  activate: async (id: string) => {
    if (isStandalone()) return local.localSkins.activate(id);
    const { data } = await apiClient.post<Skin>(`/skins/${id}/activate`);
    return data;
  },
  uploadBanner: async (
    skinId: string,
    slot: BannerSlot,
    file: UploadFileAsset,
    onProgress?: (percent: number) => void
  ) => {
    if (isStandalone()) return local.localSkins.uploadBanner(skinId, slot, file);
    const fd = new FormData();
    fd.append("file", {
      uri: file.uri,
      name: file.name,
      type: file.type,
    } as unknown as Blob);
    const { data } = await apiClient.post<Skin>(`/skins/${skinId}/banners/${slot}`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000,
      onUploadProgress: (e) => {
        if (onProgress && e.total) {
          onProgress(Math.round((e.loaded * 100) / e.total));
        }
      },
    });
    return data;
  },
  resetBanner: async (skinId: string, slot: BannerSlot) => {
    if (isStandalone()) return local.localSkins.resetBanner(skinId, slot);
    const { data } = await apiClient.delete<Skin>(`/skins/${skinId}/banners/${slot}`);
    return data;
  },
  createCustom: async (
    params: {
      name: string;
      description?: string;
      button_style: ButtonStyle;
      animation_type?: AnimationType;
      accent_color?: string;
      accent_secondary?: string;
      files: Partial<Record<BannerSlot, UploadFileAsset>>;
    },
    onProgress?: (percent: number) => void
  ) => {
    if (isStandalone()) return local.localSkins.createCustom(params);
    const fd = new FormData();
    fd.append("name", params.name);
    if (params.description) fd.append("description", params.description);
    fd.append("button_style", params.button_style);
    if (params.animation_type) fd.append("animation_type", params.animation_type);
    if (params.accent_color) fd.append("accent_color", params.accent_color);
    if (params.accent_secondary) fd.append("accent_secondary", params.accent_secondary);

    const slots: BannerSlot[] = ["home", "search", "library", "player"];
    for (const slot of slots) {
      const f = params.files[slot];
      if (f) {
        fd.append(slot, {
          uri: f.uri,
          name: f.name,
          type: f.type,
        } as unknown as Blob);
      }
    }

    const { data } = await apiClient.post<Skin>("/skins/create-custom", fd, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 90000,
      onUploadProgress: (e) => {
        if (onProgress && e.total) {
          onProgress(Math.round((e.loaded * 100) / e.total));
        }
      },
    });
    return data;
  },
  deleteCustom: async (id: string) => {
    if (isStandalone()) return local.localSkins.deleteCustom(id);
    await apiClient.delete(`/skins/${id}`);
  },
};

export const jamendoApi = {
  search: async (params: { q?: string; tags?: string; limit?: number }) => {
    if (isStandalone()) return local.localJamendo.search(params);
    const { data } = await apiClient.get<JamendoTrack[]>("/jamendo/search", { params });
    return data;
  },
  discover: async (params?: { skin?: string; limit?: number }) => {
    if (isStandalone()) return local.localJamendo.discover(params);
    const { data } = await apiClient.get<JamendoDiscoverResponse>("/jamendo/discover", { params });
    return data;
  },
  importTrack: async (payload: ImportJamendoPayload) => {
    if (isStandalone()) return local.localJamendo.importTrack(payload);
    const { data } = await apiClient.post<Track>("/jamendo/import", payload);
    return data;
  },
};

export interface TrackPayload {
  title: string;
  artist: string;
  album_id?: string | null;
  duration: number;
  file_url: string;
  image_url: string;
  genre: string;
}

export interface AlbumPayload {
  title: string;
  artist: string;
  image_url: string;
  release_year: number;
}

export interface UploadResponse {
  url: string;
  path: string;
}

export const adminApi = {
  createTrack: async (payload: TrackPayload) => {
    if (isStandalone()) return local.localAdmin.createTrack(payload);
    const { data } = await apiClient.post<Track>("/songs", payload);
    return data;
  },
  updateTrack: async (id: string, payload: TrackPayload) => {
    if (isStandalone()) return local.localAdmin.updateTrack(id, payload);
    const { data } = await apiClient.put<Track>(`/songs/${id}`, payload);
    return data;
  },
  deleteTrack: async (id: string) => {
    if (isStandalone()) return local.localAdmin.deleteTrack(id);
    await apiClient.delete(`/songs/${id}`);
  },
  createAlbum: async (payload: AlbumPayload) => {
    if (isStandalone()) return local.localAdmin.createAlbum(payload);
    const { data } = await apiClient.post<Album>("/albums", payload);
    return data;
  },
  updateAlbum: async (id: string, payload: AlbumPayload) => {
    if (isStandalone()) return local.localAdmin.updateAlbum(id, payload);
    const { data } = await apiClient.put<Album>(`/albums/${id}`, payload);
    return data;
  },
  deleteAlbum: async (id: string) => {
    if (isStandalone()) return local.localAdmin.deleteAlbum(id);
    await apiClient.delete(`/albums/${id}`);
  },
  upload: async (
    kind: "image" | "audio",
    file: UploadFileAsset,
    onProgress?: (percent: number) => void
  ) => {
    if (isStandalone()) return local.localAdmin.upload(kind, file);
    const fd = new FormData();
    fd.append("file", {
      uri: file.uri,
      name: file.name,
      type: file.type,
    } as unknown as Blob);
    const { data } = await apiClient.post<UploadResponse>(`/upload/${kind}`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 180000,
      onUploadProgress: (e) => {
        if (onProgress && e.total) {
          onProgress(Math.round((e.loaded * 100) / e.total));
        }
      },
    });
    return data;
  },
};
