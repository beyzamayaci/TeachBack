import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { useT } from "../i18n";
import { PlusIcon } from "./Icons";

export interface PastCourse { name: string; result: "passed" | "failed" }
export interface LearningProfile {
  university: string; department: string; year: string; semester: string; pastCourses: PastCourse[]; share: boolean;
}
export const profileKey = (userId: number) => `tb_profile_${userId}`;
export const loadProfile = (userId: number): LearningProfile | null => {
  try { return JSON.parse(localStorage.getItem(profileKey(userId)) ?? "null"); } catch { return null; }
};

interface Props { onSave: (p: LearningProfile) => void; onSkip: () => void }
const YEARS = ["Prep", "1st year", "2nd year", "3rd year", "4th year", "Graduate"];
const SEMESTERS = ["Fall", "Spring", "Summer"];

/** Shown once after the first sign-up. Everything is optional; it only personalises the starting path.
 *  Pressing Enter in a field never closes or submits it: only the buttons do. */
export default function LearningHistoryModal({ onSave, onSkip }: Props) {
  const t = useT();
  const [university, setUniversity] = useState("");
  const [department, setDepartment] = useState("");
  const [year, setYear] = useState("");
  const [semester, setSemester] = useState("");
  const [pastCourses, setPastCourses] = useState<PastCourse[]>([]);
  const [share, setShare] = useState(true);
  const [name, setName] = useState("");
  const [result, setResult] = useState<PastCourse["result"]>("passed");
  const first = useRef<HTMLInputElement>(null);

  useEffect(() => {
    first.current?.focus();
    const onKey = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") onSkip(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onSkip]);

  const addCourse = () => {
    const n = name.trim();
    if (!n || pastCourses.some((c) => c.name.toLowerCase() === n.toLowerCase())) return;
    setPastCourses([...pastCourses, { name: n, result }]);
    setName("");
  };
  const save = () => {
    const pending = name.trim();
    const all = pending && !pastCourses.some((c) => c.name.toLowerCase() === pending.toLowerCase())
      ? [...pastCourses, { name: pending, result }] : pastCourses;
    onSave({ university: university.trim(), department: department.trim(), year, semester, pastCourses: all, share });
  };
  // Enter must not submit the form. In the course field it adds the course instead.
  const onKeyDown = (e: KeyboardEvent<HTMLFormElement>) => {
    if (e.key !== "Enter") return;
    const target = e.target as HTMLElement;
    if (target.tagName === "BUTTON") return; // Enter on a focused button still presses that button
    e.preventDefault();
    if (target.id === "lh-course") addCourse();
  };

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="lh-title">
      <form className="modal stack" onSubmit={(e: FormEvent) => e.preventDefault()} onKeyDown={onKeyDown} style={{ gap: 20 }}>
        <div className="stack" style={{ gap: 8 }}>
          <span className="eyebrow">{t("Welcome · optional")}</span>
          <h2 id="lh-title" className="h2" style={{ fontSize: 34, lineHeight: "38px" }}>
            {t("Tell us where you're")} <span className="accent">{t("starting from.")}</span>
          </h2>
          <p className="muted">{t("Your learning history helps us suggest a starting path. Skip anything you like. You can always explain a concept first.")}</p>
        </div>

        <div className="grid grid-2" style={{ gap: 14 }}>
          <div className="field"><label htmlFor="lh-uni">{t("University")}</label>
            <input id="lh-uni" ref={first} className="input" value={university} onChange={(e) => setUniversity(e.target.value)} placeholder="Yasar University" /></div>
          <div className="field"><label htmlFor="lh-dep">{t("Department")}</label>
            <input id="lh-dep" className="input" value={department} onChange={(e) => setDepartment(e.target.value)} placeholder={t("Software Engineering")} /></div>
          <div className="field"><label htmlFor="lh-year">{t("Year")}</label>
            <select id="lh-year" className="input" value={year} onChange={(e) => setYear(e.target.value)}>
              <option value="">{t("Select")}</option>
              {YEARS.map((y) => <option key={y} value={y}>{t(y)}</option>)}
            </select></div>
          <div className="field"><label htmlFor="lh-sem">{t("Semester")}</label>
            <select id="lh-sem" className="input" value={semester} onChange={(e) => setSemester(e.target.value)}>
              <option value="">{t("Select")}</option>
              {SEMESTERS.map((s) => <option key={s} value={s}>{t(s)}</option>)}
            </select></div>
        </div>

        <div className="field">
          <label htmlFor="lh-course">{t("Courses you passed or failed before")} <span className="muted">{t("(optional)")}</span></label>
          <div className="row" style={{ gap: 8 }}>
            <input id="lh-course" style={{ flex: "1 1 200px", width: "auto" }} className="input" value={name} placeholder={t("e.g. Discrete Mathematics")}
              onChange={(e) => setName(e.target.value)} />
            <div className="seg" role="group" aria-label={t("Result")}>
              <button type="button" aria-pressed={result === "passed"} onClick={() => setResult("passed")}>{t("Passed")}</button>
              <button type="button" aria-pressed={result === "failed"} onClick={() => setResult("failed")}>{t("Failed")}</button>
            </div>
            <button type="button" className="btn" onClick={addCourse} aria-label={t("Add course")} style={{ padding: "10px 12px" }}><PlusIcon /></button>
          </div>
          {pastCourses.length > 0 && (
            <div className="row" style={{ gap: 8 }}>
              {pastCourses.map((c) => (
                <span key={c.name} className={`chip${c.result === "failed" ? "" : " violet"}`}>
                  {c.name} · {c.result === "passed" ? t("Passed") : t("Failed")}
                  <button type="button" className="link-btn" style={{ minHeight: 0, color: "inherit" }} aria-label={t("Remove {name}", { name: c.name })}
                    onClick={() => setPastCourses(pastCourses.filter((x) => x.name !== c.name))}>×</button>
                </span>
              ))}
            </div>
          )}
          <span className="hint">{t("Used to personalise your starting path.")}</span>
        </div>

        <label className="row" style={{ gap: 10, alignItems: "flex-start", flexWrap: "nowrap", cursor: "pointer" }}>
          <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} style={{ width: 20, height: 20, marginTop: 3, accentColor: "var(--violet)" }} />
          <span className="body-sm"><b>{t("Share anonymously with my school")}</b><br />
            <span className="muted">{t("Students from your university and department see which terms are hard for most of them. Only counts are shared, never names or what you wrote. You can turn this off any time.")}</span></span>
        </label>

        <div className="row between">
          <button type="button" className="link-btn" onClick={onSkip}>{t("Skip for now")}</button>
          <button type="button" className="btn primary" onClick={save}>{t("Save and continue")}</button>
        </div>
      </form>
    </div>
  );
}
