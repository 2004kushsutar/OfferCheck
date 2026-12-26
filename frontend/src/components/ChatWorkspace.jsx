import React, { useEffect, useRef, useState } from "react";
import {
  ShieldCheck,
  Send,
  Link2,
  FileText,
  Sparkles,
  User,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  PanelRightOpen,
} from "lucide-react";
import InvestigationProgress from "./InvestigationProgress";

const SUGGESTED_PROMPTS = [
  {
    title: "Is this job offer genuine?",
    prompt:
      "Is this job offer genuine? Here are the details:\n",
    desc: "Paste an offer message or listing URL for full verification",
  },
  {
    title: "Verify this company.",
    prompt: "Verify this company: ",
    desc: "Check official website, careers page, and online presence",
  },
  {
    title: "Check whether this recruiter is legitimate.",
    prompt: "Check whether this recruiter is legitimate: ",
    desc: "Inspect recruiter email domain and association signals",
  },
  {
    title: "Analyze this internship opportunity.",
    prompt:
      "Analyze this internship opportunity for red flags like registration or training fees:\n",
    desc: "Screen student internships for advance-fee or deposit scams",
  },
];

function FormattedText({ text }) {
  if (!text) return null;
  const lines = text.split("\n");
  return (
    <div className="space-y-1.5 text-sm leading-relaxed break-words">
      {lines.map((line, idx) => {
        if (!line.trim()) return <div key={idx} className="h-1" />;
        // Render simple markdown bold **text** and links [label](url)
        const parts = line.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\(https?:\/\/[^)]+\))/g);
        return (
          <p key={idx} className={line.startsWith("- ") ? "pl-3" : ""}>
            {parts.map((part, pIdx) => {
              if (part.startsWith("**") && part.endsWith("**")) {
                return (
                  <strong key={pIdx} className="font-semibold text-slate-900 dark:text-white">
                    {part.slice(2, -2)}
                  </strong>
                );
              }
              const linkMatch = part.match(/^\[([^\]]+)\]\((https?:\/\/[^)]+)\)$/);
              if (linkMatch) {
                return (
                  <a
                    key={pIdx}
                    href={linkMatch[2]}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-accent-blue underline hover:text-accent-purple"
                  >
                    {linkMatch[1]}
                  </a>
                );
              }
              return <React.Fragment key={pIdx}>{part}</React.Fragment>;
            })}
          </p>
        );
      })}
    </div>
  );
}

export default function ChatWorkspace({
  messages = [],
  activeJobStatus,
  isSending,
  error,
  onSendMessage,
  onOpenReportDrawer,
  hasReport,
}) {
  const [inputText, setInputText] = useState("");
  const [jobUrl, setJobUrl] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [showJobFields, setShowJobFields] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeJobStatus]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = inputText.trim();
    const urlTrimmed = jobUrl.trim();
    const descTrimmed = jobDescription.trim();

    if (!trimmed && !urlTrimmed && !descTrimmed) return;

    const effectiveContent =
      trimmed ||
      (urlTrimmed
        ? `Please verify this job listing: ${urlTrimmed}`
        : "Please analyze this job description for fraud indicators.");

    onSendMessage({
      content: effectiveContent,
      job_url: urlTrimmed || null,
      job_description: descTrimmed || null,
    });

    setInputText("");
    setJobUrl("");
    setJobDescription("");
    setShowJobFields(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex flex-1 flex-col min-w-0 bg-white dark:bg-navy-900">
      {/* Top Bar */}
      <header className="flex items-center justify-between border-b border-slate-200 dark:border-navy-800 px-4 py-3">
        <div className="flex items-center gap-2 pl-10 lg:pl-0">
          <span className="inline-flex h-2 w-2 rounded-full bg-emerald-400" />
          <h1 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            OfferCheck Investigation Assistant
          </h1>
        </div>
        {hasReport && (
          <button
            onClick={onOpenReportDrawer}
            className="flex items-center gap-1.5 rounded-lg border border-accent-blue/40 bg-accent-blue/10 px-3 py-1.5 text-xs font-semibold text-accent-blue hover:bg-accent-blue/20 xl:hidden"
          >
            <PanelRightOpen className="h-4 w-4" />
            View Report
          </button>
        )}
      </header>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="mx-auto max-w-3xl">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-accent-blue to-accent-purple text-white shadow-xl shadow-accent-blue/25">
                <ShieldCheck className="h-9 w-9" />
              </div>
              <h2 className="mb-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                Verify Before You Apply
              </h2>
              <p className="mb-8 max-w-xl text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                Welcome to OfferCheck. I can help you investigate job offers, verify companies
                and identify suspicious recruitment practices. Share a job listing URL or ask me a
                question.
              </p>

              {/* Suggested Prompt Cards */}
              <div className="grid w-full grid-cols-1 gap-3 sm:grid-cols-2">
                {SUGGESTED_PROMPTS.map((item) => (
                  <button
                    key={item.title}
                    type="button"
                    onClick={() => setInputText(item.prompt)}
                    className="group flex flex-col items-start rounded-2xl border border-slate-200 bg-slate-50 p-4 text-left transition hover:border-accent-blue/50 hover:bg-slate-100 dark:border-navy-700/80 dark:bg-navy-850 dark:hover:border-accent-blue/60 dark:hover:bg-navy-800"
                  >
                    <div className="mb-1.5 flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white group-hover:text-accent-blue">
                      <Sparkles className="h-4 w-4 text-accent-purple" />
                      {item.title}
                    </div>
                    <span className="text-xs text-slate-500 dark:text-slate-400">
                      {item.desc}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-5">
              {messages.map((msg) => {
                const isUser = msg.role === "user";
                return (
                  <div
                    key={msg.message_id}
                    className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                  >
                    {!isUser && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-accent-blue to-accent-purple text-white shadow-md">
                        <ShieldCheck className="h-4 w-4" />
                      </div>
                    )}

                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                        isUser
                          ? "bg-gradient-to-r from-accent-blue to-accent-purple text-white shadow-md"
                          : "border border-slate-200 bg-slate-50 text-slate-800 dark:border-navy-700/70 dark:bg-navy-850 dark:text-slate-200"
                      }`}
                    >
                      {isUser ? (
                        <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</p>
                      ) : (
                        <FormattedText text={msg.content} />
                      )}
                    </div>

                    {isUser && (
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-700 dark:bg-navy-700 dark:text-slate-200">
                        <User className="h-4 w-4" />
                      </div>
                    )}
                  </div>
                );
              })}

              <InvestigationProgress jobStatus={activeJobStatus} />
            </div>
          )}

          {error && (
            <div className="mt-4 flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-400">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Bottom Input Area */}
      <div className="border-t border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
        <form onSubmit={handleSubmit} className="mx-auto max-w-3xl">
          {/* Expandable Job URL + Description Panel */}
          <div className="mb-2 flex items-center justify-between">
            <button
              type="button"
              onClick={() => setShowJobFields((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-navy-800 transition"
            >
              <Link2 className="h-3.5 w-3.5 text-accent-blue" />
              {showJobFields ? "Hide Job URL & Description Fields" : "Attach Job URL / Description"}
              {showJobFields ? (
                <ChevronDown className="h-3.5 w-3.5" />
              ) : (
                <ChevronUp className="h-3.5 w-3.5" />
              )}
            </button>
            <span className="text-[11px] text-slate-400 dark:text-slate-500">
              Powered by You.com Search, Extract & Research
            </span>
          </div>

          {showJobFields && (
            <div className="mb-3 space-y-2.5 rounded-2xl border border-slate-200 bg-slate-50 p-3 dark:border-navy-700 dark:bg-navy-850">
              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-300">
                  <Link2 className="h-3.5 w-3.5 text-accent-blue" />
                  Job Listing URL
                </label>
                <input
                  type="url"
                  value={jobUrl}
                  onChange={(e) => setJobUrl(e.target.value)}
                  placeholder="https://example.com/careers/software-intern"
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-accent-blue focus:outline-none dark:border-navy-600 dark:bg-navy-900 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-300">
                  <FileText className="h-3.5 w-3.5 text-accent-purple" />
                  Job Description (Optional)
                </label>
                <textarea
                  rows={3}
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste the job description, salary details, or recruiter email/message here..."
                  className="w-full resize-none rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-accent-blue focus:outline-none dark:border-navy-600 dark:bg-navy-900 dark:text-white"
                />
              </div>
            </div>
          )}

          {/* Main Chat Input */}
          <div className="flex items-end gap-2 rounded-2xl border border-slate-300 bg-slate-50 p-2 shadow-sm focus-within:border-accent-blue dark:border-navy-700 dark:bg-navy-850">
            <textarea
              rows={1}
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Paste a job listing URL, job description, or ask a follow-up question..."
              className="max-h-36 flex-1 resize-none bg-transparent px-2 py-2 text-sm text-slate-900 placeholder-slate-400 focus:outline-none dark:text-white"
            />
            <button
              type="submit"
              disabled={isSending}
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-r from-accent-blue to-accent-purple text-white shadow-md transition hover:opacity-95 disabled:opacity-50"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
