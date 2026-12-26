import React from "react";
import { CheckCircle2, Loader2, Circle, AlertTriangle } from "lucide-react";

const INVESTIGATION_STEPS = [
  "Reading job listing",
  "Searching for company information",
  "Investigating recruiter details",
  "Checking suspicious recruitment indicators",
  "Preparing verification report",
];

export default function InvestigationProgress({ jobStatus }) {
  if (!jobStatus) return null;

  const { status, progress = 0, current_step = "", steps_completed = [], error } = jobStatus;
  if (status !== "queued" && status !== "running" && status !== "failed") {
    return null;
  }

  return (
    <div className="my-4 rounded-2xl border border-accent-blue/30 bg-slate-100/80 dark:bg-navy-850/90 p-4 shadow-lg">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          {status === "failed" ? (
            <AlertTriangle className="h-4 w-4 text-rose-400" />
          ) : (
            <Loader2 className="h-4 w-4 animate-spin text-accent-blue" />
          )}
          <span className="text-sm font-semibold text-slate-900 dark:text-white">
            {status === "failed" ? "Investigation Failed" : "Live Investigation in Progress"}
          </span>
        </div>
        <span className="text-xs font-mono font-semibold text-accent-blue">
          {progress}%
        </span>
      </div>

      {/* Progress bar */}
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-navy-700 mb-4">
        <div
          className={`h-full transition-all duration-500 ${
            status === "failed"
              ? "bg-rose-500"
              : "bg-gradient-to-r from-accent-blue to-accent-purple"
          }`}
          style={{ width: `${Math.max(5, progress)}%` }}
        />
      </div>

      {/* 5-step checklist */}
      <div className="space-y-2">
        {INVESTIGATION_STEPS.map((step, idx) => {
          const isDone = steps_completed.includes(step);
          const isCurrent = !isDone && current_step === step && status !== "failed";
          return (
            <div key={step} className="flex items-center gap-2.5 text-xs">
              {isDone ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              ) : isCurrent ? (
                <Loader2 className="h-4 w-4 shrink-0 animate-spin text-accent-purple" />
              ) : (
                <Circle className="h-4 w-4 shrink-0 text-slate-400 dark:text-slate-600" />
              )}
              <span
                className={
                  isDone
                    ? "text-slate-700 dark:text-slate-200 font-medium"
                    : isCurrent
                    ? "text-accent-blue dark:text-accent-cyan font-semibold"
                    : "text-slate-400 dark:text-slate-500"
                }
              >
                {idx + 1}. {step}
              </span>
            </div>
          );
        })}
      </div>

      {error && (
        <div className="mt-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
          {error}
        </div>
      )}
    </div>
  );
}
