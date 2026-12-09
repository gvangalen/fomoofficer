"use client";

import { useEffect, useMemo } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  BrainCircuit,
  CheckCircle2,
  ClipboardList,
  Sparkles,
  User,
} from "lucide-react";

import { useTranslation } from "@/app/providers/I18nProvider";
import { useOnboarding } from "@/hooks/useOnboarding";
import { trackAssistantEvent } from "@/lib/api/assistantAnalytics";
import { onboardingCompletionDescription } from "@/lib/onboardingCompletionCopy";

const PHASE_ICONS = {
  profile: User,
  analysis: BrainCircuit,
  plan: ClipboardList,
  automation: Bot,
};

export default function OnboardingPage() {
  const { t } = useTranslation();
  const overviewCopy = t?.traderProfile?.onboardingOverview || {};
  const onboardingPageCopy = t?.traderProfile?.onboardingPage || {};
  const {
    loading,
    onboardingComplete,
    currentPhase,
    nextRoute,
    phaseStatus,
    phaseUnlocks,
    phaseMissing,
    activeAsset,
    status,
  } = useOnboarding();

  useEffect(() => {
    trackAssistantEvent({
      event_name: "screen_view",
      page: "/onboarding",
      surface: "web",
      flow_type: "onboarding_v2",
      metadata: {
        onboarding_complete: Boolean(onboardingComplete),
        current_phase: currentPhase,
        active_asset: activeAsset || null,
      },
    });
  }, [activeAsset, currentPhase, onboardingComplete]);

  const phaseMeta = useMemo(
    () => ({
      profile: {
        icon: PHASE_ICONS.profile,
        title: overviewCopy?.steps?.profile?.title || "Profile",
        description: overviewCopy?.steps?.profile?.description || "Profile",
      },
      analysis: {
        icon: PHASE_ICONS.analysis,
        title: overviewCopy?.steps?.asset?.title || "Analysis",
        description: overviewCopy?.steps?.asset?.description || "Analysis",
      },
      plan: {
        icon: PHASE_ICONS.plan,
        title: overviewCopy?.steps?.setup?.title || "My Plan",
        description: overviewCopy?.steps?.setup?.description || "My Plan",
      },
      automation: {
        icon: PHASE_ICONS.automation,
        title: overviewCopy?.steps?.bot?.title || "Automation",
        description: overviewCopy?.steps?.bot?.description || "Automation",
      },
    }),
    [overviewCopy],
  );

  function tokenLabel(phaseKey, token) {
    const labels = onboardingPageCopy?.tokenLabels?.[phaseKey];
    return labels?.[token] || token.replace(/_/g, " ");
  }

  const phases = useMemo(
    () => ["profile", "analysis", "plan", "automation"].map((key) => {
      const meta = phaseMeta[key];
      return {
        key,
        ...meta,
        complete: Boolean(phaseStatus?.[key]),
        unlocked: Boolean(phaseUnlocks?.[key]),
        missing: phaseMissing?.[key] || [],
      };
    }),
    [phaseMeta, phaseMissing, phaseStatus, phaseUnlocks],
  );

  const requiredPhases = phases.filter((phase) => phase.key !== "automation");
  const completedCount = requiredPhases.filter((phase) => phase.complete).length;
  const progressPercent = Math.round((completedCount / requiredPhases.length) * 100);
  const activePhase = phases.find((phase) => phase.key === currentPhase) || phases[0];

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
          <div className="flex flex-col items-center gap-4">
          <div className="h-12 w-12 animate-spin rounded-full border-4 border-blue-600/30 border-t-blue-600" />
          <p className="text-xs font-black uppercase tracking-[0.2em] text-slate-500">
            {overviewCopy?.loading || "Loading onboarding"}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-5 py-5 lg:py-7">
      <section className="overflow-hidden rounded-2xl bg-[linear-gradient(145deg,#101a35_0%,#172b53_100%)] text-white">
        <div className="px-6 py-6 sm:px-8 sm:py-9">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-blue-200">
                <Sparkles size={13} />
                {onboardingPageCopy?.eyebrow || "Guided onboarding"}
              </div>
              <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
                {onboardingPageCopy?.title || "Set up the real product flow, step by step"}
              </h1>
              <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-300">
                {onboardingPageCopy?.description ||
                  "CFO guides you through the same workspaces you will use every day: Analysis, My Plan and Automation. Reflection stays outside onboarding and fills itself later."}
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                {activeAsset ? <span className="rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-medium text-white">
                  {onboardingPageCopy?.activeAssetLabel || "Asset"}: {activeAsset}
                </span> : null}
                <span className="rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-medium text-white">
                  {completedCount}/{requiredPhases.length} {onboardingPageCopy?.phasesCompleteLabel || "phases complete"}
                </span>
              </div>
            </div>
            <div className="w-full max-w-[176px] shrink-0">
              <div className="flex items-end justify-between"><span className="text-3xl font-bold">{progressPercent}%</span><span className="text-xs font-semibold text-blue-200">{onboardingPageCopy?.readyLabel || "Ready"}</span></div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/20"><div className="h-full rounded-full bg-[#a8baff]" style={{ width: `${progressPercent}%` }} /></div>
            </div>
          </div>
        </div>
        <ol className="grid grid-cols-2 gap-px border-t border-white/15 bg-white/15 lg:grid-cols-4">
          {phases.map((phase, index) => {
            const Icon = phase.icon;
            return <li key={phase.key} aria-current={phase.key === currentPhase ? "step" : undefined} className={`flex min-w-0 items-center gap-2 bg-[#18294c] px-3 py-3 sm:gap-3 sm:px-5 sm:py-4 ${phase.key === currentPhase ? "ring-1 ring-inset ring-blue-300/50" : ""} ${!phase.unlocked && !phase.complete ? "opacity-65" : ""}`}>
              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${phase.complete ? "bg-emerald-400/20 text-emerald-200" : phase.key === currentPhase ? "bg-blue-300/20 text-blue-100" : "bg-white/10 text-slate-300"}`}>
                {phase.complete ? <CheckCircle2 size={17} /> : <Icon size={17} />}
              </span>
              <span className="min-w-0"><span className="block text-[10px] font-semibold uppercase tracking-widest text-blue-200">0{index + 1}</span><span className="block truncate text-xs font-semibold text-white sm:text-sm">{phase.title}</span></span>
            </li>;
          })}
        </ol>
      </section>

      {onboardingComplete ? (
        <section className="rounded-2xl border border-emerald-200 bg-white p-6 dark:border-emerald-900/50 dark:bg-[#0f172a] sm:p-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-3xl">
              <div className="text-[10px] font-black uppercase tracking-[0.28em] text-emerald-600 dark:text-emerald-400">
                {onboardingPageCopy?.completeEyebrow || "Onboarding complete"}
              </div>
              <h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 dark:text-slate-50">
                {onboardingPageCopy?.completeTitle || "You are ready to work with CFO"}
              </h2>
              <p className="mt-3 text-sm font-medium leading-7 text-slate-600 dark:text-slate-400">
                {onboardingCompletionDescription(onboardingPageCopy, status) ||
                  "Your profile, analysis and first setup are saved. You can add a strategy or bot later."}
              </p>
            </div>
            <Link
              href={activeAsset ? `/asset?symbol=${encodeURIComponent(activeAsset)}` : "/asset"}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-emerald-700"
            >
              {onboardingPageCopy?.completeCta || "Go to Analysis"}
              <ArrowRight size={14} />
            </Link>
          </div>
        </section>
      ) : (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-[#0f172a] sm:p-8">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
            <div className="max-w-3xl">
              <div className="text-[10px] font-black uppercase tracking-[0.28em] text-blue-600 dark:text-blue-400">
                {onboardingPageCopy?.phaseEyebrow || "CFO guides this phase"}
              </div>
              <div className="mt-2 flex items-center justify-between gap-3">
                <h2 className="text-2xl font-bold tracking-tight text-slate-950 dark:text-slate-50">{activePhase.title}</h2>
                <Link href={nextRoute} className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700 lg:hidden">
                  {onboardingPageCopy?.openStepCta || overviewCopy?.openStep || "Open step"}<ArrowRight size={13} />
                </Link>
              </div>
              <p className="mt-3 text-sm font-medium leading-7 text-slate-600 dark:text-slate-400">
                {activePhase.description}
              </p>
            </div>

            <div className="hidden w-full flex-col gap-3 lg:flex lg:w-auto lg:min-w-[240px]">
              <Link
                href={nextRoute}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-blue-700"
              >
                {onboardingPageCopy?.openStepCta || overviewCopy?.openStep || "Open step"}
                <ArrowRight size={14} />
              </Link>
              <p className="text-center text-[11px] font-bold leading-relaxed text-slate-500 dark:text-slate-400">
                {onboardingPageCopy?.helper ||
                  "CFO will explain the current action inside the workspace and highlight the right place to continue."}
              </p>
            </div>
          </div>
          {activePhase.missing.length > 0 ? (
            <div className="mt-5 max-w-2xl rounded-xl border border-blue-100 bg-blue-50 px-5 py-4 dark:border-blue-900/40 dark:bg-blue-950/20">
              <div className="text-[10px] font-black uppercase tracking-[0.22em] text-blue-600 dark:text-blue-400">
                {onboardingPageCopy?.checklistLabel || "Checklist"}
              </div>
              <ul className="mt-3 space-y-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
                {activePhase.missing.map((token) => (
                  <li key={token} className="flex items-start gap-3">
                    <span className="mt-1 inline-flex h-2 w-2 rounded-full bg-blue-500" />
                    <span>{tokenLabel(activePhase.key, token)}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>
      )}
    </div>
  );
}
