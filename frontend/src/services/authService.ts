import api from "./api";

const TOKEN_KEY = "access_token";
const USER_EMAIL_KEY = "user_email";

export interface Credentials {
  email: string;
  password: string;
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const getUserEmail = () =>
  localStorage.getItem(USER_EMAIL_KEY) ?? "alex.morgan@docintel.ai";

export const getUserProfile = () => ({
  name: "Alex Morgan",
  role: "Knowledge Manager",
  email: getUserEmail(),
  workspace: "Pro Workspace",
  status: "Ready",
});

export const persistUserSession = (email: string) => {
  localStorage.setItem(USER_EMAIL_KEY, email);
};

export const register = async (credentials: Credentials) => {
  const response = await api.post("/api/auth/register", credentials);
  persistUserSession(credentials.email);
  return response.data;
};

export const login = async (credentials: Credentials) => {
  const response = await api.post<{ access_token: string }>(
    "/api/auth/login",
    credentials,
  );
  localStorage.setItem(TOKEN_KEY, response.data.access_token);
  persistUserSession(credentials.email);
  return response.data;
};

export const logout = () => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_EMAIL_KEY);
};
