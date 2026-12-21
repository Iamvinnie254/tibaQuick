import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

import {
  getCurrentUser,
  loginRequest,
  logoutRequest,
  registerRequest,
  updateCurrentUser,
  type RegistrationData,
  type UserProfile,
} from "@/services/auth";

import { setUnauthorizedHandler } from "@/services/api";
import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
} from "@/services/token-storage";

interface AuthContextValue {
  user: UserProfile | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (identifier: string, password: string) => Promise<void>;
  register: (data: RegistrationData) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  updateProfile: (data: Partial<UserProfile>) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const handleUnauthorized = useCallback(() => {
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(handleUnauthorized);

    return () => {
      setUnauthorizedHandler(null);
    };
  }, [handleUnauthorized]);

  const refreshProfile = useCallback(async () => {
    const profile = await getCurrentUser();
    setUser(profile);
  }, []);

  useEffect(() => {
    let mounted = true;

    async function restoreSession() {
      try {
        const [access, refresh] = await Promise.all([
          getAccessToken(),
          getRefreshToken(),
        ]);

        if (!access || !refresh) {
          await clearTokens();

          if (mounted) {
            setUser(null);
          }

          return;
        }

        const profile = await getCurrentUser();

        if (mounted) {
          setUser(profile);
        }
      } catch {
        await clearTokens();

        if (mounted) {
          setUser(null);
        }
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      mounted = false;
    };
  }, []);

  const login = useCallback(async (identifier: string, password: string) => {
    await loginRequest(identifier, password);

    try {
      const profile = await getCurrentUser();
      setUser(profile);
    } catch (error) {
      await clearTokens();
      throw error;
    }
  }, []);

  const register = useCallback(async (data: RegistrationData) => {
    await registerRequest(data);

    // Registration creates the account but does not return JWTs.
    // Authenticate immediately after successful registration.
    await loginRequest(data.email, data.password);

    try {
      const profile = await getCurrentUser();
      setUser(profile);
    } catch (error) {
      await clearTokens();
      throw error;
    }
  }, []);

  const logout = useCallback(async () => {
    const refresh = await getRefreshToken();

    try {
      if (refresh) {
        await logoutRequest(refresh);
      }
    } finally {
      await clearTokens();
      setUser(null);
    }
  }, []);

  const updateProfile = useCallback(async (data: Partial<UserProfile>) => {
    const updated = await updateCurrentUser(data);
    setUser(updated);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        register,
        logout,
        refreshProfile,
        updateProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }

  return context;
}
