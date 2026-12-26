import React from "react";
import { ShieldCheck, Search, FileText, BrainCircuit, Scale } from "lucide-react";

export default function AboutPage() {
  return (
    <div className="flex-1 overflow-y-auto bg-white dark:bg-navy-900 px-6 py-10">
      <div className="mx-auto max-w-3xl space-y-8">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-accent-blue to-accent-purple text-white shadow-lg">
            <ShieldCheck className="h-7 w-7" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
              About OfferCheck
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Evidence-based job and internship verification powered by You.com APIs
            </p>
          </div>
        </div>

        <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          OfferCheck helps students and job seekers investigate suspicious job offers, internships,
          and recruiter outreach. Instead of guessing or making black-box claims, OfferCheck
          collects live web evidence, evaluates transparent fraud and legitimacy indicators, and
          reports both a risk score and an evidence-coverage confidence level.
        </p>

        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 dark:border-navy-700 dark:bg-navy-850">
            <Search className="mb-2 h-5 w-5 text-accent-blue" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              You.com Search API
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Searches for official company websites, careers pages, recruiter history, and scam
              reports.
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 dark:border-navy-700 dark:bg-navy-850">
            <FileText className="mb-2 h-5 w-5 text-accent-purple" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              You.com Extract API
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Extracts full-page content from submitted job URLs and discovered corporate pages.
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 dark:border-navy-700 dark:bg-navy-850">
            <BrainCircuit className="mb-2 h-5 w-5 text-accent-cyan" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              You.com Research API
            </h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Performs multi-step cross-source investigation into company legitimacy and hiring
              practices.
            </p>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5 dark:border-navy-700 dark:bg-navy-850">
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <Scale className="h-4 w-4 text-accent-blue" />
            Transparent Risk Scoring (0–100)
          </div>
          <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
            <li>
              <strong>0–25 (Low Risk):</strong> Positive corporate & listing signals with no fraud
              indicators detected.
            </li>
            <li>
              <strong>26–50 (Moderate Risk):</strong> Limited evidence or minor caution flags;
              verify directly with the company.
            </li>
            <li>
              <strong>51–75 (High Risk):</strong> Multiple significant warning signs such as
              unofficial contact channels or missing official listings.
            </li>
            <li>
              <strong>76–100 (Very High Risk):</strong> Critical indicators like upfront fees,
              security deposits, or credible scam reports.
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}
