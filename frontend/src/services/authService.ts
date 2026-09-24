import api from "./api";

const TOKEN_KEY = "access_token";
const USER_EMAIL_KEY = "user_email";
const USER_NAME_KEY = "user_full_name";

export interface Credentials {
  full_name?: string;
  email: string;
  password: string;
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const getUserEmail = () =>
  localStorage.getItem(USER_EMAIL_KEY) ?? "guest@docintel.ai";

export const getUserName = () =>
  localStorage.getItem(USER_NAME_KEY) ?? "Guest User";

export const getUserProfile = () => ({
  name: getUserName(),
  email: getUserEmail(),
  workspace: "Pro Workspace",
  status: "Ready",
  role: "user",
});

export const persistUserSession = (
  email: string,
  fullName?: string,
  role?: string,
) => {
  localStorage.setItem(USER_EMAIL_KEY, email);
  if (fullName?.trim()) {
    localStorage.setItem(USER_NAME_KEY, fullName.trim());
  }
  if (role) {
    localStorage.setItem("user_role", role);
  }
};

export const clearUserSession = () => {
  localStorage.removeItem(USER_EMAIL_KEY);
  localStorage.removeItem(USER_NAME_KEY);
  localStorage.removeItem("user_role");
};

export const fetchCurrentUserProfile = async () => {
  const response = await api.get<{
    full_name: string;
    email: string;
    role?: string;
  }>("/api/auth/me");

  persistUserSession(
    response.data.email,
    response.data.full_name,
    response.data.role ?? "user",
  );

  return response.data;
};

export const updateUserProfile = async (fullName: string) => {
  const response = await api.patch<{
    full_name: string;
    email: string;
    role?: string;
  }>("/api/auth/me", { full_name: fullName.trim() });

  persistUserSession(
    response.data.email,
    response.data.full_name,
    response.data.role ?? "user",
  );
  return response.data;
};

export const register = async (credentials: Credentials) => {
  const response = await api.post("/api/auth/register", credentials);
  persistUserSession(
    credentials.email,
    credentials.full_name ?? response.data?.full_name,
  );
  return response.data;
};

export const login = async (credentials: Credentials) => {
  const formData = new URLSearchParams();
  formData.set("username", credentials.email);
  formData.set("password", credentials.password);

  const response = await api.post<{ access_token: string }>(
    "/api/auth/login",
    formData,
    {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    },
  );
  localStorage.setItem(TOKEN_KEY, response.data.access_token);

  try {
    const profileResponse = await api.get<{
      full_name?: string;
      email: string;
      role?: string;
    }>("/api/auth/me");
    persistUserSession(
      profileResponse.data.email,
      profileResponse.data.full_name ?? credentials.email,
      profileResponse.data.role ?? "user",
    );
  } catch {
    persistUserSession(
      credentials.email,
      credentials.full_name ?? getUserName(),
      "user",
    );
  }

  return response.data;
};

export const logout = () => {
  localStorage.removeItem(TOKEN_KEY);
  clearUserSession();
};
