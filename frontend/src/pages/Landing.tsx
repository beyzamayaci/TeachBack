import { Link } from "react-router-dom";
import { LangSwitch, useT } from "../i18n";
import { ArrowIcon, LogoMark } from "../components/Icons";
import { StatusChip } from "../components/Status";

export default function Landing() {
  const t = useT();
  return (
    <>
      <header className="nav">
        <div className="nav-inner">
          <Link to="/" className="brand"><LogoMark />TeachBack</Link>
          <nav className="tabs"><a className="tab" href="#how">{t("How it works")}</a></nav>
          <div className="row"><LangSwitch /><Link to="/login" className="btn">{t("Log in")}</Link><Link to="/signup" className="btn primary">{t("Sign up")}</Link></div>
        </div>
      </header>
      <main className="page stack-lg" style={{ gap: 80 }}>
        <section className="grid hero-grid" style={{ gap: 48 }}>
          <div className="stack" style={{ gap: 24 }}>
            <span className="chip yellow" style={{ alignSelf: "flex-start" }}>{t("For students who want to actually get it")}</span>
            <h1 className="display-xl">{t("Know it. Prove it.")} <span className="accent">{t("Teach it back.")}</span></h1>
            <p className="body-lg muted">{t("Upload your course slides, explain a concept in your own words, and see what's solid, what's missing and what's still unclear.")}</p>
            <div className="row"><Link to="/signup" className="btn primary">{t("Start for free")} <ArrowIcon /></Link><a href="#how" className="btn">{t("See how it works")}</a></div>
          </div>
          <div className="plum on-plum stack" style={{ gap: 12 }}>
            <p className="eyebrow" style={{ color: "var(--plum-text)" }}>{t("Your TeachBack")}</p>
            <h3 className="h3">Deadlock</h3>
            {(["correct", "correct", "uncertain", "not_mentioned"] as const).map((s, i) => (
              <div key={i} className="row between inset" style={{ background: "var(--plum-raised)" }}>
                <span>{t(["Hold and wait", "Circular wait", "No preemption", "Mutual exclusion"][i])}</span><StatusChip status={s} />
              </div>
            ))}
            <p className="caption" style={{ color: "var(--plum-text)" }}>{t("Every result points to what you wrote and to your slides.")}</p>
          </div>
        </section>

        <section id="how" className="stack" style={{ gap: 32 }}>
          <h2 className="h2">{t("Short loops, honest")} <span className="accent">{t("feedback")}</span>{t(", real understanding.")}</h2>
          <p className="body-lg muted">{t("Pick a concept, explain it, and get a clear read on your own understanding. Then follow a path that fits what you showed.")}</p>
          <div className="grid grid-3">
            <div className="card yellow"><p className="num">01</p><h3 className="h3">{t("Add your materials")}</h3><p className="body-sm">{t("PDF or PPTX slides and notes. We find the concepts and how they connect.")}</p></div>
            <div className="card pink"><p className="num">02</p><h3 className="h3">{t("Teach it back")}</h3><p className="body-sm">{t("Explain a concept in your own words, like you're telling a friend.")}</p></div>
            <div className="card violet"><p className="num">03</p><h3 className="h3">{t("See what's solid")}</h3><p className="body-sm">{t("Each concept is checked against your slides, with your own words as evidence.")}</p></div>
          </div>
        </section>

        <section className="stack" style={{ gap: 24 }}>
          <h2 className="h2">{t("Honest about what it")} <span className="accent">{t("can't tell.")}</span></h2>
          <div className="grid grid-3">
            <div className="card"><h3 className="h3">{t("Grounded")}</h3><p className="body-sm muted">{t("Answers and questions come from the materials you upload, with the page or slide they came from.")}</p></div>
            <div className="card"><h3 className="h3">{t("Fair")}</h3><p className="body-sm muted">{t("If you skip a part, we say so. Only things you actually wrote can be marked incorrect.")}</p></div>
            <div className="card"><h3 className="h3">{t("Traceable")}</h3><p className="body-sm muted">{t("See the exact words you wrote, what we looked for, and where it comes from in your course.")}</p></div>
          </div>
        </section>

        <section className="card yellow" style={{ background: "var(--yellow)", textAlign: "center", padding: 48 }}>
          <div className="stack" style={{ alignItems: "center" }}>
            <h2 className="h2">{t("Ready for your first TeachBack?")}</h2>
            <Link to="/signup" className="btn ink">{t("Create your account")}</Link>
          </div>
        </section>
      </main>
    </>
  );
}
