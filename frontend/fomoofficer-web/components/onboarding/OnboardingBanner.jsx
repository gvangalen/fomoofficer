"use client";

import Link from "next/link";
import { ArrowRight, BrainCircuit, Bot, CheckCircle2, ClipboardList, Sparkles, User } from "lucide-react";

import { useTranslation } from "@/app/providers/I18nProvider";
import { useOnboarding } from "@/hooks/useOnboarding";

const STEP_PHASE_MAP = {
  profile: "profile",
  asset: "analysis",
  market: "analysis",
  macro: "analysis",
  technical: "analysis",
  setup: "plan",
  strategy: "plan",
  bot: "automation",
};

const PHASE_META = {
  profile: { icon: User, label: "profile" },
  analysis: { icon: BrainCircuit, label: "analysis" },
  plan: { icon: ClipboardList, label: "plan" },
  automation: { icon: Bot, label: "automation" },
};

const STEP_LABELS = {
  profile: "profile preferences",
  asset: "asset selection",
  market: "market indicator",
  macro: "macro indicator",
  technical: "technical indicator",
  setup: "setup",
  strategy: "strategy",
  bot: "bot configuration",
};

const STEP_BODIES = {
  profile:
    "Start by storing the profile details CFO actually uses: experience, style, risk and goals.",
  asset:
    "You are inside Analysis. Add one real asset first so everything else on this workspace stays anchored to the same symbol.",
  market:
    "You are inside Analysis. Open the configuration block and attach one market indicator so CFO gets the first live market evidence for this asset.",
  macro:
    "You are still inside Analysis. Add one macro indicator, such as DXY, so CFO can place the same asset inside the right regime.",
  technical:
    "You are still inside Analysis. Add one technical indicator, such as RSI or MA 200, so CFO can explain trend, momentum, and timing.",
  setup:
    "You are inside My Plan. Create one simple setup for the same asset so your analysis turns into explicit trading conditions.",
  strategy:
    "You are still inside My Plan. Create one strategy for that setup so entries, invalidation, and risk become a real execution plan.",
  bot:
    "You are inside Automation. Create one bot for the same plan and keep it safe with paper or paused mode unless you deliberately want live execution.",
};

function humanizeToken(token) {
  return String(token || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export default function OnboardingBanner({ step, phaseStatusOverrides = {}, phaseHrefOverrides = {} }) {
  const { t } = useTranslation();
  const bannerCopy = t?.traderProfile?.onboardingBanner || {};
  const {
    activeAsset,
    currentPhase,
    loading,
    onboardingComplete,
    phaseMissing,
    phaseStatus,
    phaseUnlocks,
  } = useOnboarding();

  const stepPhase = STEP_PHASE_MAP[step];
  const meta = PHASE_META[stepPhase];
  const Icon = meta?.icon;
  const phaseOrder = ["profile", "analysis", "plan", "automation"];
  const missing = phaseMissing?.[stepPhase] || [];
  const phaseComplete = (phase) => Object.hasOwn(phaseStatusOverrides, phase)
    ? Boolean(phaseStatusOverrides[phase])
    : Boolean(phaseStatus?.[phase]);
  const isPhaseComplete = phaseComplete(stepPhase);
  const requiredPhases = phaseOrder.filter((phase) => phase !== "automation");
  const completedPhaseCount = requiredPhases.filter(phaseComplete).length;
  const progressPercent = Math.round((completedPhaseCount / requiredPhases.length) * 100);
  const previousPhase = phaseOrder[phaseOrder.indexOf(stepPhase) - 1];
  const phaseHref = (phase) => {
    if (phaseHrefOverrides[phase]) return phaseHrefOverrides[phase];
    const symbolQuery = activeAsset ? `&symbol=${encodeURIComponent(activeAsset)}` : "";
    if (phase === "profile") return "/onboarding/profile";
    if (phase === "analysis") return `/onboarding/analysis?onboarding=1&step=analysis${symbolQuery}`;
    if (phase === "plan") return `/onboarding/plan?onboarding=1&step=plan${symbolQuery}`;
    return `/onboarding/automation?onboarding=1&step=automation${symbolQuery}`;
  };

  if (loading || onboardingComplete || !stepPhase || !meta || !Icon) return null;

  const phaseLabels = bannerCopy?.phaseLabels || {};
  const stepBodies = bannerCopy?.stepBodies || {};
  const label = phaseLabels?.[stepPhase] || meta.label;
  const headline = isPhaseComplete
    ? `${label} ${bannerCopy?.completeSuffix || "complete"}`
    : stepPhase === currentPhase
      ? `${label} ${bannerCopy?.inProgressSuffix || "in progress"}`
      : `${label} ${bannerCopy?.unlockedSuffix || "unlocked"}`;

  const body = (() => {
    if (stepPhase === "profile") {
      return isPhaseComplete
        ? bannerCopy?.profileComplete || "Your profile is saved. CFO can now guide the rest of the product flow around your preferences."
        : stepBodies?.profile || STEP_BODIES.profile;
    }
    if (stepPhase === "analysis") {
      return isPhaseComplete
        ? bannerCopy?.analysisComplete || "The first analysis basis is configured. CFO can now combine your asset and indicators into live context."
        : stepBodies?.[step] || STEP_BODIES[step] || `${bannerCopy?.finishPrefix || "Finish the current sub-step for"} ${STEP_LABELS[step] || "analysis"}.`;
    }
    if (stepPhase === "plan") {
      return isPhaseComplete
        ? bannerCopy?.planComplete || "Your setup and strategy are in place for the chosen asset."
        : stepBodies?.[step] || STEP_BODIES[step] || `${bannerCopy?.finishPrefix || "Finish the current sub-step for"} ${STEP_LABELS[step] || "planning"}.`;
    }
    return isPhaseComplete
      ? bannerCopy?.automationComplete || "Automation is configured. The final bot can stay paused until you deliberately activate it."
      : stepBodies?.[step] || STEP_BODIES[step] || `${bannerCopy?.finishPrefix || "Finish the current sub-step for"} ${STEP_LABELS[step] || "automation"}.`;
  })();

  const nextTaskLabel = missing.length > 0
    ? bannerCopy?.stepLabels?.[missing[0]] || humanizeToken(missing[0])
    : bannerCopy?.stepLabels?.[step] || STEP_LABELS[step] || stepPhase;

  return (
    <div className="mb-6 overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-[#0f172a]">
      <div className="border-b border-slate-100 px-6 py-5 dark:border-slate-800">
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_280px]">
          <div className="flex items-start gap-4">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-700 dark:bg-blue-950/30 dark:text-blue-300">
              {isPhaseComplete ? <CheckCircle2 size={20} /> : <Icon size={20} />}
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-[10px] font-black uppercase tracking-[0.24em] text-blue-600 dark:text-blue-400">
                <Sparkles size={12} />
                {bannerCopy?.eyebrow || "Guided onboarding"}
              </div>
              <h3 className="mt-2 text-xl font-bold tracking-tight text-slate-950 dark:text-slate-50">
                {headline}
              </h3>
              <p className="mt-2 max-w-3xl text-sm font-medium leading-6 text-slate-500 dark:text-slate-400">
                {body}
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-blue-100 bg-blue-50/70 p-5 dark:border-blue-900/40 dark:bg-blue-950/20">
            <div className="flex items-center justify-between gap-3">
              <div className="text-[10px] font-black uppercase tracking-[0.24em] text-blue-600 dark:text-blue-300">
                {bannerCopy?.progressLabel || "Progress"}
              </div>
              <div className="text-sm font-black text-blue-700 dark:text-blue-300">
                {completedPhaseCount}/{requiredPhases.length}
              </div>
            </div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-blue-100 dark:bg-blue-950/40">
              <div
                className="h-full rounded-full bg-blue-600 transition-all"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
            <div className="mt-4 text-[10px] font-black uppercase tracking-[0.24em] text-slate-500 dark:text-slate-400">
              {bannerCopy?.nextTaskLabel || "Do this now"}
            </div>
            <p className="mt-2 text-sm font-semibold leading-6 text-slate-700 dark:text-slate-200">
              {isPhaseComplete
                ? bannerCopy?.phaseReady || "This phase is stored. You can continue to the next guided step."
                : `${bannerCopy?.missingPrefix || "Missing"}: ${nextTaskLabel}`}
            </p>
            <Link
              href="/onboarding"
              className="mt-4 inline-flex items-center gap-2 text-[11px] font-black uppercase tracking-[0.2em] text-blue-700 transition hover:text-blue-800 dark:text-blue-300"
            >
              {bannerCopy?.viewCta || "View onboarding"}
              <ArrowRight size={13} />
            </Link>
            {previousPhase ? (
              <Link href={phaseHref(previousPhase)} className="mt-3 block text-sm font-semibold text-blue-700 underline-offset-2 hover:underline dark:text-blue-300">
                {bannerCopy?.previousCta || "Back to previous step"}: {phaseLabels?.[previousPhase] || PHASE_META[previousPhase].label}
              </Link>
            ) : null}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-px bg-slate-100 dark:bg-slate-800 lg:grid-cols-4">
        {phaseOrder.map((phase, index) => {
          const phaseMeta = PHASE_META[phase];
          const PhaseIcon = phaseMeta.icon;
          const complete = phaseComplete(phase);
          const unlocked = phase === "automation" && Object.hasOwn(phaseStatusOverrides, "plan")
            ? Boolean(phaseStatusOverrides.plan)
            : Boolean(phaseUnlocks?.[phase]);
          const active = phase === stepPhase;

          const phaseContent = (
            <>
              <div className="flex items-center gap-3">
                <div
                  className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
                    complete
                      ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/30 dark:text-emerald-300"
                      : active
                        ? "bg-blue-600 text-white"
                        : unlocked
                          ? "bg-blue-50 text-blue-700 dark:bg-blue-950/20 dark:text-blue-300"
                          : "bg-slate-100 text-slate-400 dark:bg-slate-900 dark:text-slate-500"
                  }`}
                >
                  {complete ? <CheckCircle2 size={16} /> : <PhaseIcon size={16} />}
                </div>
                <div className="min-w-0">
                  <div className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-400 dark:text-slate-500">
                    {index + 1}
                  </div>
                  <div className="text-sm font-black text-slate-950 dark:text-slate-50">{phaseLabels?.[phase] || phaseMeta.label}</div>
                  <div className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                    {complete
                      ? bannerCopy?.phaseDone || "Done"
                      : active
                        ? bannerCopy?.phaseCurrent || "Current"
                        : unlocked
                          ? bannerCopy?.phaseOpen || "Open"
                          : bannerCopy?.phaseLocked || "Locked"}
                  </div>
                </div>
              </div>
            </>
          );
          const canOpen = !active && (complete || unlocked);
          return canOpen ? (
            <Link key={phase} href={phaseHref(phase)} className="min-w-0 bg-white px-3 py-3 transition hover:bg-blue-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-600 dark:bg-[#06101f] dark:hover:bg-blue-950/20 sm:px-4 sm:py-4">
              {phaseContent}
            </Link>
          ) : (
            <div key={phase} className="min-w-0 bg-white px-3 py-3 dark:bg-[#06101f] sm:px-4 sm:py-4">{phaseContent}</div>
          );
        })}
      </div>
    </div>
  );
}
