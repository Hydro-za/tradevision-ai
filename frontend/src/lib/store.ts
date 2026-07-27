import { create } from "zustand";
import { api } from "./api";

interface AuthState {
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string, rememberMe: boolean) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  hydrate: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  isAuthenticated: false,
  isLoading: true,

  hydrate: () => {
    const token = typeof window !== "undefined" ? localStorage.getItem("tv_access_token") : null;
    set({ isAuthenticated: !!token, isLoading: false });
  },

  login: async (email, password, rememberMe) => {
    const { data } = await api.post("/api/auth/login", {
      email,
      password,
      remember_me: rememberMe,
    });
    localStorage.setItem("tv_access_token", data.access_token);
    localStorage.setItem("tv_refresh_token", data.refresh_token);
    set({ isAuthenticated: true });
  },

  register: async (email, password, fullName) => {
    const { data } = await api.post("/api/auth/register", {
      email,
      password,
      full_name: fullName,
    });
    localStorage.setItem("tv_access_token", data.access_token);
    localStorage.setItem("tv_refresh_token", data.refresh_token);
    set({ isAuthenticated: true });
  },

  logout: () => {
    localStorage.removeItem("tv_access_token");
    localStorage.removeItem("tv_refresh_token");
    set({ isAuthenticated: false });
    window.location.href = "/login";
  },
}));
