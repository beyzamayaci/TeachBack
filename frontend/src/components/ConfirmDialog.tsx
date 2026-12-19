import { useEffect, useRef } from "react";
import { useT } from "../i18n";

interface Props { title: string; message: string; confirmLabel: string; onConfirm: () => void; onCancel: () => void }

/** Small yes/no dialog. Escape or the backdrop cancels; focus starts on "cancel" so Enter never confirms by accident. */
export default function ConfirmDialog({ title, message, confirmLabel, onConfirm, onCancel }: Props) {
  const t = useT();
  const cancel = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    cancel.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onCancel(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onCancel]);
  return (
    <div className="overlay" onMouseDown={(e) => { if (e.target === e.currentTarget) onCancel(); }}>
      <div className="modal stack" role="alertdialog" aria-modal="true" aria-labelledby="cd-title" aria-describedby="cd-msg" style={{ maxWidth: 420 }}>
        <h2 id="cd-title" className="h3">{title}</h2>
        <p id="cd-msg" className="muted">{message}</p>
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button ref={cancel} className="btn" onClick={onCancel}>{t("Cancel")}</button>
          <button className="btn ink" onClick={onConfirm}>{confirmLabel}</button>
        </div>
      </div>
    </div>
  );
}
