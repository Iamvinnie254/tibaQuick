import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const ACCESS_TOKEN_KEY = "tibaquick_access_token";
const REFRESH_TOKEN_KEY = "tibaquick_refresh_token";

// SecureStore is intended for native platforms.
// This in-memory fallback allows the app to run on web during development.
let webAccessToken: string | null = null;
let webRefreshToken: string | null = null;

export async function getAccessToken(): Promise<string | null> {
  if (Platform.OS === "web") {
    return webAccessToken;
  }

  return SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
}

export async function getRefreshToken(): Promise<string | null> {
  if (Platform.OS === "web") {
    return webRefreshToken;
  }

  return SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
}

export async function saveTokens(
  access: string,
  refresh: string,
): Promise<void> {
  if (Platform.OS === "web") {
    webAccessToken = access;
    webRefreshToken = refresh;
    return;
  }

  await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, access);
  await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, refresh);
}

export async function updateTokens(
  access: string,
  refresh?: string,
): Promise<void> {
  if (Platform.OS === "web") {
    webAccessToken = access;

    if (refresh) {
      webRefreshToken = refresh;
    }

    return;
  }

  await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, access);

  if (refresh) {
    await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, refresh);
  }
}

export async function clearTokens(): Promise<void> {
  if (Platform.OS === "web") {
    webAccessToken = null;
    webRefreshToken = null;
    return;
  }

  await Promise.all([
    SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY),
    SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY),
  ]);
}
