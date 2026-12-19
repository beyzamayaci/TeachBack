import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { TR } from "./locales/tr";

export type Lang = "en" | "tr";
const KEY = "tb_lang";

const initial = (): Lang => {
  const saved = localStorage.getItem(KEY);
  if (saved === "tr" || saved === "en") return saved;
  return navigator.language?.toLowerCase().startsWith("tr") ? "tr" : "en";
};

/** Module-level copy so non-React code (API client, error helpers) can read the language too. */
let current: Lang = initial();
export const getLang = (): Lang => current;

/** English source text is the key. {name} placeholders are filled from `vars`. Missing keys fall back to English. */
export function translate(text: string, vars?: Record<string, string | number>, lang: Lang = current): string {
  const base = lang === "tr" ? TR[text] ?? text : text;
  return vars ? base.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`)) : base;
}

interface Ctx { lang: Lang; setLang: (l: Lang) => void; t: (text: string, vars?: Record<string, string | number>) => string }
const LangContext = createContext<Ctx | null>(null);

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(current);
  const setLang = useCallback((l: Lang) => { current = l; localStorage.setItem(KEY, l); setLangState(l); }, []);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  const value = useMemo<Ctx>(() => ({ lang, setLang, t: (text, vars) => translate(text, vars, lang) }), [lang, setLang]);
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>;
}

export function useLang() {
  const v = useContext(LangContext);
  if (!v) throw new Error("useLang must be used inside LangProvider");
  return v;
}
export const useT = () => useLang().t;

/** TR | EN switch. */
export function LangSwitch() {
  const { lang, setLang } = useLang();
  return (
    <div className="seg" role="group" aria-label="Language / Dil" style={{ boxShadow: "var(--shadow-sm)" }}>
      {(["tr", "en"] as const).map((l) => (
        <button key={l} type="button" aria-pressed={lang === l} onClick={() => setLang(l)} lang={l}
          style={{ minHeight: 36, padding: "4px 12px", fontSize: 13 }}>{l.toUpperCase()}</button>
      ))}
    </div>
  );
}
