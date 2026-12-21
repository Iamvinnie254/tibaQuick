import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  updateTokens,
} from "./token-storage";

const API_BASE_URL = (
  process.env.EXPO_PUBLIC_API_URL || "http://192.168.0.103:8000/api/v1"
).replace(/\/+$/, "");

export interface ApiError {
  detail?: string;
  message?: string;
  [key: string]: unknown;
}

interface RequestOptions extends RequestInit {
  authenticated?: boolean;
}

let refreshPromise: Promise<string | null> | null = null;
let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export class ApiRequestError extends Error {
  status: number;
  data: ApiError;

  constructor(message: string, status: number, data: ApiError = {}) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.data = data;
  }
}

async function parseResponse<T>(response: Response): Promise<T> {
  const contentType = response.headers.get("content-type");

  const data = contentType?.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const errorData =
      typeof data === "object" && data !== null ? (data as ApiError) : {};

    const message =
      errorData.detail ||
      errorData.message ||
      (typeof data === "string" ? data : "Something went wrong.");

    throw new ApiRequestError(String(message), response.status, errorData);
  }

  return data as T;
}

async function refreshAccessToken(): Promise<string | null> {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    try {
      const refresh = await getRefreshToken();

      if (!refresh) {
        return null;
      }

      const response = await fetch(`${API_BASE_URL}/auth/token/refresh/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ refresh }),
      });

      if (!response.ok) {
        return null;
      }

      const data = (await response.json()) as {
        access: string;
        refresh?: string;
      };

      if (!data.access) {
        return null;
      }

      await updateTokens(data.access, data.refresh);

      return data.access;
    } catch {
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  const access = await refreshPromise;

  if (!access) {
    await clearTokens();
    unauthorizedHandler?.();
  }

  return access;
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestOptions = {},
): Promise<T> {
  const {
    authenticated = true,
    headers: suppliedHeaders,
    ...requestOptions
  } = options;

  const headers = new Headers(suppliedHeaders);

  if (!(requestOptions.body instanceof FormData)) {
    if (!headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
  }

  headers.set("Accept", "application/json");

  if (authenticated) {
    const access = await getAccessToken();

    if (access) {
      headers.set("Authorization", `Bearer ${access}`);
    }
  }

  const url = `${API_BASE_URL}/${endpoint.replace(/^\/+/, "")}`;

  const makeRequest = (token?: string) => {
    const requestHeaders = new Headers(headers);

    if (token) {
      requestHeaders.set("Authorization", `Bearer ${token}`);
    }

    return fetch(url, {
      ...requestOptions,
      headers: requestHeaders,
    });
  };

  let response = await makeRequest();

  if (response.status === 401 && authenticated) {
    const newAccess = await refreshAccessToken();

    if (newAccess) {
      response = await makeRequest(newAccess);
    }
  }

  return parseResponse<T>(response);
}
