import { useState, type FormEvent } from "react";
import { api } from "../api/client";
import type { Community as CommunityData, ProfileData } from "../api/types";
import { errText, useLoad } from "../hooks";
import { useT } from "../i18n";
import { Spinner } from "../components/Status";
import { RobotAvatar } from "../components/Robot";

const YOUR_STATE: Record<string, { label: string; cls: string }> = {
  learned: { label: "You: learned", cls: "" },
  learning: { label: "You: getting there", cls: " yellow" },
  not_learned: { label: "You: not learned yet", cls: " yellow" },
  not_sure: { label: "You: not sure yet", cls: " violet" },
};

function ProfileForm({ initial, onSaved, onCancel }: { initial: ProfileData; onSaved: () => void; onCancel?: () => void }) {
  const t = useT();
  const [university, setUniversity] = useState(initial.university);
  const [department, setDepartment] = useState(initial.department);
  const [share, setShare] = useState(initial.share_with_community);
  const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await api.saveProfile({ ...initial, university: university.trim(), department: department.trim(), share_with_community: share }); onSaved(); }
    catch (x) { setErr(errText(x)); setBusy(false); }
  };
  return (
    <form className="card stack" onSubmit={submit}>
      <h3 className="h3">{t("Your school")}</h3>
      <div className="grid grid-2" style={{ gap: 14 }}>
        <div className="field"><label htmlFor="cp-uni">{t("University")}</label><input id="cp-uni" className="input" value={university} onChange={(e) => setUniversity(e.target.value)} placeholder="Yasar University" /></div>
        <div className="field"><label htmlFor="cp-dep">{t("Department")}</label><input id="cp-dep" className="input" value={department} onChange={(e) => setDepartment(e.target.value)} placeholder={t("Software Engineering")} /></div>
      </div>
      <label className="row" style={{ gap: 10, alignItems: "flex-start", flexWrap: "nowrap", cursor: "pointer" }}>
        <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} style={{ width: 20, height: 20, marginTop: 3, accentColor: "var(--violet)" }} />
        <span className="body-sm"><b>{t("Share anonymously with my school")}</b><br /><span className="muted">{t("Turning this off also hides the community view from you.")}</span></span>
      </label>
      {err && <div className="error-box" role="alert">{err}</div>}
      <div className="row">
        <button className="btn primary" disabled={busy || !university.trim() || !department.trim()}>{t("Save")}</button>
        {onCancel && <button type="button" className="btn" onClick={onCancel}>{t("Cancel")}</button>}
      </div>
    </form>
  );
}

export default function Community() {
  const t = useT();
  const [tick, setTick] = useState(0);
  const [editing, setEditing] = useState(false);
  const data = useLoad(() => api.community(), [tick]);
  const profile = useLoad(() => api.profile(), [tick]);
  const reload = () => { setEditing(false); setTick((n) => n + 1); };
  if (data.loading || profile.loading) return <Spinner />;
  const c: CommunityData | null = data.data;
  const p = profile.data;
  if (!c || !p) return <div className="error-box">{data.error ?? profile.error}</div>;

  return (
    <div className="stack-lg">
      <div className="row between" style={{ alignItems: "flex-start" }}>
        <div className="stack" style={{ gap: 8 }}>
          <span className="eyebrow">{t("Community")}</span>
          <h1 className="h1">{t("What your school finds")} <span className="accent">{t("hard")}</span></h1>
          <p className="muted" style={{ maxWidth: 640 }}>
            {c.university ? <b>{c.university} · {c.department}</b> : t("Tell us your school to see what students like you are learning.")}
            {c.university && <> {" · "}<button className="link-btn" style={{ minHeight: 0 }} onClick={() => setEditing(true)}>{t("Edit")}</button></>}
          </p>
        </div>
      </div>

      <div className="speech-row">
        <RobotAvatar />
        <div className="bubble"><p className="body-sm">{t("This is built from students of the same university and department who chose to share. I only show counts, never names or anything a student wrote, and only when at least {n} students are behind a number.", { n: c.min_students })}</p></div>
      </div>

      {(c.status === "no_profile" || editing) && <ProfileForm initial={p} onSaved={reload} onCancel={editing ? () => setEditing(false) : undefined} />}

      {c.status === "not_sharing" && (
        <div className="card dashed stack">
          <p>{t("You are not sharing, so the community view is hidden. Share anonymously to join and see it.")}</p>
          <div><button className="btn primary" onClick={async () => { await api.saveProfile({ ...p, share_with_community: true }); reload(); }}>{t("Share and show me")}</button></div>
        </div>
      )}

      {c.status === "too_few" && (
        <div className="card dashed"><p>{t("Not enough students from your school and department yet. We show the community view once at least {n} of you share. Invite classmates to TeachBack.", { n: c.min_students })}</p></div>
      )}

      {c.status === "ok" && (
        <>
          <p className="muted">{t("{n} students from your department share their progress.", { n: c.students ?? 0 })}</p>

          <section className="stack" aria-labelledby="hard-terms">
            <h2 className="h2" id="hard-terms">{t("Terms many students")} <span className="accent">{t("struggle with")}</span></h2>
            {c.struggling_terms.length === 0 ? <div className="card dashed"><p className="muted">{t("No term stands out yet. This fills in as more students finish a TeachBack.")}</p></div> : (
              <div className="card divided" style={{ padding: "8px 24px" }}>
                {c.struggling_terms.map((x) => (
                  <div key={`${x.course}-${x.term}`} className="stack" style={{ gap: 6, padding: "14px 0" }}>
                    <div className="row between">
                      <div className="row" style={{ gap: 10 }}>
                        <h3 className="h3" style={{ fontSize: 18 }}>{x.term}</h3>
                        <span className="chip violet">{x.course}</span>
                        {x.your_state && <span className={`chip${YOUR_STATE[x.your_state]?.cls ?? ""}`}>{t(YOUR_STATE[x.your_state]?.label ?? "")}</span>}
                      </div>
                      <b>{x.struggling_pct}%</b>
                    </div>
                    <div className="bar" role="img" aria-label={`${x.struggling_pct}%`}><span style={{ width: `${x.struggling_pct}%`, background: "var(--bar-partial)" }} /></div>
                    <p className="caption">{t("{a} of {b} students who tried it have not got it yet.", { a: x.struggling, b: x.students_assessed })}{x.not_learned > 0 ? ` ${t("{n} had a clear mix-up.", { n: x.not_learned })}` : ""}</p>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="stack" aria-labelledby="common-courses">
            <h2 className="h2" id="common-courses">{t("Courses students here")} <span className="accent">{t("also took")}</span></h2>
            {c.common_courses.length === 0 ? <div className="card dashed"><p className="muted">{t("No course is shared by enough students yet.")}</p></div> : (
              <div className="grid grid-3">
                {c.common_courses.map((x) => (
                  <div key={x.name} className="card sm stack" style={{ gap: 8 }}>
                    <div className="row between"><h3 className="h3" style={{ fontSize: 18 }}>{x.name}</h3>{x.you_have_it && <span className="chip">{t("You too")}</span>}</div>
                    <p className="caption">{t("{n} students", { n: x.students })}</p>
                    {x.examples.length > 0 ? (
                      <div className="stack" style={{ gap: 6 }}>
                        <p className="eyebrow" style={{ color: "var(--ink-muted)" }}>{t("Example terms")}</p>
                        <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexWrap: "wrap", gap: 6 }}>
                          {x.examples.map((e) => <li key={e.term} className={`chip${e.struggling_pct !== null && e.struggling_pct >= 50 ? " yellow" : ""}`}>{e.term}{e.struggling_pct !== null ? ` · ${e.struggling_pct}%` : ""}</li>)}
                        </ul>
                      </div>
                    ) : <p className="caption">{t("No example terms yet.")}</p>}
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
