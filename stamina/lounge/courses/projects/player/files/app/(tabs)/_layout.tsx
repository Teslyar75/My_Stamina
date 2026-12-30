import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { Tabs } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { MiniPlayer } from "../../src/components/MiniPlayer";
import { useAuthStore } from "../../src/store/useAuthStore";
import { useSkinStore } from "../../src/store/useSkinStore";
import { COLORS, getSkinAccent } from "../../src/utils/theme";

type IconName = React.ComponentProps<typeof Ionicons>["name"];

const TAB_META: Record<string, { label: string; icon: IconName; activeIcon: IconName }> = {
  index: { label: "Главная", icon: "home-outline", activeIcon: "home" },
  search: { label: "Поиск", icon: "search-outline", activeIcon: "search" },
  library: { label: "Библиотека", icon: "library-outline", activeIcon: "library" },
  skins: { label: "Скины", icon: "color-palette-outline", activeIcon: "color-palette" },
  admin: { label: "Админка", icon: "shield-checkmark-outline", activeIcon: "shield-checkmark" },
};

const MY_TRACKS: (typeof TAB_META)[string] = { label: "Мои треки", icon: "musical-notes-outline", activeIcon: "musical-notes" };

export default function TabsLayout() {
  const insets = useSafeAreaInsets();
  const activeSkin = useSkinStore((s) => s.activeSkin);
  const accent = getSkinAccent(activeSkin);
  // Без сервера «админка» — это просто свои треки и альбомы.
  const own = useAuthStore((s) => s.appMode === "standalone");
  const isAdmin = useAuthStore((s) => Boolean(s.user?.is_admin));

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        sceneStyle: { backgroundColor: COLORS.bg },
      }}
      tabBar={({ state, emitter, navigateToTab }) => (
        <View style={styles.bottomWrap}>
          <MiniPlayer />
          <View
            style={[
              styles.tabBar,
              { paddingBottom: Math.max(insets.bottom, 8) },
            ]}
          >
            {state.routes.map((route, idx) => {
              const meta = own && route.name === "admin" ? MY_TRACKS : TAB_META[route.name];
              if (!meta) return null;
              // The admin tab is only shown to administrators.
              if (route.name === "admin" && !isAdmin) return null;
              const isFocused = state.index === idx;
              return (
                <Pressable
                  key={route.key}
                  accessibilityRole="tab"
                  accessibilityState={{ selected: isFocused }}
                  onPress={() => {
                    const event = emitter.emit({
                      type: "tabPress",
                      target: route.key,
                      canPreventDefault: true,
                    });
                    if (!isFocused && !event.defaultPrevented) {
                      navigateToTab(route.key);
                    }
                  }}
                  style={styles.tabItem}
                >
                  <Ionicons
                    name={isFocused ? meta.activeIcon : meta.icon}
                    size={22}
                    color={isFocused ? accent : COLORS.textMuted}
                  />
                  <Text
                    style={[
                      styles.tabLabel,
                      { color: isFocused ? accent : COLORS.textMuted },
                    ]}
                  >
                    {meta.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </View>
      )}
    >
      <Tabs.Screen name="index" options={{ title: "Главная" }} />
      <Tabs.Screen name="search" options={{ title: "Поиск" }} />
      <Tabs.Screen name="library" options={{ title: "Библиотека" }} />
      <Tabs.Screen name="skins" options={{ title: "Скины" }} />
      <Tabs.Screen
        name="admin"
        options={{ title: "Админка", href: isAdmin ? undefined : null }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  bottomWrap: {
    backgroundColor: COLORS.surface,
  },
  tabBar: {
    flexDirection: "row",
    backgroundColor: COLORS.surface,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
    paddingTop: 8,
  },
  tabItem: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    gap: 3,
  },
  tabLabel: {
    fontSize: 11,
    fontWeight: "600",
  },
});
