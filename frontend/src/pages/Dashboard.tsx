import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { SessionListItem } from "../api/types";
import { useLoad, formatDate } from "../hooks";
import { ArrowIcon, FlameIcon, PlusIcon } from "../components/Icons";
import { CourseBar, Spinner } from "../components/Status";

const STEP_LABEL = { explain: "Explain it", clear_it_up: "Clear it up", use_it_for_real: "Use it for real" } as const;
const STEP_CARD = ["yellow", "pink", ""] as const;

function sessionBadge(s: SessionListItem) {
  if (s.status === "active") return <span className="chip violet">In progress</span>;
  const sum = s.latest_summary ?? {};
  const good = (sum.correct ?? 0), total = Object.values(sum).reduce((a, b) => a + b, 0) - (sum.not_mentioned ?? 0);
  const label = total === 0 ? "Not scored" : good === total ? "Mostly correct" : good / total >= 0.5 ? "Mostly correct" : "Needs review";
  return <span className="chip">{label}</span>;
}

export default function Dashboard() {
  const { data, error, loading } = useLoad(() => api.dashboard(), []);
  const navigate = useNavigate();
  if (loading) return <Spinner label="Loading your home…" />;
  if (error || !data) return <div className="error-box">{error}</div>;

  const first = data.user.full_name.split(" ")[0];
  const mastered = data.courses.reduce((n, c) => n + (c.status_counts.mastered ?? 0), 0);
  const pending = data.pending_follow_up;
  const loop = data.todays_loop;

  return (
    <div className="stack-lg">
      <section className="plum on-plum grid hero-grid" style={{ gap: 32 }}>
        <div className="stack" style={{ gap: 20 }}>
          <span className="chip yellow" style={{ alignSelf: "flex-start" }}>
            {pending ? `Follow-up waiting · ${pending.course_title}` : "Ready when you are"}
          </span>
          {pending ? (
            <h1 className="display-lg">Hey {first}, one question left on <span className="accent">{pending.concept_name}.</span></h1>
          ) : (
            <h1 className="display-lg">Hey {first}, what will you <span className="accent">teach back</span> today?</h1>
          )}
          <p className="body-lg">
            {pending ? "One part is unclear, so we'll ask instead of guessing." : "Pick a concept, explain it in your own words, and see what is solid."}
          </p>
          <div className="row">
            {pending ? (
              <>
                <Link to={`/teachback/${pending.session_id}`} className="btn primary on-plum">Answer it <ArrowIcon /></Link>
                <Link to={`/teachback/${pending.session_id}/feedback`} className="btn on-plum">See feedback so far</Link>
              </>
            ) : (
              <Link to="/teachback" className="btn primary on-plum">Start a TeachBack <ArrowIcon /></Link>
            )}
          </div>
        </div>
        <div className="plum-raised stack" style={{ gap: 12 }}>
          <p className="eyebrow" style={{ color: "var(--plum-text)" }}>Your progress</p>
          <div className="row" style={{ alignItems: "baseline", gap: 8 }}><span className="stat">{mastered}</span><span style={{ color: "var(--plum-text)" }}>concepts nailed so far</span></div>
          <div className="row" style={{ alignItems: "baseline", gap: 8 }}><span className="stat"><FlameIcon size={30} /> {data.streak_days}</span><span style={{ color: "var(--plum-text)" }}>{data.streak_days === 1 ? "day" : "days"} in a row</span></div>
          <div className="week" aria-label="This week">
            {data.week_activity.map((d) => (
              <div key={d.date} className={d.active ? "on" : ""} style={{ color: "var(--ink)" }}>
                {new Date(d.date + "T00:00:00").toLocaleDateString("en-GB", { weekday: "short" }).slice(0, 2)}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="stack">
        <h2 className="h2">Today's loop, <span className="accent">step by step.</span></h2>
        {loop.length === 0 ? (
          <div className="card dashed"><p>No loop yet. Start a TeachBack and the three steps show up here.</p></div>
        ) : (
          <div className="grid grid-3">
            {loop.map((s, i) => {
              const locked = s.state === "locked";
              return (
                <div key={s.step} className={`loop-card${locked ? " locked" : ""}`} style={{ background: locked ? undefined : i === 0 ? "var(--yellow-tint)" : i === 1 ? "var(--pink-tint)" : "var(--surface)" }}>
                  <p className="num">0{i + 1}</p>
                  <h3 className="h3">{STEP_LABEL[s.step]}</h3>
                  <p className="body-sm"><b>{s.concept_name}</b></p>
                  <p className="body-sm muted">{s.state === "done" ? "Done" : s.state === "ready" ? "Ready now" : "Unlocks after the previous step."}</p>
                  {s.state === "ready" && <Link to={`/teachback/${s.session_id}`} className="btn primary" style={{ alignSelf: "flex-start" }}>Continue</Link>}
                </div>
              );
            })}
          </div>
        )}
      </section>

      <section className="grid grid-2" style={{ alignItems: "start" }}>
        <div className="card stack">
          <p className="eyebrow">Focus next</p>
          {data.focus_next.length === 0 ? <p className="body-sm muted">Add materials to a course and your next steps show up here.</p> : (
            <div className="divided">
              {data.focus_next.map((f) => (
                <Link key={`${f.course_id}-${f.concept_id}`} to="/path" className="row" style={{ padding: "12px 0", flexWrap: "nowrap", color: "var(--ink)", alignItems: "flex-start" }}>
                  <span className="rank">{f.position}</span>
                  <span><b>{f.name}</b><br /><span className="body-sm muted">{f.reason} · {f.course_title}</span></span>
                </Link>
              ))}
            </div>
          )}
          <Link to="/path">See my full path</Link>
        </div>
        <div className="card stack">
          <p className="eyebrow">Recent sessions</p>
          {data.recent_sessions.length === 0 ? <p className="body-sm muted">Your sessions will show up here.</p> : (
            <div className="divided">
              {data.recent_sessions.map((s) => (
                <Link key={s.id} to={s.status === "active" ? `/teachback/${s.id}` : `/teachback/${s.id}/feedback`} className="row between" style={{ padding: "12px 0", color: "var(--ink)" }}>
                  <span><b>{s.concept_name}</b><br /><span className="caption">{formatDate(s.updated_at)}</span></span>
                  {sessionBadge(s)}
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>

      <section className="stack">
        <div className="row between"><h2 className="h2">Your <span className="accent">courses</span></h2><Link to="/courses">+ Add a course</Link></div>
        <div className="grid grid-3">
          {data.courses.map((c) => (
            <Link key={c.id} to={`/courses/${c.id}`} className="card stack" style={{ color: "var(--ink)", borderStyle: c.material_count === 0 ? "dashed" : "solid" }}>
              <div className="row between"><span className="eyebrow">{c.description ?? "Course"}</span><span className="caption">{c.material_count} materials</span></div>
              <h3 className="h3">{c.title}</h3>
              {c.material_count === 0
                ? <p className="body-sm muted">No materials yet. Drop in slides or notes to unlock your concept map.</p>
                : <CourseBar counts={c.status_counts} total={c.concept_count} />}
            </Link>
          ))}
          {data.courses.length === 0 && (
            <button className="card dashed stack" style={{ alignItems: "flex-start", cursor: "pointer", textAlign: "left" }} onClick={() => navigate("/courses")}>
              <h3 className="h3"><PlusIcon /> Add your first course</h3><p className="body-sm muted">Then upload slides and we'll find the concepts.</p>
            </button>
          )}
        </div>
      </section>
    </div>
  );
}
