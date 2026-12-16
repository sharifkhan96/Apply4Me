import { Navigate, Route, Routes } from "react-router";
import { AppProvider, useApp } from "./lib/store";
import Layout from "./components/Layout";
import AuthPage from "./pages/Auth";
import Home from "./pages/Home";
import Applications from "./pages/Applications";
import ApplicationDetail from "./pages/ApplicationDetail";
import Profile from "./pages/Profile";
import Answers from "./pages/Answers";
import Settings from "./pages/Settings";
import Travel from "./pages/Travel";

function Protected({ children }) {
  const { token } = useApp();
  return token ? children : <Navigate to="/login" replace />;
}

function AppRoutes() {
  const { token } = useApp();
  return (
    <Routes>
      <Route path="/login" element={token ? <Navigate to="/" replace /> : <AuthPage mode="login" />} />
      <Route path="/register" element={token ? <Navigate to="/" replace /> : <AuthPage mode="register" />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route index element={<Home />} />
        <Route path="applications" element={<Applications />} />
        <Route path="applications/:id" element={<ApplicationDetail />} />
        <Route path="profile" element={<Profile />} />
        <Route path="answers" element={<Answers />} />
        <Route path="travel" element={<Travel />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AppProvider>
      <AppRoutes />
    </AppProvider>
  );
}
