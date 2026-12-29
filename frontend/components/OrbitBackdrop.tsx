import React from "react";

/**
 * Pure-CSS + subtle SVG celestial orbital backdrop inspired by the Orbit design.
 * Keeps the black minimalist canvas crisp without heavy video payloads.
 */
export function OrbitBackdrop({ subtle = false }: { subtle?: boolean }) {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-black"
    >
      {/* Horizon glow */}
      <div
        className={`absolute left-1/2 -translate-x-1/2 rounded-full blur-3xl ${
          subtle
            ? "bottom-[-38%] h-[62vh] w-[120vw] opacity-25"
            : "bottom-[-30%] h-[72vh] w-[135vw] opacity-55"
        }`}
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(168,178,255,0.42) 0%, rgba(92,102,188,0.22) 32%, rgba(0,0,0,0) 72%)",
        }}
      />

      {/* Orbital planet rim */}
      <div
        className={`absolute left-1/2 -translate-x-1/2 rounded-full border border-white/15 ${
          subtle
            ? "bottom-[-78vh] h-[110vh] w-[140vw] opacity-40"
            : "bottom-[-68vh] h-[110vh] w-[150vw] opacity-75"
        }`}
        style={{
          boxShadow:
            "0 -18px 80px rgba(210,220,255,0.22), inset 0 2px 30px rgba(255,255,255,0.12)",
          background:
            "radial-gradient(ellipse at 50% 0%, rgba(35,38,58,0.55) 0%, rgba(0,0,0,0.96) 35%, #000 100%)",
        }}
      />

      {/* Subtle starfield specks */}
      <svg
        className="absolute inset-0 h-full w-full opacity-35"
        xmlns="http://www.w3.org/2000/svg"
      >
        <circle cx="12%" cy="18%" r="0.9" fill="#fff" opacity="0.6" />
        <circle cx="24%" cy="32%" r="0.7" fill="#fff" opacity="0.4" />
        <circle cx="38%" cy="12%" r="0.8" fill="#fff" opacity="0.5" />
        <circle cx="52%" cy="22%" r="0.6" fill="#fff" opacity="0.35" />
        <circle cx="67%" cy="15%" r="1.0" fill="#fff" opacity="0.55" />
        <circle cx="79%" cy="29%" r="0.7" fill="#fff" opacity="0.45" />
        <circle cx="88%" cy="19%" r="0.9" fill="#fff" opacity="0.6" />
        <circle cx="16%" cy="54%" r="0.6" fill="#fff" opacity="0.3" />
        <circle cx="84%" cy="48%" r="0.8" fill="#fff" opacity="0.4" />
      </svg>

      {/* Contrast veil */}
      <div className="absolute inset-0 bg-black/15" />
    </div>
  );
}
