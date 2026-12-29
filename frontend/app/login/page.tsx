"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { OrbitBackdrop } from "@/components/OrbitBackdrop";
import { useAuth } from "@/lib/auth";
import { ApiError } from "@/lib/api";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      router.push("/dashboard");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to sign in. Check credentials."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen bg-black text-white">
      <OrbitBackdrop subtle />
      <Navbar />

      <main className="relative z-10 mx-auto flex min-h-[calc(100vh-56px)] max-w-[420px] items-center px-5 py-16">
        <div className="orbit-glass w-full rounded-2xl p-7">
          <h1 className="text-[22px] font-medium tracking-[-0.03em]">Sign in</h1>
          <p className="mt-1.5 text-[13px] text-white/50">
            Access your internal hiring workspace with your JWT session account.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="mb-1.5 block text-[12px] text-white/70">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="orbit-input"
                placeholder="you@company.com"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-[12px] text-white/70">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="orbit-input"
                placeholder="••••••••"
              />
            </div>

            {error && (
              <div className="rounded-[10px] border border-rose-400/35 bg-rose-400/10 px-3 py-2 text-[12px] text-rose-200">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="orbit-btn-solid h-10 w-full"
            >
              {submitting ? "Signing in..." : "Continue"}
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
