import { create } from "zustand";
import { libraryApi, playerApi, playlistsApi } from "../api/endpoints";
import { isStandalone } from "../api/standalone";
import type { Album, CreatePlaylistPayload, HistoryItem, Playlist, Track } from "../types/api";

interface LibraryState {
  likedTracks: Track[];
  likedIds: Record<string, boolean>;
  savedAlbums: Album[];
  savedAlbumIds: Record<string, boolean>;
  playlists: Playlist[];
  history: HistoryItem[];
  isLoading: boolean;

  loadLibrary: () => Promise<void>;
  refreshHistory: () => Promise<void>;
  toggleLike: (track: Track) => Promise<void>;
  isLiked: (trackId: string) => boolean;
  toggleSaveAlbum: (album: Album) => Promise<void>;
  isAlbumSaved: (albumId: string) => boolean;
  createPlaylist: (payload: CreatePlaylistPayload) => Promise<Playlist>;
  deletePlaylist: (id: string) => Promise<void>;
  addTrackToPlaylist: (playlistId: string, trackId: string) => Promise<void>;
  reset: () => void;
}

export const useLibraryStore = create<LibraryState>((set, get) => ({
  likedTracks: [],
  likedIds: {},
  savedAlbums: [],
  savedAlbumIds: {},
  playlists: [],
  history: [],
  isLoading: false,

  loadLibrary: async () => {
    set({ isLoading: true });
    try {
      const [likes, albums, playlists, history] = await Promise.all([
        libraryApi.listLikes().catch(() => [] as Track[]),
        libraryApi.listSavedAlbums().catch(() => [] as Album[]),
        playlistsApi.listMine().catch(() => [] as Playlist[]),
        playerApi.history(50).catch(() => [] as HistoryItem[]),
      ]);
      const likedIds: Record<string, boolean> = {};
      for (const t of likes) {
        likedIds[t.id] = true;
        if (t.jamendo_id) likedIds[`jamendo:${t.jamendo_id}`] = true; // тот же трек в подборках Jamendo
      }
      const savedAlbumIds: Record<string, boolean> = {};
      for (const a of albums) savedAlbumIds[a.id] = true;

      set({
        likedTracks: likes,
        likedIds,
        savedAlbums: albums,
        savedAlbumIds,
        playlists,
        history,
        isLoading: false,
      });
    } catch {
      set({ isLoading: false });
    }
  },

  refreshHistory: async () => {
    try {
      const history = await playerApi.history(50);
      set({ history });
    } catch {
      // ignore
    }
  },

  toggleLike: async (track: Track) => {
    if (track.id.startsWith("jamendo:") && !isStandalone()) return;
    const currentlyLiked = Boolean(get().likedIds[track.id]);

    if (currentlyLiked) {
      set((s) => {
        const nextIds = { ...s.likedIds };
        delete nextIds[track.id];
        return {
          likedIds: nextIds,
          likedTracks: s.likedTracks.filter((t) => t.id !== track.id),
        };
      });
      try {
        await libraryApi.unlikeTrack(track.id);
        if (track.jamendo_id) void get().loadLibrary();
      } catch {
        set((s) => ({
          likedIds: { ...s.likedIds, [track.id]: true },
          likedTracks: [track, ...s.likedTracks],
        }));
      }
    } else {
      set((s) => ({
        likedIds: { ...s.likedIds, [track.id]: true },
        likedTracks: [track, ...s.likedTracks.filter((t) => t.id !== track.id)],
      }));
      try {
        await libraryApi.likeTrack(track.id);
        if (track.jamendo_id) void get().loadLibrary(); // трек Jamendo попал в библиотеку под своим номером
      } catch {
        set((s) => {
          const nextIds = { ...s.likedIds };
          delete nextIds[track.id];
          return {
            likedIds: nextIds,
            likedTracks: s.likedTracks.filter((t) => t.id !== track.id),
          };
        });
      }
    }
  },

  isLiked: (trackId: string) => Boolean(get().likedIds[trackId]),

  toggleSaveAlbum: async (album: Album) => {
    const currentlySaved = Boolean(get().savedAlbumIds[album.id]);
    if (currentlySaved) {
      set((s) => {
        const nextIds = { ...s.savedAlbumIds };
        delete nextIds[album.id];
        return {
          savedAlbumIds: nextIds,
          savedAlbums: s.savedAlbums.filter((a) => a.id !== album.id),
        };
      });
      try {
        await libraryApi.unsaveAlbum(album.id);
      } catch {
        set((s) => ({
          savedAlbumIds: { ...s.savedAlbumIds, [album.id]: true },
          savedAlbums: [album, ...s.savedAlbums],
        }));
      }
    } else {
      set((s) => ({
        savedAlbumIds: { ...s.savedAlbumIds, [album.id]: true },
        savedAlbums: [album, ...s.savedAlbums.filter((a) => a.id !== album.id)],
      }));
      try {
        await libraryApi.saveAlbum(album.id);
      } catch {
        set((s) => {
          const nextIds = { ...s.savedAlbumIds };
          delete nextIds[album.id];
          return {
            savedAlbumIds: nextIds,
            savedAlbums: s.savedAlbums.filter((a) => a.id !== album.id),
          };
        });
      }
    }
  },

  isAlbumSaved: (albumId: string) => Boolean(get().savedAlbumIds[albumId]),

  createPlaylist: async (payload: CreatePlaylistPayload) => {
    const created = await playlistsApi.create(payload);
    set((s) => ({ playlists: [created, ...s.playlists] }));
    return created;
  },

  deletePlaylist: async (id: string) => {
    await playlistsApi.delete(id);
    set((s) => ({ playlists: s.playlists.filter((p) => p.id !== id) }));
  },

  addTrackToPlaylist: async (playlistId: string, trackId: string) => {
    await playlistsApi.addTrack(playlistId, trackId);
  },

  reset: () =>
    set({
      likedTracks: [],
      likedIds: {},
      savedAlbums: [],
      savedAlbumIds: {},
      playlists: [],
      history: [],
      isLoading: false,
    }),
}));
