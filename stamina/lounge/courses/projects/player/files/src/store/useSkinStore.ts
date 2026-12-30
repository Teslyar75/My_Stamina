import { create } from "zustand";
import { skinsApi } from "../api/endpoints";
import type { Skin } from "../types/api";
import { PRESET_SKINS } from "../data/bundledAssets";
import { isStandalone } from "../api/standalone";
import { extractApiError } from "../utils/format";

interface SkinState {
  skins: Skin[];
  activeSkin: Skin | null;
  isLoading: boolean;
  error: string | null;

  loadSkins: (isAuthenticated: boolean) => Promise<void>;
  activateSkin: (skinId: string, isAuthenticated: boolean) => Promise<void>;
  upsertSkin: (skin: Skin) => void;
  removeSkin: (skinId: string) => void;
}

export const useSkinStore = create<SkinState>((set, get) => ({
  skins: [],
  activeSkin: null,
  isLoading: false,
  error: null,

  loadSkins: async (isAuthenticated: boolean) => {
    set({ isLoading: true, error: null });
    try {
      if (isAuthenticated) {
        const [allSkins, active] = await Promise.all([
          skinsApi.listAll(),
          skinsApi.getActive().catch(() => null),
        ]);
        const resolvedActive =
          active ||
          allSkins.find((s) => s.name === "Стандартный") ||
          allSkins[0] ||
          null;
        set({ skins: allSkins, activeSkin: resolvedActive, isLoading: false });
      } else {
        const presets = await skinsApi.listPresets();
        const prev = get().activeSkin;
        const matched = prev ? presets.find((s) => s.id === prev.id) : null;
        const resolvedActive =
          matched ||
          presets.find((s) => s.name === "Стандартный") ||
          presets[0] ||
          null;
        set({ skins: presets, activeSkin: resolvedActive, isLoading: false });
      }
    } catch (err) {
      // Server unreachable (PC off): fall back to the 15 preset skins bundled in the APK.
      if (get().skins.length === 0) {
        const presets = PRESET_SKINS.map((p) => ({ ...p, banners: { ...p.banners } }));
        const prev = get().activeSkin;
        const resolvedActive =
          (prev && presets.find((p) => p.id === prev.id)) ||
          presets.find((p) => p.name === "Стандартный") ||
          presets[0] ||
          null;
        set({ skins: presets, activeSkin: resolvedActive, isLoading: false, error: null });
        return;
      }
      set({
        isLoading: false,
        error: extractApiError(err, "Не удалось загрузить скины"),
      });
    }
  },

  activateSkin: async (skinId: string, isAuthenticated: boolean) => {
    if (!isAuthenticated && !isStandalone()) {
      const found = get().skins.find((s) => s.id === skinId);
      if (found) set({ activeSkin: found });
      return;
    }
    const updated = await skinsApi.activate(skinId);
    set((state) => ({
      activeSkin: updated,
      skins: state.skins.map((s) => (s.id === updated.id ? updated : s)),
    }));
  },

  upsertSkin: (skin: Skin) => {
    set((state) => {
      const exists = state.skins.some((s) => s.id === skin.id);
      const skins = exists
        ? state.skins.map((s) => (s.id === skin.id ? skin : s))
        : [skin, ...state.skins];
      const activeSkin =
        state.activeSkin?.id === skin.id ? skin : state.activeSkin;
      return { skins, activeSkin };
    });
  },

  removeSkin: (skinId: string) => {
    set((state) => {
      const skins = state.skins.filter((s) => s.id !== skinId);
      const activeSkin =
        state.activeSkin?.id === skinId
          ? skins.find((s) => s.name === "Стандартный") || skins[0] || null
          : state.activeSkin;
      return { skins, activeSkin };
    });
  },
}));
