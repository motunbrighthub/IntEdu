import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import { useAuth } from "../auth";
import InterventionPanel from "../components/InterventionPanel";
import { Card, Empty, ErrorBox, Select, Spinner, Stat, useAsync } from "../components/ui";
import type { Analytics, Group, LearningGaps, Meta } from "../types";

export default function Teacher() {
  const { user } = useAuth();
  const meta = useAsync(() => api<Meta>("/meta"), []);
  const [classId, setClassId] = useState<number | null>(null);
  const [subjectId, setSubjectId] = useState<number | null>(null);
  const [open, setOpen] = useState<Group | null>(null);

  const cls = meta.data?.classes.find((c) => c.id === classId);
  useEffect(() => {
    if (meta.data && classId === null && meta.data.classes.length) {
      const c = meta.data.classes[0];
      setClassId(c.id); setSubjectId(c.subjects[0]?.id ?? null);
    }
  }, [meta.data, classId]);

  const ready = classId !== null && subjectId !== null;
  const analytics = useAsync(() => (ready ? api<Analytics>(`/classes/${classId}/analytics?subject_id=${subjectId}`) : Promise.resolve(null)), [classId, subjectId]);
  const gaps = useAsync(() => (ready ? api<LearningGaps>(`/classes/${classId}/learning-gaps?subject_id=${subjectId}`) : Promise.resolve(null)), [classId, subjectId]);

  if (meta.loading) return <Spinner />;
  if (meta.error) return <ErrorBox message={meta.error} />;
  if (!meta.data?.classes.length) return <Empty>No classes are assigned to you yet.</Empty>;

  const a = analytics.data, g = gaps.data;
  const struggling = a ? Math.max(0, ...a.topics.map((t) => t.students_struggling)) : 0;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div><h1 className="text-2xl font-bold text-navy-900">ClassPulse</h1><p className="text-sm text-slate-600">Learning gaps for your classes</p></div>
        <div className="flex gap-3">
          <div className="w-40"><Select label="Class" value={classId ?? ""} onChange={(e) => { const id = Number(e.target.value); setClassId(id); setSubjectId(meta.data!.classes.find((c) => c.id === id)?.subjects[0]?.id ?? null); setOpen(null); }}>
            {meta.data.classes.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</Select></div>
          <div className="w-48"><Select label="Subject" value={subjectId ?? ""} onChange={(e) => { setSubjectId(Number(e.target.value)); setOpen(null); }}>
            {cls?.subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</Select></div>
        </div>
      </div>

      {(analytics.error || gaps.error) && <ErrorBox message={(analytics.error || gaps.error)!} />}
      {(analytics.loading || gaps.loading) && <Spinner />}

      {a && g && (
        <>
          {a.demo_data && <p className="rounded-lg bg-gold-100 px-3 py-2 text-sm">Showing synthetic demo data.</p>}
          <div className="grid gap-4 sm:grid-cols-3">
            <Stat label="Students" value={a.total_students} hint={`${a.class_name} · ${a.subject_name}`} />
            <Stat label="Average score" value={a.average_pct === null ? "—" : `${a.average_pct}%`} />
            <Stat label="Most students struggling in one topic" value={struggling} hint={`Struggling = below ${g.struggling_threshold_pct}%`} />
          </div>

          {a.topics.length === 0 ? <Empty>No assessment results for this class and subject yet.</Empty> : (
            <div className="grid gap-5 lg:grid-cols-2">
              <Card title="Topic performance (average %)">
                <div className="h-72" role="img" aria-label="Bar chart of average score per topic">
                  <ResponsiveContainer><BarChart data={a.topics} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" domain={[0, 100]} /><YAxis type="category" dataKey="topic" width={140} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v) => `${v}%`} />
                    <Bar dataKey="average_pct" name="Average">{a.topics.map((t) => <Cell key={t.topic_id} fill={t.average_pct < g.struggling_threshold_pct ? "#b42318" : "#0b2545"} />)}</Bar>
                  </BarChart></ResponsiveContainer>
                </div>
                <p className="mt-2 text-xs text-slate-600">Red bars are below {g.struggling_threshold_pct}%.</p>
              </Card>
              <Card title="Students struggling per topic">
                <ul className="space-y-2 text-sm">
                  {[...a.topics].sort((x, y) => y.students_struggling - x.students_struggling).map((t) => (
                    <li key={t.topic_id} className="flex items-center justify-between gap-3">
                      <span>{t.topic}</span>
                      <span className="font-medium">{t.students_struggling} of {t.students_assessed}</span>
                    </li>))}
                </ul>
              </Card>
            </div>
          )}

          <Card title="Score distribution (student averages)">
            <div className="h-48" role="img" aria-label="Bar chart of student score distribution">
              <ResponsiveContainer><BarChart data={a.score_distribution}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="label" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" name="Students" fill="#1b7f4b" /></BarChart></ResponsiveContainer>
            </div>
          </Card>

          <Card title="Intervention groups">
            <p className="mb-3 text-sm text-slate-600">{g.note}</p>
            {g.groups.length === 0 ? <Empty>No intervention groups needed right now.</Empty> : (
              <div className="grid gap-3 md:grid-cols-2">
                {g.groups.map((grp) => (
                  <div key={grp.label} className="rounded-lg border border-slate-200 p-4">
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-semibold text-navy-900">{grp.label}</h3>
                      <span className="rounded-full bg-navy-100 px-2 py-0.5 text-xs">{grp.student_ids.length} {grp.student_ids.length === 1 ? "student" : "students"}</span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{grp.reason}</p>
                    <p className="mt-2 text-sm text-slate-800">{grp.student_names.join(", ")}</p>
                    <button className="mt-3 rounded-lg bg-navy-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-navy-700" onClick={() => setOpen(grp)}>Generate intervention</button>
                  </div>))}
              </div>
            )}
            {open && ready && <InterventionPanel key={open.label} classId={classId!} subjectId={subjectId!} group={open} languages={meta.data.languages} defaultLanguage={user?.preferred_language_code ?? "en"} onClose={() => setOpen(null)} />}
          </Card>
        </>
      )}
    </div>
  );
}
