import axios from "axios";
import type { JamendoTrack } from "../types/api";
import { decodeEntities } from "../utils/text";
import { jamendoClientId, PROBLEM_TEXT, problemOf, useJamendoAccess, type JamendoProblem } from "./jamendoKey";

const JAMENDO_TRACKS_URL = "https://api.jamendo.com/v3.0/tracks/";

interface JamendoApiTrack {
  id: string;
  name: string;
  artist_name: string;
  album_name?: string;
  album_id?: string;
  duration: number;
  audio: string;
  audiodownload?: string;
  image?: string;
  album_image?: string;
  musicinfo?: {
    tags?: {
      genres?: string[];
      vartags?: string[];
    };
  };
}

interface JamendoApiResponse {
  headers?: { status?: string; code?: number; error_message?: string; results_count?: number };
  results?: JamendoApiTrack[];
}

export interface JamendoDirectTrack extends JamendoTrack {
  album_name: string;
  audio_url: string;
  image_url: string;
}

export function normalizeJamendoTrack(t: JamendoApiTrack): JamendoDirectTrack {
  const genre = t.musicinfo?.tags?.genres?.[0] || "Jamendo";
  const image = t.album_image || t.image || "";
  const audio = t.audio || t.audiodownload || "";
  return {
    id: String(t.id),
    name: decodeEntities(t.name),
    artist_name: decodeEntities(t.artist_name),
    album_name: decodeEntities(t.album_name || ""),
    duration: Number(t.duration) || 0,
    audio,
    image,
    genre: genre.charAt(0).toUpperCase() + genre.slice(1),
    audio_url: audio,
    image_url: image,
  };
}

/**
 * Calls the public Jamendo API directly from the phone (mobile internet or any Wi-Fi),
 * without the home Go server.
 */
export async function searchJamendoDirect(params: {
  query?: string;
  tags?: string;
  limit?: number;
  offset?: number;
  order?: string;
}): Promise<JamendoDirectTrack[]> {
  const query = (params.query || "").trim();
  const tags = (params.tags || "").trim();
  const limit = Math.max(1, Math.min(params.limit ?? 20, 200));
  const clientId = await jamendoClientId();
  if (!clientId) {
    useJamendoAccess.setState({ problem: "missing" });
    throw new Error(PROBLEM_TEXT.missing);
  }
  const search = new URLSearchParams();
  search.set("client_id", clientId);
  search.set("format", "json");
  search.set("limit", String(limit));
  if (params.offset) search.set("offset", String(params.offset));
  search.set("audioformat", "mp32");
  search.set("imagesize", "500");
  search.set("include", "musicinfo");
  if (query) {
    // search across track / artist / album names
    search.set("search", query);
  }
  if (tags) {
    search.set("fuzzytags", tags.replace(/,/g, " "));
  }
  if (params.order) {
    search.set("order", params.order);
  } else if (!query && !tags) {
    search.set("order", "popularity_total");
  }

  const { data } = await axios.get<JamendoApiResponse>(`${JAMENDO_TRACKS_URL}?${search.toString()}`, {
    timeout: 20000,
  });
  if (data?.headers?.status && data.headers.status !== "success") {
    const problem = problemOf(Number(data.headers.code));
    if (problem) {
      useJamendoAccess.setState({ problem });
      throw new Error(PROBLEM_TEXT[problem]);
    }
    throw new Error(data.headers.error_message || "Jamendo вернул ошибку");
  }
  if (useJamendoAccess.getState().problem) useJamendoAccess.setState({ problem: "" });
  return (data?.results || [])
    .map(normalizeJamendoTrack)
    .filter((t) => Boolean(t.audio));
}

/** Ключ слушателя: пустая строка — работает, иначе причина отказа. */
export async function checkJamendoKey(id: string): Promise<JamendoProblem | "network"> {
  try {
    const { data } = await axios.get<JamendoApiResponse>(JAMENDO_TRACKS_URL, {
      params: { client_id: id, format: "json", limit: 1 },
      timeout: 15000,
    });
    return data?.headers?.status === "success" ? "" : problemOf(Number(data?.headers?.code)) || "invalid";
  } catch {
    return "network";
  }
}
