import api from "./api";

const TOKEN_KEY = "access_token";

export interface AuthCredentials {
  email: string;
  password: string;
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);

const authenticate = async (path: string, credentials: AuthCredentials) => {
  const response = await api.post<{ access_token: string }>(path, credentials);
  localStorage.setItem(TOKEN_KEY, response.data.access_token);
  return response.data;
};

export const register = (credentials: AuthCredentials) =>
  authenticate("/api/auth/register", credentials);

export const login = (credentials: AuthCredentials) =>
  authenticate("/api/auth/login", credentials);

export const logout = () => localStorage.removeItem(TOKEN_KEY);