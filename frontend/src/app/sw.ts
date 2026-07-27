import { defaultCache } from "@serwist/next/worker";
import type { PrecacheEntry, SerwistGlobalConfig } from "serwist";
import { NetworkOnly, Serwist } from "serwist";

declare global {
  interface WorkerGlobalScope extends SerwistGlobalConfig {
    __SW_MANIFEST: (PrecacheEntry | string)[] | undefined;
  }
}

declare const self: ServiceWorkerGlobalScope;

// The FastAPI backend (Railway) is a different origin from this frontend
// (Vercel). It must never be routed through Workbox's caching strategies:
//   - auth/mutation calls are POST, and the Cache API can only store GET
//     responses. If a caching strategy's cache.put() ever gets called on
//     a non-GET request/response, the fetch event's handler throws, and
//     Chrome reports that as "FetchEvent ... resulted in a network error
//     response" instead of the real (often CORS) failure underneath.
//   - even GET calls to the API should always hit the network directly,
//     so a login/register/history call never silently serves stale or
//     cached data.
// NetworkOnly here means "pass this request straight through, exactly as
// if there were no service worker at all" — no caching, no interception.
const apiOrigin = process.env.NEXT_PUBLIC_API_URL
  ? new URL(process.env.NEXT_PUBLIC_API_URL).origin
  : undefined;

const serwist = new Serwist({
  precacheEntries: self.__SW_MANIFEST,
  skipWaiting: true,
  clientsClaim: true,
  navigationPreload: true,
  runtimeCaching: [
    {
      matcher: ({ url, request }) =>
        (apiOrigin !== undefined && url.origin === apiOrigin) || request.method !== "GET",
      handler: new NetworkOnly(),
    },
    ...defaultCache,
  ],
});

serwist.addEventListeners();
