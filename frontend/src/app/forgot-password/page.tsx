"use client";

import { useState } from "react";
import Link from "next/link";
import { api, extractErrorMessage } from "@/lib/api";
import { Button } from "@/components/Button";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await api.post("/api/auth/forgot-password", { email });
      setSent(true);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <form onSubmit={handleSubmit} className="w-full max-w-sm rounded-lg border border-border bg-surface p-6">
        <h1 className="mb-1 text-xl font-semibold">Reset your password</h1>
        <p className="mb-6 text-sm text-white/40">We&apos;ll send a reset link if that email has an account.</p>

        {sent ? (
          <p className="text-sm text-buy">Check your email for a reset link.</p>
        ) : (
          <>
            <label className="mb-4 block text-sm">
              <span className="mb-1 block text-white/60">Email</span>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-md border border-border bg-surfaceMuted px-3 py-2 text-white focus:border-gold focus:outline-none"
              />
            </label>
            {error && <p className="mb-3 text-sm text-sell">{error}</p>}
            <Button type="submit" disabled={isSubmitting} className="w-full">
              {isSubmitting ? "Sending..." : "Send reset link"}
            </Button>
          </>
        )}

        <p className="mt-4 text-center text-sm text-white/40">
          <Link href="/login" className="text-gold hover:underline">
            Back to sign in
          </Link>
        </p>
      </form>
    </div>
  );
}
