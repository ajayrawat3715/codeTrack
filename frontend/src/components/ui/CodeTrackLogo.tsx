"use client";

import { useId } from "react";

export function CodeTrackLogo({
  size = "md",
  variant = "peach",
  className = "",
}: {
  size?: "sm" | "md" | "lg";
  variant?: "peach" | "brand";
  className?: string;
}) {
  const uid = useId().replace(/:/g, "");
  const gradId = `ct-bg-${uid}`;
  const glowId = `ct-track-${uid}`;

  const dims =
    size === "sm"
      ? "h-9 w-9"
      : size === "lg"
      ? "h-12 w-12"
      : "h-10 w-10";

  return (
    <svg
      viewBox="0 0 44 44"
      className={`${dims} shrink-0 drop-shadow-md ${className}`}
      fill="none"
      aria-hidden="true"
    >
      <defs>
        {variant === "peach" ? (
          <linearGradient id={gradId} x1="4" y1="2" x2="40" y2="42" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FB923C" />
            <stop offset="55%" stopColor="#EA580C" />
            <stop offset="100%" stopColor="#F43F5E" />
          </linearGradient>
        ) : (
          <linearGradient id={gradId} x1="4" y1="2" x2="40" y2="42" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#6366F1" />
            <stop offset="52%" stopColor="#A855F7" />
            <stop offset="100%" stopColor="#F97316" />
          </linearGradient>
        )}
        <linearGradient id={glowId} x1="12" y1="30" x2="33" y2="12" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#FDE68A" />
          <stop offset="100%" stopColor="#FFFFFF" />
        </linearGradient>
      </defs>

      {/* Rounded squircle badge with subtle top glass rim */}
      <rect x="2" y="2" width="40" height="40" rx="12" fill={`url(#${gradId})`} />
      <rect
        x="2.75"
        y="2.75"
        width="38.5"
        height="38.5"
        rx="11.25"
        stroke="rgba(255,255,255,0.28)"
        strokeWidth="1.5"
      />

      {/* Left code bracket `<` */}
      <path
        d="M14.5 16L9 22L14.5 28"
        stroke="#FFFFFF"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Ascending streak / rating track line across the center */}
      <path
        d="M15.5 27.5L20.5 21.5L24.5 24.5L30.5 15.5"
        stroke={`url(#${glowId})`}
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Right code bracket `>` */}
      <path
        d="M29.5 16L35 22L29.5 28"
        stroke="#FFFFFF"
        strokeOpacity="0.9"
        strokeWidth="2.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Peak streak dot */}
      <circle cx="30.5" cy="15.5" r="2.3" fill="#FEF08A" stroke="#FFFFFF" strokeWidth="1.2" />
    </svg>
  );
}
