"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Menu, X, LogOut } from "lucide-react";
import { useAuth } from "@/lib/auth";

export function OrbitLogo() {
  return (
    <span className="inline-flex items-center gap-2.5 text-white">
      <svg
        width="26"
        height="16"
        viewBox="0 0 26 16"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0"
      >
        <ellipse
          cx="13"
          cy="8"
          rx="11.5"
          ry="4.2"
          transform="rotate(-14 13 8)"
          stroke="currentColor"
          strokeWidth="1.4"
          strokeOpacity="0.92"
        />
        <circle cx="13" cy="8" r="3.4" fill="currentColor" />
      </svg>
      <span className="text-[17px] font-medium tracking-[-0.02em] leading-none">
        Orbit Screen
      </span>
    </span>
  );
}

export function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  const navLinks = user
    ? [
        { href: "/dashboard", label: "Jobs" },
        ...(user.role === "admin"
          ? [{ href: "/audit-logs", label: "Audit Logs" }]
          : []),
      ]
    : [
        { href: "/#features", label: "Pipeline" },
        { href: "/#architecture", label: "Architecture" },
        { href: "/#security", label: "Audit Trail" },
      ];

  const handleLogout = () => {
    logout();
    router.push("/");
  };

  return (
    <header className="sticky top-0 z-40 w-full border-b border-white/[0.06] bg-black/50 backdrop-blur-xl">
      <div className="mx-auto flex h-14 max-w-[1120px] items-center justify-between px-5">
        <Link href={user ? "/dashboard" : "/"} className="shrink-0">
          <OrbitLogo />
        </Link>

        <nav className="hidden items-center gap-7 md:flex">
          {navLinks.map((link) => {
            const active = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`text-[12.5px] font-medium tracking-[-0.02em] transition ${
                  active ? "text-white" : "text-white/75 hover:text-white"
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          {user ? (
            <>
              <span className="rounded-full border border-white/15 bg-white/[0.06] px-2.5 py-1 text-[11px] font-medium text-white/80">
                {user.full_name} · {user.role.replace("_", " ")}
              </span>
              <button
                onClick={handleLogout}
                className="orbit-btn-ghost h-9 px-3 text-[12px] gap-1.5"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign out
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="orbit-btn-ghost h-9 px-4 text-[12px]">
                Sign in
              </Link>
              <Link href="/dashboard" className="orbit-btn-solid h-9 px-4 text-[12px]">
                Open app
              </Link>
            </>
          )}
        </div>

        <button
          onClick={() => setOpen(!open)}
          aria-label="Toggle menu"
          className="inline-flex h-9 w-9 items-center justify-center rounded-[10px] border border-white/25 text-white md:hidden"
        >
          {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-white/10 bg-black/95 px-5 py-4 md:hidden">
          <div className="flex flex-col gap-2">
            {navLinks.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setOpen(false)}
                className="rounded-lg px-3 py-2 text-sm text-white/85 hover:bg-white/10"
              >
                {link.label}
              </Link>
            ))}
            {user ? (
              <button
                onClick={() => {
                  setOpen(false);
                  handleLogout();
                }}
                className="orbit-btn-ghost mt-2 w-full justify-center"
              >
                Sign out
              </button>
            ) : (
              <Link
                href="/login"
                onClick={() => setOpen(false)}
                className="orbit-btn-solid mt-2 w-full"
              >
                Sign in
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
