import { apiRequest } from "./api";
import { saveTokens } from "./token-storage";

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface UserProfile {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone_number: string;
  phone_verified: boolean;
  role: string;
  created_at: string;
}

export interface RegistrationData {
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  phone_number: string;
  password: string;
  password_confirm: string;
}

interface RegistrationResponse {
  message: string;
  user: {
    id: number;
    username: string;
    email: string;
    first_name: string;
    last_name: string;
    role: string;
  };
}

export async function loginRequest(
  identifier: string,
  password: string,
): Promise<AuthTokens> {
  const tokens = await apiRequest<AuthTokens>("auth/login/", {
    method: "POST",
    authenticated: false,
    body: JSON.stringify({
      identifier: identifier.trim(),
      password,
    }),
  });

  await saveTokens(tokens.access, tokens.refresh);

  return tokens;
}

export async function registerRequest(
  data: RegistrationData,
): Promise<RegistrationResponse> {
  return apiRequest<RegistrationResponse>("auth/register/", {
    method: "POST",
    authenticated: false,
    body: JSON.stringify(data),
  });
}

export async function getCurrentUser(): Promise<UserProfile> {
  return apiRequest<UserProfile>("auth/me/");
}

export async function updateCurrentUser(
  data: Partial<UserProfile>,
): Promise<UserProfile> {
  return apiRequest<UserProfile>("auth/me/", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export async function logoutRequest(refresh: string): Promise<void> {
  await apiRequest<{ message: string }>("auth/logout/", {
    method: "POST",
    body: JSON.stringify({ refresh }),
  });
}
