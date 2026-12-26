import React, { useCallback, useEffect, useState } from "react";
import { Outlet, useNavigate, useParams } from "react-router-dom";
import { Menu } from "lucide-react";
import Sidebar from "../components/Sidebar";
import SettingsModal from "../components/SettingsModal";
import { api } from "../services/api";

export default function MainLayout() {
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [history, setHistory] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const refreshHistory = useCallback(() => {
    api
      .getHistory(30, 0)
      .then((data) => setHistory(data.items || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    refreshHistory();
  }, [refreshHistory]);

  const handleNewCheck = async () => {
    try {
      const created = await api.createSession();
      refreshHistory();
      navigate(`/chat/${created.session_id}`);
    } catch {
      navigate("/");
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-white dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      {/* Mobile Sidebar Toggle */}
      <button
        onClick={() => setSidebarOpen(true)}
        className="fixed left-3 top-2.5 z-20 rounded-lg p-2 text-slate-500 hover:bg-slate-200 dark:text-slate-300 dark:hover:bg-navy-800 lg:hidden"
        aria-label="Open menu"
      >
        <Menu className="h-5 w-5" />
      </button>

      <Sidebar
        history={history}
        activeSessionId={sessionId}
        onNewCheck={handleNewCheck}
        onOpenSettings={() => setSettingsOpen(true)}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <main className="flex flex-1 min-w-0 flex-col overflow-hidden">
        <Outlet context={{ refreshHistory }} />
      </main>

      <SettingsModal isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  );
}
