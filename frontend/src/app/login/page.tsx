"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { useAuthStore } from "@/lib/store";
import { extractErrorMessage } from "@/lib/api";
import { Button } from "@/components/Button";

export default function LoginPage() {
  const router = useRouter();
  const login = useAuthStore((s) => s.login);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await login(email, password, rememberMe);
      router.push("/dashboard");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <motion.form
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        onSubmit={handleSubmit}
        className="w-full max-w-sm rounded-lg border border-border bg-surface p-6"
      >
        <div className="mb-6 text-center">
          <div className="mx-auto mb-2 h-2 w-2 rounded-full bg-gold" />
          <h1 className="text-xl font-semibold">
            TradeVision <span className="text-gold">AI</span>
          </h1>
          <p className="mt-1 text-sm text-white/40">Sign in to your account</p>
        </div>

        <label className="mb-3 block text-sm">
          <span className="mb-1 block text-white/60">Email</span>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-md border border-border bg-surfaceMuted px-3 py-2 text-white focus:border-gold focus:outline-none"
          />
        </label>

        <label className="mb-3 block text-sm">
          <span className="mb-1 block text-white/60">Password</span>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-md border border-border bg-surfaceMuted px-3 py-2 text-white focus:border-gold focus:outline-none"
          />
        </label>

        <div className="mb-4 flex items-center justify-between text-xs">
          <label className="flex items-center gap-2 text-white/50">
            <input type="checkbox" checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)} />
            Remember me
          </label>
          <Link href="/forgot-password" className="text-gold hover:underline">
            Forgot password?
          </Link>
        </div>

        {error && <p className="mb-3 text-sm text-sell">{error}</p>}

        <Button type="submit" disabled={isSubmitting} className="w-full">
          {isSubmitting ? "Signing in..." : "Sign in"}
        </Button>

        <p className="mt-4 text-center text-sm text-white/40">
          No account?{" "}
          <Link href="/register" className="text-gold hover:underline">
            Register
          </Link>
        </p>
      </motion.form>
    </div>
  );
}
