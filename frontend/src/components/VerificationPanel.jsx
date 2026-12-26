import React, { useState } from "react";
import {
  ShieldAlert,
  ShieldCheck,
  ExternalLink,
  AlertTriangle,
  CheckCircle2,
  Info,
  X,
  FileSearch,
} from "lucide-react";

function getRiskStyles(riskLevel) {
  switch (riskLevel) {
    case "Low Risk":
      return {
        badge: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
        bar: "bg-emerald-500",
        text: "text-emerald-400",
      };
    case "Moderate Risk":
      return {
        badge: "bg-amber-500/15 text-amber-400 border-amber-500/30",
        bar: "bg-amber-500",
        text: "text-amber-400",
      };
    case "High Risk":
      return {
        badge: "bg-orange-500/15 text-orange-400 border-orange-500/30",
        bar: "bg-orange-500",
        text: "text-orange-400",
      };
    default:
      return {
        badge: "bg-rose-500/15 text-rose-400 border-rose-500/30",
        bar: "bg-rose-500",
        text: "text-rose-400",
      };
  }
}

export default function VerificationPanel({ report, isLoading, isOpenMobile, onCloseMobile }) {
  const [activeTab, setActiveTab] = useState("report");

  const panelContent = (
    <div className="flex h-full flex-col bg-slate-50 dark:bg-navy-950 border-l border-slate-200 dark:border-navy-800">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-200 dark:border-navy-800 px-4 py-3.5">
        <div className="flex items-center gap-2">
          <FileSearch className="h-4 w-4 text-accent-purple" />
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            Verification Report
          </h2>
        </div>
        {onCloseMobile && (
          <button
            onClick={onCloseMobile}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-200 dark:hover:bg-navy-800 xl:hidden"
            aria-label="Close report panel"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-4">
        {isLoading ? (
          <div className="space-y-4 animate-pulse">
            <div className="h-24 rounded-2xl bg-slate-200 dark:bg-navy-800" />
            <div className="h-10 rounded-xl bg-slate-200 dark:bg-navy-800" />
            <div className="h-40 rounded-2xl bg-slate-200 dark:bg-navy-800" />
          </div>
        ) : !report ? (
          <div className="flex h-full flex-col items-center justify-center text-center px-4 py-12">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-200 dark:bg-navy-800 text-slate-400">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-200">
              No Active Verification Report
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Submit a job URL or job description in the chat to generate an evidence-based risk
              assessment.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Summary Card */}
            {(() => {
              const styles = getRiskStyles(report.risk_level);
              return (
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-navy-700/70 dark:bg-navy-900">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
                        {report.company}
                      </p>
                      <h3 className="truncate text-base font-bold text-slate-900 dark:text-white">
                        {report.job_title}
                      </h3>
                    </div>
                    <span
                      className={`shrink-0 rounded-lg border px-2.5 py-1 text-xs font-semibold ${styles.badge}`}
                    >
                      {report.risk_level}
                    </span>
                  </div>

                  {/* Risk Score Meter */}
                  <div className="mt-4">
                    <div className="flex items-baseline justify-between mb-1.5">
                      <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                        Risk Score
                      </span>
                      <span className={`text-xl font-bold ${styles.text}`}>
                        {report.risk_score}
                        <span className="text-xs font-normal text-slate-400"> / 100</span>
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-navy-800">
                      <div
                        className={`h-full transition-all duration-500 ${styles.bar}`}
                        style={{ width: `${report.risk_score}%` }}
                      />
                    </div>
                  </div>

                  {/* Confidence & Coverage */}
                  <div className="mt-3 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 border-t border-slate-100 dark:border-navy-800 pt-3">
                    <span>
                      Confidence:{" "}
                      <strong className="text-slate-800 dark:text-slate-200">
                        {report.confidence}
                      </strong>
                    </span>
                    <span>
                      Coverage:{" "}
                      <strong className="text-slate-800 dark:text-slate-200">
                        {report.evidence_coverage}%
                      </strong>
                    </span>
                  </div>
                </div>
              );
            })()}

            {/* Tabs */}
            <div className="grid grid-cols-3 gap-1 rounded-xl bg-slate-200/70 p-1 dark:bg-navy-900">
              {["report", "sources", "details"].map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`rounded-lg py-1.5 text-xs font-semibold capitalize transition ${
                    activeTab === tab
                      ? "bg-white text-slate-900 shadow-sm dark:bg-navy-800 dark:text-white"
                      : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                  }`}
                >
                  {tab}
                  {tab === "sources" && report.sources?.length ? ` (${report.sources.length})` : ""}
                </button>
              ))}
            </div>

            {/* Tab: Report */}
            {activeTab === "report" && (
              <div className="space-y-4">
                {/* Recommendation */}
                <div className="rounded-2xl border border-accent-blue/30 bg-accent-blue/5 p-3.5">
                  <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-accent-blue">
                    <Info className="h-3.5 w-3.5" />
                    Verification Recommendation
                  </div>
                  <p className="text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    {report.recommendation}
                  </p>
                </div>

                {/* Key Warning Signs */}
                <div>
                  <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-400" />
                    Key Warning Signs ({report.findings?.length || 0})
                  </h4>
                  {report.findings?.length ? (
                    <div className="space-y-2">
                      {report.findings.map((f) => (
                        <div
                          key={f.indicator_id}
                          className="rounded-xl border border-rose-500/20 bg-rose-500/5 p-3"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-rose-400">
                              {f.title}
                            </span>
                            <span className="rounded bg-rose-500/15 px-1.5 py-0.5 text-[10px] font-mono text-rose-300">
                              +{f.weight}
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                            {f.description}
                          </p>
                          {f.evidence_excerpt && (
                            <p className="mt-1.5 rounded-lg bg-black/20 px-2 py-1 text-[11px] italic text-slate-400">
                              "{f.evidence_excerpt}"
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="rounded-xl border border-slate-200 dark:border-navy-800 p-3 text-xs text-slate-500 dark:text-slate-400">
                      No specific fraud warning signs were matched in the analyzed evidence.
                    </div>
                  )}
                </div>

                {/* Positive Indicators */}
                <div>
                  <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                    Positive Indicators ({report.positive_indicators?.length || 0})
                  </h4>
                  {report.positive_indicators?.length ? (
                    <div className="space-y-2">
                      {report.positive_indicators.map((p) => (
                        <div
                          key={p.indicator_id}
                          className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-emerald-400">
                              {p.title}
                            </span>
                            <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-mono text-emerald-300">
                              -{p.weight}
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                            {p.description}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="rounded-xl border border-slate-200 dark:border-navy-800 p-3 text-xs text-slate-500 dark:text-slate-400">
                      No positive verification indicators confirmed yet.
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Tab: Sources */}
            {activeTab === "sources" && (
              <div className="space-y-2.5">
                {report.sources?.length ? (
                  report.sources.map((src) => (
                    <a
                      key={src.source_id}
                      href={src.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="block rounded-xl border border-slate-200 bg-white p-3 transition hover:border-accent-blue/50 dark:border-navy-700/70 dark:bg-navy-900"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="line-clamp-1 text-xs font-semibold text-slate-800 dark:text-slate-100">
                          {src.title}
                        </span>
                        <ExternalLink className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                      </div>
                      <div className="mt-1 flex items-center gap-2 text-[11px] text-slate-400">
                        <span>{src.domain}</span>
                        <span>•</span>
                        <span className="rounded bg-slate-100 dark:bg-navy-800 px-1.5 py-0.5 text-[10px]">
                          {src.source_type}
                        </span>
                      </div>
                      {src.evidence_summary && (
                        <p className="mt-1.5 line-clamp-2 text-xs text-slate-600 dark:text-slate-300">
                          {src.evidence_summary}
                        </p>
                      )}
                    </a>
                  ))
                ) : (
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    No external evidence sources recorded.
                  </p>
                )}
              </div>
            )}

            {/* Tab: Details */}
            {activeTab === "details" && (
              <div className="space-y-3 text-xs">
                <div className="rounded-xl border border-slate-200 bg-white p-3 dark:border-navy-700/70 dark:bg-navy-900">
                  <div className="mb-1 font-semibold text-slate-800 dark:text-slate-200">
                    Score Methodology
                  </div>
                  <p className="leading-relaxed text-slate-600 dark:text-slate-300">
                    {report.score_explanation}
                  </p>
                </div>

                {report.inconclusive_notes?.length > 0 && (
                  <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-3">
                    <div className="mb-1 flex items-center gap-1.5 font-semibold text-amber-400">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Evidence Limitations
                    </div>
                    <ul className="list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-300">
                      {report.inconclusive_notes.map((note, idx) => (
                        <li key={idx}>{note}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {report.api_warnings?.length > 0 && (
                  <div className="rounded-xl border border-rose-500/20 bg-rose-500/5 p-3">
                    <div className="mb-1 font-semibold text-rose-400">API Warnings</div>
                    <ul className="list-disc space-y-1 pl-4 text-slate-600 dark:text-slate-300">
                      {report.api_warnings.map((w, idx) => (
                        <li key={idx}>{w}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="rounded-xl border border-slate-200 bg-white p-3 text-slate-500 dark:border-navy-700/70 dark:bg-navy-900 dark:text-slate-400 space-y-1">
                  <div>Report ID: <span className="font-mono">{report.report_id}</span></div>
                  <div>Job ID: <span className="font-mono">{report.job_id}</span></div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Right Panel */}
      <div className="hidden xl:block w-96 shrink-0">{panelContent}</div>

      {/* Mobile/Tablet Slide-over Drawer */}
      {isOpenMobile && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm xl:hidden">
          <div className="w-full max-w-md h-full">{panelContent}</div>
        </div>
      )}
    </>
  );
}
