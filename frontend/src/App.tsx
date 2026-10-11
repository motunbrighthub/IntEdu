import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import { Empty, Spinner } from "./components/ui";
import Login from "./pages/Login";
import Parent from "./pages/Parent";
import Student from "./pages/Student";
import Teacher from "./pages/Teacher";

function Home() {
  const { user } = useAuth();
  if (!user) return null;
  const to = { student: "/student", teacher: "/teacher", parent: "/parent", admin: "/teacher" }[user.role];
  return <Navigate to={to} replace />;
}

export default function App() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="Starting" />;
  if (!user) return <Login />;
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="/teacher" element={user.role === "teacher" || user.role === "admin" ? <Teacher /> : <Navigate to="/" />} />
        <Route path="/student" element={user.role === "student" ? <Student /> : <Navigate to="/" />} />
        <Route path="/parent" element={user.role === "parent" ? <Parent /> : <Navigate to="/" />} />
        <Route path="*" element={<Empty>Page not found.</Empty>} />
      </Route>
    </Routes>
  );
}
