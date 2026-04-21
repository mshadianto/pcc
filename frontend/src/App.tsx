import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import Overview from "./pages/Overview";
import Projects from "./pages/Projects";
import ProjectDetail from "./pages/ProjectDetail";
import VPSPage from "./pages/VPS";
import Incidents from "./pages/Incidents";
import AIChat from "./pages/AIChat";
import WhatsAppPage from "./pages/WhatsApp";
import SettingsPage from "./pages/Settings";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="projects" element={<Projects />} />
        <Route path="projects/:slug" element={<ProjectDetail />} />
        <Route path="vps" element={<VPSPage />} />
        <Route path="incidents" element={<Incidents />} />
        <Route path="ai" element={<AIChat />} />
        <Route path="whatsapp" element={<WhatsAppPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
