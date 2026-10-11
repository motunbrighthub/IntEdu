import { useState } from "react";
import { api } from "../api";
import type { Group, Intervention, Language } from "../types";
import { Button, ErrorBox, ProvenanceBadge, Select } from "./ui";

interface Props { classId: number; subjectId: number; group: Group; languages: Language[]; defaultLanguage: string; onClose(): void }

export default function InterventionPanel({ classId, subjectId, group, languages, defaultLanguage, onClose }: Props) {
  const [lang, setLang] = useState(defaultLanguage);
  const [iv, setIv] = useState<Intervention | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");

  const generate = async () => {
    setBusy(true); setError(null);
    try {
      setIv(await api<Intervention>("/interventions/generate", {
        method: "POST",
        body: JSON.stringify({ class_id: classId, subject_id: subjectId, group_label: group.label, topic_id: group.topic_id, group_size: group.student_ids.length, language: lang }),
      }));
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  };
  const review = async (status: "approved" | "rejected") => {
    if (!iv) return;
    setBusy(true); setError(null);
    try { setIv(await api<Intervention>(`/interventions/${iv.id}`, { method: "PATCH", body: JSON.stringify({ status, teacher_note: note || null }) })); }
    catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  };

  const c = iv?.content;
  return (
    <div className="mt-4 rounded-xl border-2 border-navy-100 bg-white p-5" role="region" aria-label={`Intervention for ${group.label}`}>
      <div className="flex items-start justify-between gap-3">
        <div><h3 className="text-lg font-semibold text-navy-900">{group.label}</h3><p className="text-sm text-slate-600">{group.student_ids.length} students · {group.reason}</p></div>
        <Button variant="ghost" onClick={onClose}>Close</Button>
      </div>
      <div className="mt-4 flex flex-wrap items-end gap-3">
        <div className="w-56"><Select label="Language" value={lang} onChange={(e) => setLang(e.target.value)}>
          {languages.map((l) => <option key={l.code} value={l.code}>{l.name} ({l.native_name})</option>)}
        </Select></div>
        <Button onClick={generate} disabled={busy}>{busy && !iv ? "Generating…" : iv ? "Regenerate" : "Generate intervention"}</Button>
      </div>
      {error && <div className="mt-3"><ErrorBox message={error} /></div>}
      {iv && c && (
        <div className="mt-4 space-y-3 text-sm">
          <ProvenanceBadge p={iv.provenance} />
          <p><strong>Status:</strong> <span className="rounded bg-slate-100 px-2 py-0.5">{iv.status}</span> · <strong>Duration:</strong> {c.recommended_duration_minutes} min</p>
          <Block t="Learning objective">{c.learning_objective}</Block>
          <Block t="Short explanation">{c.short_explanation}</Block>
          <Block t="Worked example">{c.worked_example}</Block>
          <Block t="Classroom activity">{c.classroom_activity}</Block>
          <Block t="Practice questions">{c.practice_questions.map((q, i) => <p key={i}>{i + 1}. {q.question}</p>)}</Block>
          <Block t="Assessment">{c.assessment.map((q, i) => <p key={i}>{i + 1}. {q.question}</p>)}</Block>
          <Block t="Answer guide">{c.answer_guide.map((a, i) => <p key={i}>• {a}</p>)}</Block>
          <div className="rounded-lg bg-slate-50 p-3">
            <p className="mb-2 font-medium">Teacher review (required before use)</p>
            <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Optional note, e.g. changes you made" className="mb-2 w-full rounded-lg border border-slate-300 px-3 py-2" aria-label="Review note" />
            <div className="flex gap-2">
              <Button onClick={() => review("approved")} disabled={busy}>Approve</Button>
              <Button variant="danger" onClick={() => review("rejected")} disabled={busy}>Reject</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
const Block = ({ t, children }: { t: string; children: React.ReactNode }) => (
  <div><h4 className="font-semibold text-navy-900">{t}</h4><div className="text-slate-800">{children}</div></div>
);
