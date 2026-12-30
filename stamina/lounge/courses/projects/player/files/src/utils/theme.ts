import type { ViewStyle } from "react-native";
import type { BannerSlot, ButtonStyle, Skin } from "../types/api";

export const STANDARD_SKIN_NAME = "Стандартный";

export const DEFAULT_ACCENT = "#1db954";
export const DEFAULT_ACCENT_SECONDARY = "#7c3aed";

export const COLORS = {
  bg: "#09090e",
  surface: "#12121a",
  surfaceElevated: "#1a1a26",
  border: "rgba(255,255,255,0.08)",
  text: "#f5f5f7",
  textMuted: "#9a9ab0",
  textDim: "#68687d",
  danger: "#ef4444",
  success: "#22c55e",
};

export const BANNER_SLOTS: BannerSlot[] = ["home", "search", "library", "player"];

export const BANNER_SLOT_LABELS: Record<BannerSlot, string> = {
  home: "Главная",
  search: "Поиск",
  library: "Библиотека",
  player: "Плеер",
};

export const BUTTON_STYLE_LABELS: Record<ButtonStyle, string> = {
  round: "Круглая",
  square: "Квадратная",
  pill: "Капсула",
  outline: "Контур",
  minimal: "Минимализм",
};

export const BUTTON_STYLES: ButtonStyle[] = [
  "round",
  "pill",
  "square",
  "outline",
  "minimal",
];

export function getSkinAccent(skin: Skin | null | undefined): string {
  return skin?.accent_color || DEFAULT_ACCENT;
}

export function getSkinSecondary(skin: Skin | null | undefined): string {
  return skin?.accent_secondary || DEFAULT_ACCENT_SECONDARY;
}

export function getButtonBorderRadius(style: ButtonStyle | undefined): number {
  switch (style) {
    case "square":
      return 6;
    case "pill":
      return 999;
    case "round":
      return 16;
    case "outline":
      return 12;
    case "minimal":
      return 10;
    default:
      return 14;
  }
}

export function getThemedButtonStyle(
  skin: Skin | null | undefined,
  variant: "primary" | "secondary" = "primary"
): ViewStyle {
  const accent = getSkinAccent(skin);
  const style = skin?.button_style ?? "round";
  const borderRadius = getButtonBorderRadius(style);

  if (variant === "secondary") {
    return {
      borderRadius,
      backgroundColor: "rgba(255,255,255,0.08)",
      borderWidth: 1,
      borderColor: "rgba(255,255,255,0.14)",
    };
  }

  if (style === "outline") {
    return {
      borderRadius,
      backgroundColor: "transparent",
      borderWidth: 1.5,
      borderColor: accent,
    };
  }

  if (style === "minimal") {
    return {
      borderRadius,
      backgroundColor: hexWithAlpha(accent, 0.2),
      borderWidth: 1,
      borderColor: hexWithAlpha(accent, 0.45),
    };
  }

  return {
    borderRadius,
    backgroundColor: accent,
  };
}

export function getThemedButtonTextColor(
  skin: Skin | null | undefined,
  variant: "primary" | "secondary" = "primary"
): string {
  if (variant === "secondary") return COLORS.text;
  const style = skin?.button_style ?? "round";
  if (style === "outline" || style === "minimal") {
    return getSkinAccent(skin);
  }
  return "#0a0a0f";
}

export function hexWithAlpha(hex: string, alpha: number): string {
  const clean = hex.replace("#", "").trim();
  if (clean.length === 6) {
    const r = parseInt(clean.slice(0, 2), 16);
    const g = parseInt(clean.slice(2, 4), 16);
    const b = parseInt(clean.slice(4, 6), 16);
    if (!Number.isNaN(r) && !Number.isNaN(g) && !Number.isNaN(b)) {
      return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }
  }
  return `rgba(29, 185, 84, ${alpha})`;
}

export function getBannerUrlForSlot(
  skin: Skin | null | undefined,
  slot: BannerSlot
): string | null {
  if (!skin) return null;
  const custom = skin.custom_banners?.[slot];
  if (custom) return custom;
  const preset = skin.banners?.[slot];
  if (preset) return preset;
  if (skin.banner_url) return skin.banner_url;
  return null;
}

export function isStandardSkin(skin: Skin | null | undefined): boolean {
  return skin?.name === STANDARD_SKIN_NAME;
}
