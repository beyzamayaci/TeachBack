import type { Analysis as AnalysisData, TermStateName } from "../api/types";
import { getLang, useT } from "../i18n";

const GROUPS: { state: TermStateName; title: string; hint: string; color: string; dashed?: boolean }[] = [
  { state: "learned", title: "Learned", hint: "You explained these correctly.", color: "var(--bar-correct)" },
  { state: "learning", title: "Getting there", hint: "Right so far, but something is missing.", color: "var(--bar-partial)" },
  { state: "not_learned", title: "Not learned yet", hint: "A clear mix-up showed up in your own words.", color: "var(--bar-incorrect)" },
  { state: "not_sure", title: "Not sure yet", hint: "We could not tell. A follow-up question will help.", color: "var(--bar-uncertain)", dashed: true },
  { state: "not_checked", title: "Not checked yet", hint: "Not covered in any TeachBack. This is not a mistake.", color: "var(--bar-unassessed)", dashed: true },
];

export default function Analysis({ data }: { data: AnalysisData }) {
  const t = useT();
  const locale = getLang() === "tr" ? "tr-TR" : "en-GB";
  const max = Math.max(1, ...data.days.map((d) => d.concepts));
  const checked = data.terms.filter((x) => x.state !== "not_checked").length;
  const learned = data.terms.filter((x) => x.state === "learned").length;
  const todayIso = data.days[data.days.length - 1]?.date;

  return (
    <section className="stack" aria-labelledby="analysis-title">
      <div>
        <h2 className="h2" id="analysis-title">{t("Your")} <span className="accent">{t("analysis")}</span></h2>
        <p className="muted">{t("What you did each day, and which terms you have shown you know. Based only on what you wrote.")}</p>
      </div>

      <div className="stat-tiles">
        <div className="card sm"><p className="caption">{t("Terms learned")}</p><p className="stat">{learned}<span className="caption"> / {data.terms.length}</span></p></div>
        <div className="card sm"><p className="caption">{t("Terms checked")}</p><p className="stat">{checked}<span className="caption"> / {data.terms.length}</span></p></div>
        <div className="card sm"><p className="caption">{t("Active days (last 14)")}</p><p className="stat">{data.active_days}</p></div>
        <div className="card sm"><p className="caption">{t("Results written")}</p><p className="stat">{data.total_assessments}</p></div>
      </div>

      <div className="card stack" style={{ gap: 8 }}>
        <div className="row between">
          <h3 className="h3" style={{ fontSize: 20 }}>{t("Day by day")}</h3>
          <span className="legend"><span className="dot-l" style={{ background: "var(--bar-correct)" }} />{t("learned")} <span className="dot-l" style={{ background: "var(--bar-partial)", marginLeft: 10 }} />{t("other terms checked")}</span>
        </div>
        {data.total_assessments === 0 ? <p className="muted">{t("No activity yet. Finish a TeachBack and your days will fill in.")}</p> : (
          <div className="analysis-days" role="img" aria-label={t("Terms checked per day, last 14 days")}>
            {data.days.map((d) => {
              const h = d.concepts ? Math.max(14, Math.round((d.concepts / max) * 100)) : 0;
              const date = new Date(d.date + "T00:00:00");
              return (
                <div key={d.date} className={`analysis-day${d.date === todayIso ? " today" : ""}`} title={`${date.toLocaleDateString(locale, { day: "numeric", month: "short" })}: ${t("{n} terms checked", { n: d.concepts })}, ${t("{n} learned", { n: d.learned })}`}>
                  {d.concepts > 0 && <small>{d.concepts}</small>}
                  <div className={`col${d.concepts ? "" : " empty"}`} style={{ height: d.concepts ? `${h}%` : 6 }}>
                    {d.concepts > 0 && <>
                      <div className="seg-learned" style={{ flex: d.learned }} />
                      <div className="seg-other" style={{ flex: d.concepts - d.learned }} />
                    </>}
                  </div>
                  <small>{date.toLocaleDateString(locale, { day: "numeric" })}</small>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="terms">
        {GROUPS.map((g) => {
          const items = data.terms.filter((x) => x.state === g.state);
          return (
            <div key={g.state} className={`term-col${g.dashed ? " dashed" : ""}`}>
              <div className="row between"><h3 className="h3" style={{ fontSize: 18 }}><span className="dot-l" style={{ background: g.color }} />{t(g.title)}</h3><b>{items.length}</b></div>
              <p className="caption">{t(g.hint)}</p>
              {items.length > 0 && <ul>{items.map((x) => <li key={x.concept_id} className="chip">{x.name}</li>)}</ul>}
            </div>
          );
        })}
      </div>
    </section>
  );
}
