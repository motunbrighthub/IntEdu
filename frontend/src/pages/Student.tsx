import { useState, type FormEvent } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { Button, Card, Empty, ErrorBox, ProvenanceBadge, Select, Spinner, useAsync } from "../components/ui";
import type { Explanation, Meta, Provenance, StudentGaps } from "../types";

export default function Student() {
  const { user } = useAuth();
  const meta = useAsync(() => api<Meta>("/meta"), []);
  const [subjectId, setSubjectId] = useState<number>(1);
  const [lang, setLang] = useState(user?.preferred_language_code ?? "en");
  const [question, setQuestion] = useState("Explain quadratic equations.");
  const [topic, setTopic] = useState("Quadratic Equations");
  const [res, setRes] = useState<{ explanation: Explanation; provenance: Provenance } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const gaps = useAsync(() => (user?.student_id ? api<StudentGaps>(`/students/${user.student_id}/learning-gaps?subject_id=${subjectId}`) : Promise.resolve(null)), [subjectId, user?.student_id]);

  const ask = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try { setRes(await api("/ai/explain", { method: "POST", body: JSON.stringify({ question, language: lang, subject_id: subjectId, topic, student_level: "SS2" }) })); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };

  const topics = ["Algebra", "Factorisation", "Quadratic Equations", "Probability", "Statistics"];
  return (
    <div className="grid gap-5 lg:grid-cols-5">
      <div className="space-y-5 lg:col-span-3">
        <h1 className="text-2xl font-bold text-navy-900">Learning assistant</h1>
        <Card>
          <form onSubmit={ask} className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-3">
              <Select label="Language" value={lang} onChange={(e) => setLang(e.target.value)}>{meta.data?.languages.map((l) => <option key={l.code} value={l.code}>{l.name}</option>) ?? <option value="en">English</option>}</Select>
              <Select label="Subject" value={subjectId} onChange={(e) => setSubjectId(Number(e.target.value))}>{meta.data?.subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</Select>
              <Select label="Topic" value={topic} onChange={(e) => { setTopic(e.target.value); setQuestion(`Explain ${e.target.value.toLowerCase()}.`); }}>{topics.map((t) => <option key={t}>{t}</option>)}</Select>
            </div>
            <label className="block text-sm"><span className="mb-1 block font-medium">Your question</span>
              <input value={question} onChange={(e) => setQuestion(e.target.value)} minLength={3} required className="w-full rounded-lg border border-slate-300 px-3 py-2" /></label>
            <Button type="submit" disabled={busy}>{busy ? "Thinking…" : "Explain"}</Button>
          </form>
        </Card>
        {error && <ErrorBox message={error} />}
        {res && (
          <Card title="Explanation">
            <div className="space-y-3 text-sm">
              <ProvenanceBadge p={res.provenance} />
              <Part t="Simple explanation">{res.explanation.simple_explanation}</Part>
              <Part t="Key concept">{res.explanation.key_concept}</Part>
              <Part t="Example">{res.explanation.example}</Part>
              <Part t="Step by step"><ol className="list-decimal pl-5">{res.explanation.step_by_step.map((s, i) => <li key={i}>{s}</li>)}</ol></Part>
              <Part t="Short answer">{res.explanation.short_answer}</Part>
              <Part t="Practice question">{res.explanation.practice_question.question}</Part>
              {res.explanation.english_terms.length > 0 && <Part t="English terms">{res.explanation.english_terms.join(", ")}</Part>}
            </div>
          </Card>
        )}
      </div>
      <div className="lg:col-span-2">
        <h2 className="mb-5 text-2xl font-bold text-navy-900">My learning plan</h2>
        <Card>
          {gaps.loading ? <Spinner /> : gaps.error ? <ErrorBox message={gaps.error} /> : !gaps.data || Object.keys(gaps.data.topic_scores).length === 0 ? <Empty>Take an assessment to get your plan.</Empty> : (
            <>
              <h3 className="mb-2 text-sm font-semibold">Topic scores</h3>
              <ul className="mb-4 space-y-1 text-sm">{Object.entries(gaps.data.topic_scores).sort((a, b) => a[1] - b[1]).map(([t, s]) => (
                <li key={t} className="flex justify-between"><span>{t}</span><span className="font-medium">{s}%</span></li>))}</ul>
              <h3 className="mb-2 text-sm font-semibold">Recommended next steps</h3>
              <ol className="space-y-2 text-sm">{gaps.data.recommendations.map((r) => (
                <li key={r.step} className="rounded-lg bg-slate-50 p-3"><strong>{r.step}. {r.title}</strong><br /><span className="text-slate-600">{r.rationale}</span></li>))}</ol>
              <p className="mt-3 text-xs text-slate-500">These steps come from your scores using fixed rules. They are there to help you practise, not to judge you.</p>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
const Part = ({ t, children }: { t: string; children: React.ReactNode }) => (
  <div><h3 className="font-semibold text-navy-900">{t}</h3><div>{children}</div></div>
);
