export interface ErrorResponse {
  error: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface UserInfo {
  id: string;
  profile_id: string;
  email: string;
  username: string;
  avatar_url: string | null;
  bio: string;
  active_skin_id: string | null;
  is_admin: boolean;
  created_at: string;
}

export interface AuthResponse {
  user: UserInfo;
  tokens: TokenPair;
}

export interface Track {
  id: string;
  title: string;
  artist: string;
  album_id: string | null;
  duration: number;
  file_url: string;
  image_url: string;
  genre: string;
  play_count: number;
  jamendo_id?: string | null;
  created_at: string;
}

export interface Album {
  id: string;
  title: string;
  artist: string;
  image_url: string;
  release_year: number;
  created_at: string;
  tracks?: Track[];
}

export interface Playlist {
  id: string;
  name: string;
  description: string;
  image_url: string;
  owner_id: string;
  is_public: boolean;
  created_at: string;
  updated_at: string;
  tracks?: Track[];
}

export type ButtonStyle = "round" | "outline" | "pill" | "minimal" | "square";
export type AnimationType = "none" | "gradient-blobs" | "waveform" | "particles";
export type BannerSlot = "home" | "search" | "library" | "player";

export interface SkinBanners {
  home?: string;
  search?: string;
  library?: string;
  player?: string;
  [key: string]: string | undefined;
}

export interface Skin {
  id: string;
  name: string;
  description: string;
  banner_url: string;
  background_url: string;
  thumbnail_url: string | null;
  button_style: ButtonStyle;
  accent_color: string;
  accent_secondary: string;
  animation_type: AnimationType;
  is_public: boolean;
  is_preset: boolean;
  banners: SkinBanners;
  custom_banners?: SkinBanners;
  owner_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface JamendoTrack {
  id: string;
  name: string;
  artist_name: string;
  album_name: string;
  duration: number;
  audio: string;
  image: string;
  genre: string;
}

export interface JamendoDiscoverResponse {
  skin: string;
  tags: string;
  tracks: JamendoTrack[];
}

export interface GenreCount {
  genre: string;
  count: number;
}

export interface ArtistResult {
  name: string;
  track_count: number;
  image_url: string;
}

export interface SearchResponse {
  query: string;
  tracks: Track[];
  albums: Album[];
  artists: ArtistResult[];
  /** Standalone mode only: live Jamendo results for the same query. */
  jamendo?: JamendoTrack[];
}

export interface HistoryItem {
  id: string;
  played_at: string;
  track: Track;
}

export interface UploadFileAsset {
  uri: string;
  name: string;
  type: string;
}

export interface CreatePlaylistPayload {
  name: string;
  description?: string;
  image_url?: string;
  is_public?: boolean;
}

export interface UpdatePlaylistPayload {
  name?: string;
  description?: string;
  image_url?: string;
  is_public?: boolean;
}

export interface ImportJamendoPayload {
  jamendo_id: string;
  title: string;
  artist: string;
  duration: number;
  audio_url: string;
  image_url: string;
  genre: string;
  /** Optional: used in standalone mode to auto-create a local album. */
  album_name?: string;
}
