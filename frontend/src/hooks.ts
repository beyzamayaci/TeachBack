import { useCallback, useEffect, useState } from "react";
import { ApiError } from "./api/client";
import { getLang, translate } from "./i18n";

/** Loads data once (and on demand); exposes a plain error message. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(() => {
    setLoading(true);
    return fn().then((d) => { setData(d); setError(null); })
      .catch((e) => setError(errText(e)))
      .finally(() => setLoading(false));
  }, deps);
  useEffect(() => { load(); }, [load]);
  return { data, error, loading, reload: load, setData };
}

/** Backend messages are English; known ones are translated, and every error code has a Turkish fallback. */
export function errText(e: unknown): string {
  if (!(e instanceof ApiError)) return translate("Something went wrong.");
  const known = translate(e.message);
  if (known !== e.message || getLang() === "en") return known;
  return translate(`error:${e.code}`) === `error:${e.code}` ? e.message : translate(`error:${e.code}`);
}

export function formatDate(iso: string) {
  const d = new Date(iso);
  const now = new Date();
  const locale = getLang() === "tr" ? "tr-TR" : "en-GB";
  const time = d.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === now.toDateString()) return `${translate("today")}, ${time}`;
  return d.toLocaleDateString(locale, { weekday: "short", day: "numeric", month: "short" });
}
