import { Tabs } from "expo-router/js-tabs";
import { Ionicons } from "@expo/vector-icons";
import type { ColorValue } from "react-native";

const COLORS = {
  primary: "#087E70",
  inactive: "#8A9995",
  background: "#FFFFFF",
};

function iconColor(color: ColorValue) {
  return color != null && typeof color !== "number" ? color : COLORS.inactive;
}

export default function AppLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: COLORS.primary,
        tabBarInactiveTintColor: COLORS.inactive,
        tabBarStyle: {
          height: 64,
          paddingTop: 8,
          paddingBottom: 8,
          backgroundColor: COLORS.background,
          borderTopColor: "#E6ECE9",
        },
        tabBarLabelStyle: {
          fontSize: 11,
          fontWeight: "600",
        },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: "Home",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="home-outline" size={size} color={iconColor(color)} />
          ),
        }}
      />

      <Tabs.Screen
        name="explore"
        options={{
          title: "Explore",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="compass-outline" size={size} color={iconColor(color)} />
          ),
        }}
      />

      <Tabs.Screen
        name="profile"
        options={{
          title: "Profile",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="person-circle-outline" size={size} color={iconColor(color)} />
          ),
        }}
      />
    </Tabs>
  );
}
