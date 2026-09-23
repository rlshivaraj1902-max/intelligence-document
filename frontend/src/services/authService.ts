import api from "./api";

const TOKEN_KEY = "access_token";

export interface Credentials {
  email: string;
  password: string;
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const register = async (credentials: Credentials) => {
  const response = await api.post("/api/auth/register", credentials);
  return response.data;
};

export const login = async (credentials: Credentials) => {
  const response = await api.post<{ access_token: string }>(
    "/api/auth/login",
    credentials,
  );
  localStorage.setItem(TOKEN_KEY, response.data.access_token);
  return response.data;
};

export const logout = () => localStorage.removeItem(TOKEN_KEY);
