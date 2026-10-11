import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../auth";
import { Button, ConnectionBadge } from "./ui";

const ROLE_LABEL = { student: "Student", teacher: "Teacher", parent: "Parent", admin: "Administrator" } as const;

export default function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="min-h-screen">
      <header className="bg-navy-900 text-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-semibold">
            <span className="inline-block h-6 w-1.5 rounded bg-gold-500" aria-hidden />
            N-ATLAS Education Intelligence
          </Link>
          <div className="flex items-center gap-3 text-sm">
            <ConnectionBadge />
            {user && <span className="hidden sm:inline">{user.full_name} · {ROLE_LABEL[user.role]}</span>}
            <Button variant="ghost" onClick={logout} className="!py-1">Sign out</Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6"><Outlet /></main>
      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-slate-500">
        Demo data is synthetic and fictional. Risk and gap indicators are support signals, not predictions of a student's future.
      </footer>
    </div>
  );
}
