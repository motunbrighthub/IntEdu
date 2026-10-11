import { useState } from "react";
import { api } from "../api";
import { Card, Empty, ErrorBox, ProvenanceBadge, Select, Spinner, useAsync } from "../components/ui";
import type { Child, Meta, ParentSummary } from "../types";

export default function Parent() {
  const meta = useAsync(() => api<Meta>("/meta"), []);
  const kids = useAsync(() => api<Child[]>("/parents/me/children"), []);
  const [lang, setLang] = useState("en");
  const [subjectId, setSubjectId] = useState(1);

  if (kids.loading) return <Spinner />;
  if (kids.error) return <ErrorBox message={kids.error} />;
  if (!kids.data?.length) return <Empty>No children are linked to your account.</Empty>;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="text-2xl font-bold text-navy-900">My child's progress</h1>
        <div className="flex gap-3">
          <div className="w-44"><Select label="Language" value={lang} onChange={(e) => setLang(e.target.value)}>{meta.data?.languages.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}</Select></div>
          <div className="w-44"><Select label="Subject" value={subjectId} onChange={(e) => setSubjectId(Number(e.target.value))}>{meta.data?.subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</Select></div>
        </div>
      </div>
      {kids.data.map((k) => <ChildCard key={`${k.student_id}-${lang}-${subjectId}`} child={k} lang={lang} subjectId={subjectId} />)}
    </div>
  );
}

function ChildCard({ child, lang, subjectId }: { child: Child; lang: string; subjectId: number }) {
  const s = useAsync(() => api<ParentSummary>(`/students/${child.student_id}/parent-summary?subject_id=${subjectId}&language=${lang}`), []);
  return (
    <Card title={`${child.name} · ${child.level}`}>
      {s.loading ? <Spinner /> : s.error ? <ErrorBox message={s.error} /> : s.data && (
        <div className="space-y-3 text-sm">
          <div className="grid gap-3 sm:grid-cols-3">
            <Fact l={s.data.subject} v={`${s.data.overall_pct}%`} /><Fact l="Strength" v={s.data.strength} /><Fact l="Needs support" v={s.data.needs_support} />
          </div>
          <p className="text-base">{s.data.summary}</p>
          <div><h3 className="font-semibold text-navy-900">How you can help</h3><ul className="list-disc pl-5">{s.data.support_actions.map((a, i) => <li key={i}>{a}</li>)}</ul></div>
          <ProvenanceBadge p={s.data.provenance} />
        </div>
      )}
    </Card>
  );
}
const Fact = ({ l, v }: { l: string; v: string }) => (
  <div className="rounded-lg bg-slate-50 p-3"><p className="text-xs text-slate-600">{l}</p><p className="text-lg font-semibold text-navy-900">{v}</p></div>
);
