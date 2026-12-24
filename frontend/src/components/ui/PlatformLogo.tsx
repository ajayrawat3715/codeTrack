"use client";

import type { SupportedPlatform } from "@/types/api";

export function PlatformLogo({
  platform,
  className = "h-5 w-5",
}: {
  platform: SupportedPlatform | string;
  className?: string;
}) {
  switch (platform.toLowerCase()) {
    case "leetcode":
      return (
        <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden="true">
          <path
            d="M13.48 3.1a1.15 1.15 0 0 1 1.62 0l1.18 1.18a1.15 1.15 0 0 1 0 1.62l-5.73 5.73a2.2 2.2 0 0 0 0 3.11l1.77 1.77a2.2 2.2 0 0 0 3.11 0l2.24-2.24a1.15 1.15 0 1 1 1.62 1.62l-2.24 2.24a4.5 4.5 0 0 1-6.36 0l-1.77-1.77a4.5 4.5 0 0 1 0-6.36l4.56-4.56Z"
            fill="#F59E0B"
          />
          <path
            d="M10.2 13.8a1.1 1.1 0 0 1 1.1-1.1h7.6a1.1 1.1 0 1 1 0 2.2h-7.6a1.1 1.1 0 0 1-1.1-1.1Z"
            fill="#1E293B"
          />
          <path
            d="M14.7 6.2a1.1 1.1 0 0 1 1.56 0l2.54 2.54a1.1 1.1 0 1 1-1.56 1.56L14.7 7.76a1.1 1.1 0 0 1 0-1.56Z"
            fill="#D97706"
          />
        </svg>
      );

    case "codeforces":
      return (
        <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden="true">
          <rect x="3" y="9" width="4.5" height="11" rx="1.4" fill="#FACC15" />
          <rect x="9.75" y="4" width="4.5" height="16" rx="1.4" fill="#0284C7" />
          <rect x="16.5" y="11" width="4.5" height="9" rx="1.4" fill="#EF4444" />
        </svg>
      );

    case "atcoder":
      return (
        <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden="true">
          <rect x="2.5" y="2.5" width="19" height="19" rx="5.5" fill="#ECFDF5" stroke="#10B981" strokeWidth="1.6" />
          <path
            d="M12 6.5 6.8 17.2h2.5l1.1-2.4h3.2l1.1 2.4h2.5L12 6.5Zm-.7 6.2.7-1.6.7 1.6h-1.4Z"
            fill="#047857"
          />
        </svg>
      );

    case "codechef":
      return (
        <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden="true">
          <path
            d="M7.5 11.2a4.5 4.5 0 0 1 9 0v1.3h1.2a2.3 2.3 0 0 1 .4 4.56V18.5a2 2 0 0 1-2 2H7.9a2 2 0 0 1-2-2v-1.44a2.3 2.3 0 0 1 .4-4.56H7.5v-1.3Z"
            fill="#8B5CF6"
            fillOpacity="0.2"
            stroke="#7C3AED"
            strokeWidth="1.6"
          />
          <path d="M9.5 15.5h5M10 18h4" stroke="#6D28D9" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );

    default:
      return (
        <svg viewBox="0 0 24 24" className={className} fill="none" aria-hidden="true">
          <circle cx="12" cy="12" r="9" stroke="#EA580C" strokeWidth="2" />
          <path d="m9.5 9-2.5 3 2.5 3M14.5 9l2.5 3-2.5 3" stroke="#EA580C" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      );
  }
}
