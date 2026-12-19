import { useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { ConceptDetail } from "../api/types";
import { errText, useLoad } from "../hooks";
import { useT } from "../i18n";
import { UploadIcon } from "../components/Icons";
import { Spinner, StateChip } from "../components/Status";


export default function CourseDetail() {
  const t = useT();
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const course = useLoad(() => api.course(id), [id]);
  const materials = useLoad(() => api.materials(id), [id]);
  const concepts = useLoad(() => api.concepts(id), [id]);
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<{ kind: "error" | "info"; text: string } | null>(null);
  const [over, setOver] = useState(false);
  const [open, setOpen] = useState<ConceptDetail | null>(null);
  const [pasting, setPasting] = useState(false); const [ptitle, setPtitle] = useState(""); const [ptext, setPtext] = useState("");
  const input = useRef<HTMLInputElement>(null);

  const refresh = () => Promise.all([course.reload(), materials.reload(), concepts.reload()]);
  const upload = async (files: FileList | File[]) => {
    setMsg(null);
    for (const f of Array.from(files)) {
      setBusy(t("Uploading {name}…", { name: f.name }));
      try { await api.uploadMaterial(id, f); } catch (e) { setMsg({ kind: "error", text: `${f.name}: ${errText(e)}` }); }
    }
    setBusy(null); await refresh();
  };
  const addText = async () => {
    setBusy(t("Saving…"));
    try { await api.addText(id, { title: ptitle.trim(), text: ptext }); setPasting(false); setPtitle(""); setPtext(""); await refresh(); }
    catch (e) { setMsg({ kind: "error", text: errText(e) }); } finally { setBusy(null); }
  };
  const analyze = async () => {
    setBusy(t("Finding concepts… this can take a minute.")); setMsg(null);
    try {
      const r = await api.analyze(id);
      setMsg({ kind: "info", text: `${t("{c} new concepts, {e} new links.", { c: r.concepts_created, e: r.edges_created })}${r.truncated ? " " + t("Your materials were long, so only the first part was read.") : ""}` });
      await refresh();
    } catch (e) { setMsg({ kind: "error", text: errText(e) }); } finally { setBusy(null); }
  };
  const removeMaterial = async (mid: number) => { await api.deleteMaterial(id, mid).catch((e) => setMsg({ kind: "error", text: errText(e) })); await refresh(); };
  const start = async (conceptId: number) => {
    try { const s = await api.startSession(id, conceptId); navigate(`/teachback/${s.id}`); } catch (e) { setMsg({ kind: "error", text: errText(e) }); }
  };
  const toggle = async (cid: number) => {
    if (open?.id === cid) return setOpen(null);
    try { setOpen(await api.concept(id, cid)); } catch (e) { setMsg({ kind: "error", text: errText(e) }); }
  };

  if (course.loading) return <Spinner />;
  if (!course.data) return <div className="error-box">{course.error}</div>;
  const c = course.data;

  return (
    <div className="stack-lg">
      <div className="stack" style={{ gap: 8 }}>
        <p className="caption"><Link to="/courses">{t("Courses")}</Link> / {c.title}</p>
        <div className="row between">
          <div><h1 className="h1">{c.title}</h1><p className="muted">{c.description ? `${c.description} · ` : ""}{t("{n} materials", { n: c.material_count })} · {t("{n} concepts found", { n: c.concept_count })}</p></div>
          <div className="row"><Link to={`/assistant?course=${id}`} className="btn">{t("Ask the assistant")}</Link><Link to="/teachback" className="btn primary">{t("Start a TeachBack")}</Link></div>
        </div>
      </div>
      {msg && <div className={msg.kind === "error" ? "error-box" : "notice"} role={msg.kind === "error" ? "alert" : "status"}>{msg.text}</div>}

      <section className="stack">
        <p className="eyebrow">{t("Materials")}</p>
        <div className={`upload${over ? " over" : ""}`} onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); upload(e.dataTransfer.files); }}>
          <div className="stack" style={{ alignItems: "center", gap: 8 }}>
            <UploadIcon size={28} /><h3 className="h3">{t("Drop slides, notes, or books here")}</h3>
            <p className="body-sm muted">{t("PDF, PPTX, TXT or MD, up to 50 MB each")}</p>
            <div className="row">
              <button className="btn" onClick={() => input.current?.click()} disabled={!!busy}>{t("Choose files")}</button>
              <button className="btn" onClick={() => setPasting(!pasting)} disabled={!!busy}>{t("Paste text")}</button>
            </div>
            <input ref={input} type="file" multiple hidden accept=".pdf,.pptx,.txt,.md" onChange={(e) => e.target.files && upload(e.target.files)} />
          </div>
        </div>
        {pasting && (
          <div className="card stack fade">
            <div className="field"><label htmlFor="pt">{t("Title")}</label><input id="pt" className="input" value={ptitle} onChange={(e) => setPtitle(e.target.value)} /></div>
            <div className="field"><label htmlFor="px">{t("Text")}</label><textarea id="px" className="input" value={ptext} onChange={(e) => setPtext(e.target.value)} /></div>
            <div><button className="btn primary" disabled={!ptitle.trim() || !ptext.trim() || !!busy} onClick={addText}>{t("Save text")}</button></div>
          </div>
        )}
        {busy && <Spinner label={busy} />}
        {materials.data && materials.data.length > 0 && (
          <div className="card divided" style={{ padding: "8px 24px" }}>
            {materials.data.map((m) => (
              <div key={m.id} className="row between" style={{ padding: "12px 0" }}>
                <span><b>{m.title}</b><br /><span className="caption">{m.page_count ? `${t("{n} pages", { n: m.page_count })} · ` : ""}{t("{n} characters", { n: m.char_count.toLocaleString() })}</span></span>
                <span className="row"><span className="status" style={{ background: "#D4F5A0", color: "#1D4A0B" }}>{t("Ready")}</span>
                  <button className="link-btn" onClick={() => removeMaterial(m.id)} aria-label={t("Delete {name}", { name: m.title })}>{t("Delete")}</button></span>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="stack">
        <div className="row between">
          <div><h2 className="h2">{t("Concepts and")} <span className="accent">{t("how they connect")}</span></h2><p className="muted">{t("Each concept is built from your materials.")}</p></div>
          <button className="btn primary" onClick={analyze} disabled={!!busy || c.material_count === 0}>{c.concept_count ? t("Find more concepts") : t("Find concepts")}</button>
        </div>
        {concepts.data && concepts.data.length === 0 && <div className="card dashed"><p>{c.material_count === 0 ? t("Add materials first, then we'll find the concepts.") : t("No concepts yet. Press “Find concepts”.")}</p></div>}
        <div className="stack">
          {concepts.data?.map((k) => (
            <div key={k.id} className="card sm stack" style={{ gap: 12 }}>
              <div className="row between">
                <button className="link-btn" style={{ color: "var(--ink)", textAlign: "left" }} onClick={() => toggle(k.id)} aria-expanded={open?.id === k.id}><span className="h3" style={{ fontSize: 18 }}>{k.name}</span></button>
                <span className="row"><StateChip state={k.state.status} /><button className="btn" onClick={() => start(k.id)}>{t("Teach it back")}</button></span>
              </div>
              {open?.id === k.id && (
                <div className="stack fade" style={{ gap: 8 }}>
                  {k.description && <p className="body-sm">{k.description}</p>}
                  {[...open.prerequisites.map((l) => ["Requires", l.name] as const), ...open.dependents.map((l) => ["Builds into", l.name] as const)].map(([rel, name], i) => (
                    <p key={i} className="body-sm"><span className="chip violet">{t(rel)}</span> {name}</p>
                  ))}
                  {open.prerequisites.length + open.dependents.length === 0 && <p className="body-sm muted">{t("No links yet.")}</p>}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
