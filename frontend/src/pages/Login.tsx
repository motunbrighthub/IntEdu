import { useState, type FormEvent } from "react";
import { useAuth } from "../auth";
import { Button, ErrorBox } from "../components/ui";

const DEMO = [
  ["Teacher (Mathematics)", "f.adeyemi@demo.natlas.example"],
  ["Student", "student01@demo.natlas.example"],
  ["Parent", "h.bello@demo.natlas.example"],
];

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try { await login(email.trim(), password); } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };

  return (
    <div className="mx-auto grid min-h-screen max-w-4xl items-center gap-8 px-4 py-10 md:grid-cols-2">
      <div>
        <div className="mb-3 h-1.5 w-16 rounded bg-gold-500" />
        <h1 className="text-3xl font-bold text-navy-900">N-ATLAS Education Intelligence</h1>
        <p className="mt-3 text-slate-700">
          Helping Nigerian secondary schools understand learning gaps and explain concepts in English, Yoruba, Hausa and Igbo.
        </p>
        <p className="mt-3 rounded-lg bg-gold-100 p-3 text-sm text-slate-800">
          Demo build: all students and results are synthetic. The AI assistant runs in a labelled demo mode until the N-ATLAS model endpoint is connected.
        </p>
      </div>
      <form onSubmit={submit} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm" aria-label="Sign in">
        <h2 className="mb-4 text-lg font-semibold text-navy-900">Sign in</h2>
        <label className="mb-3 block text-sm"><span className="mb-1 block font-medium">Email</span>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2" autoComplete="username" /></label>
        <label className="mb-4 block text-sm"><span className="mb-1 block font-medium">Password</span>
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2" autoComplete="current-password" /></label>
        {error && <div className="mb-3"><ErrorBox message={error} /></div>}
        <Button type="submit" disabled={busy} className="w-full">{busy ? "Signing in…" : "Sign in"}</Button>
        <div className="mt-5 border-t pt-4 text-xs text-slate-600">
          <p className="mb-1 font-medium">Demo accounts (click to fill email)</p>
          {DEMO.map(([label, em]) => (
            <button type="button" key={em} onClick={() => setEmail(em)} className="block w-full rounded px-2 py-1 text-left hover:bg-slate-100">{label}: {em}</button>
          ))}
          <p className="mt-2">Demo password is in the project README.</p>
        </div>
      </form>
    </div>
  );
}
