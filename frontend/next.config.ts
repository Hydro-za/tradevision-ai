import type { NextConfig } from "next";
import withSerwistInit from "@serwist/next";
import { withSentryConfig } from "@sentry/nextjs";

// NEXT_PUBLIC_* env vars are inlined into the client bundle AT BUILD TIME.
// If this isn't set before a production build runs, the app silently ships
// with a hardcoded localhost fallback — every visitor's browser would try
// to call http://localhost:8000, which obviously doesn't exist for them.
// Fail loudly here instead of shipping a build that "succeeds" but is broken.
//
// This checks the actual CLI subcommand (process.argv[2] === "build") rather
// than NODE_ENV or Next's PHASE_PRODUCTION_BUILD constant — both were tried
// first and both were wrong: NODE_ENV=production gets set by multiple Next.js
// commands, and `next lint` internally loads config using the SAME
// PHASE_PRODUCTION_BUILD phase as `next build` (confirmed by reading
// next/dist/cli/next-lint.js — not documented, easy to get wrong). Checking
// the literal subcommand is the only signal that's actually build-specific.
const isRunningNextBuild = process.argv[2] === "build";

if (isRunningNextBuild && !process.env.NEXT_PUBLIC_API_URL) {
  throw new Error(
    "NEXT_PUBLIC_API_URL is not set. This must be set before building for " +
      "production (e.g. in Vercel's Environment Variables) — otherwise the " +
      "app bakes in a localhost fallback that won't work for any real user."
  );
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  images: {
    remotePatterns: [{ protocol: "https", hostname: "**" }],
  },
};

const withSerwist = withSerwistInit({
  swSrc: "src/app/sw.ts",
  swDest: "public/sw.js",
  reloadOnOnline: false,
  disable: process.env.NODE_ENV === "development",
});

const configWithSerwist = withSerwist(nextConfig);

// Sentry upload of source maps only runs when SENTRY_AUTH_TOKEN is set
// (e.g. in CI/production) — it's a silent no-op locally otherwise.
export default withSentryConfig(configWithSerwist, {
  silent: true,
  sourcemaps: {
    deleteSourcemapsAfterUpload: true,
  },
  webpack: {
    treeshake: {
      removeDebugLogging: true,
    },
  },
});
