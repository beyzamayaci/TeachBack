import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, setUnauthorizedHandler, tokenStore } from "../api/client";
import type { User } from "../api/types";

interface AuthValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (full_name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}
const Ctx = createContext<AuthValue | null>(null);

/** Marks that the learning-history popup must be shown once, right after the first sign-up. */
export const onboardingKey = (userId: number) => `tb_onboarding_${userId}`;

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(!!tokenStore.get());

  const logout = useCallback(() => { tokenStore.clear(); setUser(null); }, []);
  useEffect(() => { setUnauthorizedHandler(logout); }, [logout]);
  useEffect(() => {
    if (!tokenStore.get()) return;
    api.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false));
  }, []);

  const value = useMemo<AuthValue>(() => ({
    user, loading, logout,
    login: async (email, password) => {
      const r = await api.login({ email, password });
      tokenStore.set(r.access_token); setUser(r.user);
    },
    register: async (full_name, email, password) => {
      const r = await api.register({ full_name, email, password });
      tokenStore.set(r.access_token);
      localStorage.setItem(onboardingKey(r.user.id), "pending");
      setUser(r.user);
    },
  }), [user, loading, logout]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth must be used inside AuthProvider");
  return v;
}
