import React, { useEffect, useState } from "react";
import { X, CheckCircle2, AlertTriangle, Server, Database, KeyRound } from "lucide-react";
import { api } from "../services/api";

export default function SettingsModal({ isOpen, onClose }) {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setLoading(true);
    setError(null);
    api
      .getHealth()
      .then((data) => setHealth(data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-5 shadow-2xl dark:border-navy-700 dark:bg-navy-900">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            System Status & Settings
          </h3>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-navy-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {loading ? (
          <div className="py-6 text-center text-xs text-slate-400">Checking backend health...</div>
        ) : error ? (
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400">
            Backend unreachable: {error}
          </div>
        ) : health ? (
          <div className="space-y-3 text-xs">
            <div className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-navy-700 p-3">
              <span className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
                <Server className="h-4 w-4 text-accent-blue" />
                FastAPI Backend
              </span>
              <span className="inline-flex items-center gap-1 text-emerald-400 font-semibold">
                <CheckCircle2 className="h-3.5 w-3.5" /> Connected
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-navy-700 p-3">
              <span className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
                <Database className="h-4 w-4 text-accent-purple" />
                MongoDB ({health.database})
              </span>
              {health.database_connected ? (
                <span className="inline-flex items-center gap-1 text-emerald-400 font-semibold">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Connected
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-rose-400 font-semibold">
                  <AlertTriangle className="h-3.5 w-3.5" /> Disconnected
                </span>
              )}
            </div>

            <div className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-navy-700 p-3">
              <span className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
                <KeyRound className="h-4 w-4 text-accent-cyan" />
                You.com API Key
              </span>
              {health.you_api_configured ? (
                <span className="inline-flex items-center gap-1 text-emerald-400 font-semibold">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Configured
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-amber-400 font-semibold">
                  <AlertTriangle className="h-3.5 w-3.5" /> Missing
                </span>
              )}
            </div>

            {!health.you_api_configured && (
              <p className="rounded-xl bg-amber-500/10 border border-amber-500/20 p-3 text-amber-300 leading-relaxed">
                Set <code className="font-mono">YDC_API_KEY</code> in{" "}
                <code className="font-mono">backend/.env</code> and restart FastAPI to enable live
                You.com Search, Extract, and Research investigations.
              </p>
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
}
