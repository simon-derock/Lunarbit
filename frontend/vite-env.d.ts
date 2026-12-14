/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Browser-safe public API origin; leave unset to use the same-origin proxies. */
  readonly VITE_LUNARBIT_API_URL?: string;
  /** "enabled" only in a private, access-controlled build whose proxy forwards the private chat. */
  readonly VITE_LUNARBIT_PRIVATE_CHAT?: string;
  /** "enabled" for the static site: read exported files under /data instead of calling an API. */
  readonly VITE_LUNARBIT_STATIC_DATA?: string;
}
