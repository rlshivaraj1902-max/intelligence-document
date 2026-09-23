import api from "./api";

const TOKEN_KEY = "access_token";

export interface AuthCredentials {
  identifier: string;
  purpose: "login" | "register";
}

export interface UserProfile {
  id: number;
  email: string | null;
  mobile_number: string | null;
  is_active: boolean;
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const requestOtp = async (credentials: AuthCredentials) => {
  const response = await api.post<{ message: string; development_otp?: string }>(
    "/api/auth/request-otp",
    credentials,
  );
  return response.data;
};

export const verifyOtp = async (credentials: AuthCredentials, code: string) => {
  const response = await api.post<{ access_token: string }>(
    "/api/auth/verify-otp",
    { ...credentials, code },
  );
  localStorage.setItem(TOKEN_KEY, response.data.access_token);
  return response.data;
};

export const getProfile = async () => {
  const response = await api.get<UserProfile>("/api/auth/me");
  return response.data;
};

export const logout = () => localStorage.removeItem(TOKEN_KEY);
