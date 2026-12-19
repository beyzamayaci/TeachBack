import { useEffect, useRef, useState, type FormEvent } from "react";
import { PlusIcon } from "./Icons";

export interface PastCourse { name: string; result: "passed" | "failed" }
export interface LearningProfile {
  university: string; department: string; year: string; semester: string; pastCourses: PastCourse[];
}
export const profileKey = (userId: number) => `tb_profile_${userId}`;
export const loadProfile = (userId: number): LearningProfile | null => {
  try { return JSON.parse(localStorage.getItem(profileKey(userId)) ?? "null"); } catch { return null; }
};

interface Props { onSave: (p: LearningProfile) => void; onSkip: () => void }

/** Shown once after the first sign-up. Everything is optional; it only personalises the starting path. */
export default function LearningHistoryModal({ onSave, onSkip }: Props) {
  const [university, setUniversity] = useState("");
  const [department, setDepartment] = useState("");
  const [year, setYear] = useState("");
  const [semester, setSemester] = useState("");
  const [pastCourses, setPastCourses] = useState<PastCourse[]>([]);
  const [name, setName] = useState("");
  const [result, setResult] = useState<PastCourse["result"]>("passed");
  const first = useRef<HTMLInputElement>(null);

  useEffect(() => {
    first.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onSkip(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onSkip]);

  const addCourse = () => {
    const n = name.trim();
    if (!n || pastCourses.some((c) => c.name.toLowerCase() === n.toLowerCase())) return;
    setPastCourses([...pastCourses, { name: n, result }]);
    setName("");
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const pending = name.trim();
    const all = pending && !pastCourses.some((c) => c.name.toLowerCase() === pending.toLowerCase())
      ? [...pastCourses, { name: pending, result }] : pastCourses;
    onSave({ university: university.trim(), department: department.trim(), year, semester, pastCourses: all });
  };

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="lh-title">
      <form className="modal stack" onSubmit={submit} style={{ gap: 20 }}>
        <div className="stack" style={{ gap: 8 }}>
          <span className="eyebrow">Welcome · optional</span>
          <h2 id="lh-title" className="h2" style={{ fontSize: 34, lineHeight: "38px" }}>
            Tell us where you're <span className="accent">starting from.</span>
          </h2>
          <p className="muted">Your learning history helps us suggest a starting path. Skip anything you like. You can always explain a concept first.</p>
        </div>

        <div className="grid grid-2" style={{ gap: 14 }}>
          <div className="field"><label htmlFor="lh-uni">University</label>
            <input id="lh-uni" ref={first} className="input" value={university} onChange={(e) => setUniversity(e.target.value)} placeholder="Yasar University" /></div>
          <div className="field"><label htmlFor="lh-dep">Department</label>
            <input id="lh-dep" className="input" value={department} onChange={(e) => setDepartment(e.target.value)} placeholder="Software Engineering" /></div>
          <div className="field"><label htmlFor="lh-year">Year</label>
            <select id="lh-year" className="input" value={year} onChange={(e) => setYear(e.target.value)}>
              <option value="">Select</option>
              {["Prep", "1st year", "2nd year", "3rd year", "4th year", "Graduate"].map((y) => <option key={y}>{y}</option>)}
            </select></div>
          <div className="field"><label htmlFor="lh-sem">Semester</label>
            <select id="lh-sem" className="input" value={semester} onChange={(e) => setSemester(e.target.value)}>
              <option value="">Select</option>
              <option>Fall</option><option>Spring</option><option>Summer</option>
            </select></div>
        </div>

        <div className="field">
          <label htmlFor="lh-course">Courses you passed or failed before <span className="muted">(optional)</span></label>
          <div className="row" style={{ gap: 8 }}>
            <input id="lh-course" style={{ flex: "1 1 200px", width: "auto" }} className="input" value={name} placeholder="e.g. Discrete Mathematics"
              onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addCourse(); } }} />
            <div className="seg" role="group" aria-label="Result">
              <button type="button" aria-pressed={result === "passed"} onClick={() => setResult("passed")}>Passed</button>
              <button type="button" aria-pressed={result === "failed"} onClick={() => setResult("failed")}>Failed</button>
            </div>
            <button type="button" className="btn" onClick={addCourse} aria-label="Add course" style={{ padding: "10px 12px" }}><PlusIcon /></button>
          </div>
          {pastCourses.length > 0 && (
            <div className="row" style={{ gap: 8 }}>
              {pastCourses.map((c) => (
                <span key={c.name} className={`chip${c.result === "failed" ? "" : " violet"}`}>
                  {c.name} · {c.result === "passed" ? "Passed" : "Failed"}
                  <button type="button" className="link-btn" style={{ minHeight: 0, color: "inherit" }} aria-label={`Remove ${c.name}`}
                    onClick={() => setPastCourses(pastCourses.filter((x) => x.name !== c.name))}>×</button>
                </span>
              ))}
            </div>
          )}
          <span className="hint">Only used to personalise your starting path.</span>
        </div>

        <div className="row between">
          <button type="button" className="link-btn" onClick={onSkip}>Skip for now</button>
          <button type="submit" className="btn primary">Save and continue</button>
        </div>
      </form>
    </div>
  );
}
