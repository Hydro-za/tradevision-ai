"use client";

import { useEffect, useState } from "react";
import { User as UserIcon } from "lucide-react";
import { api, extractErrorMessage } from "@/lib/api";
import { User } from "@/types";

export default function ProfilePage() {
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const { data } = await api.get("/api/auth/me");
        setUser(data);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setIsLoading(false);
      }
    }
    load();
  }, []);

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-2xl font-semibold">Profile</h1>
      <p className="mt-1 text-sm text-white/40">Your account details.</p>

      <div className="mt-6 rounded-xl border border-border bg-surface p-6">
        {isLoading && <p className="text-sm text-white/40">Loading...</p>}
        {error && <p className="text-sm text-sell">{error}</p>}
        {user && (
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center rounded-full border border-gold/30 bg-gold/10">
              <UserIcon size={24} className="text-gold" />
            </div>
            <div>
              <p className="text-lg font-medium text-white">{user.full_name}</p>
              <p className="text-sm text-white/50">{user.email}</p>
              <p className="mt-1 text-xs text-white/30">
                Member since {new Date(user.created_at).toLocaleDateString()}
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
