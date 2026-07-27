import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export { API_URL };

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("tv_access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

function clearSessionAndRedirect() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("tv_access_token");
  localStorage.removeItem("tv_refresh_token");
  if (window.location.pathname !== "/login") {
    window.location.href = "/login";
  }
}

interface RetriableConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

// Single in-flight refresh shared across concurrent 401s, so five parallel
// requests that all expire at once don't each fire their own refresh call.
let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  const refreshToken = localStorage.getItem("tv_refresh_token");
  if (!refreshToken) throw new Error("No refresh token available");

  const { data } = await axios.post(`${API_URL}/api/auth/refresh`, {
    refresh_token: refreshToken,
  });
  localStorage.setItem("tv_access_token", data.access_token);
  localStorage.setItem("tv_refresh_token", data.refresh_token);
  return data.access_token;
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetriableConfig | undefined;

    if (error.response?.status !== 401 || !config || config._retried || typeof window === "undefined") {
      return Promise.reject(error);
    }

    // The login/register/refresh calls themselves failing with 401 should
    // never trigger a refresh attempt — that would loop.
    if (config.url?.includes("/api/auth/")) {
      return Promise.reject(error);
    }

    config._retried = true;

    try {
      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null;
        });
      }
      const newToken = await refreshPromise;
      config.headers.Authorization = `Bearer ${newToken}`;
      return api(config);
    } catch {
      clearSessionAndRedirect();
      return Promise.reject(error);
    }
  }
);

export function extractErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.detail || error.message || "Something went wrong.";
  }
  return "Something went wrong.";
}
