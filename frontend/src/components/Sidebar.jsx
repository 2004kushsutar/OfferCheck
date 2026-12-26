import React from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ShieldCheck,
  Plus,
  MessageSquare,
  Info,
  Settings,
  Sun,
  Moon,
  X,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext";

function riskBadgeColor(riskLevel) {
  switch (riskLevel) {
    case "Low Risk":
      return "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
    case "Moderate Risk":
      return "bg-amber-500/15 text-amber-400 border-amber-500/30";
    case "High Risk":
      return "bg-orange-500/15 text-orange-400 border-orange-500/30";
    case "Very High Risk":
      return "bg-rose-500/15 text-rose-400 border-rose-500/30";
    default:
      return "bg-slate-700/40 text-slate-400 border-slate-600/30";
  }
}

export default function Sidebar({
  history = [],
  activeSessionId,
  onNewCheck,
  onOpenSettings,
  isOpen,
  onClose,
}) {
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-slate-200 bg-slate-50 transition-transform duration-200 dark:border-navy-700/70 dark:bg-navy-950 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand Header */}
        <div className="flex items-center justify-between px-4 py-4 border-b border-slate-200 dark:border-navy-800">
          <Link to="/" className="flex items-center gap-2.5 group" onClick={onClose}>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-accent-blue to-accent-purple text-white shadow-lg shadow-accent-blue/20">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-slate-900 dark:text-white">
                OfferCheck
              </span>
              <span className="block text-[11px] font-medium text-slate-500 dark:text-slate-400">
                AI Offer Verification
              </span>
            </div>
          </Link>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200 dark:hover:bg-navy-800 lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* New Check Button */}
        <div className="p-3">
          <button
            onClick={() => {
              onNewCheck();
              onClose?.();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-accent-blue to-accent-purple px-4 py-2.5 text-sm font-semibold text-white shadow-md shadow-accent-blue/20 transition hover:opacity-95 active:scale-[0.99]"
          >
            <Plus className="h-4 w-4" />
            New Check
          </button>
        </div>

        {/* Conversation History */}
        <div className="flex-1 overflow-y-auto px-3 py-2">
          <div className="mb-2 px-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
            Recent Investigations
          </div>

          {history.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 dark:border-navy-800 p-4 text-center text-xs text-slate-500 dark:text-slate-400">
              No investigations yet. Start a New Check to verify a job offer.
            </div>
          ) : (
            <div className="space-y-1">
              {history.map((item) => {
                const isActive = item.session_id === activeSessionId;
                return (
                  <Link
                    key={item.session_id}
                    to={`/chat/${item.session_id}`}
                    onClick={onClose}
                    className={`flex flex-col gap-1 rounded-xl px-3 py-2.5 text-left transition ${
                      isActive
                        ? "bg-accent-blue/10 text-accent-blue dark:bg-navy-800 dark:text-white border border-accent-blue/30"
                        : "text-slate-700 hover:bg-slate-200/70 dark:text-slate-300 dark:hover:bg-navy-800/70 border border-transparent"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-70" />
                      <span className="truncate text-sm font-medium">
                        {item.title || "New Investigation"}
                      </span>
                    </div>
                    {item.risk_level && (
                      <div className="flex items-center justify-between pl-5">
                        <span
                          className={`inline-flex items-center rounded-md border px-1.5 py-0.5 text-[10px] font-medium ${riskBadgeColor(
                            item.risk_level
                          )}`}
                        >
                          {item.risk_level} ({item.risk_score})
                        </span>
                      </div>
                    )}
                  </Link>
                );
              })}
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="border-t border-slate-200 dark:border-navy-800 p-3 space-y-1">
          <Link
            to="/about"
            onClick={onClose}
            className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${
              location.pathname === "/about"
                ? "bg-navy-800 text-white"
                : "text-slate-600 hover:bg-slate-200/70 dark:text-slate-300 dark:hover:bg-navy-800/70"
            }`}
          >
            <Info className="h-4 w-4" />
            About OfferCheck
          </Link>
          <button
            onClick={onOpenSettings}
            className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-200/70 dark:text-slate-300 dark:hover:bg-navy-800/70 transition"
          >
            <Settings className="h-4 w-4" />
            System Status & Settings
          </button>
          <button
            onClick={toggleTheme}
            className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-200/70 dark:text-slate-300 dark:hover:bg-navy-800/70 transition"
          >
            <span className="flex items-center gap-2.5">
              {theme === "dark" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
              {theme === "dark" ? "Dark Mode" : "Light Mode"}
            </span>
            <span className="rounded-md bg-slate-200 dark:bg-navy-800 px-2 py-0.5 text-[11px]">
              Toggle
            </span>
          </button>
        </div>
      </aside>
    </>
  );
}
