"use client";

import Link from "next/link";
import {
  ArrowRight,
  Check,
  MessageCircle,
  ShieldCheck,
  Activity,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";
import { useTranslation } from "@/app/providers/I18nProvider";
import { BRANDING } from "@/lib/branding";
import BrandMark from "@/components/ui/BrandMark";

function ActionLink({ href, children, light = false }) {
  return (
    <Link
      href={href}
      className={`inline-flex min-h-12 items-center justify-center gap-3 rounded-xl px-6 text-sm font-semibold transition-colors ${
        light
          ? "border border-slate-300 bg-white text-slate-900 hover:border-blue-500 hover:text-blue-700"
          : "bg-blue-600 text-white hover:bg-blue-700"
      }`}
    >
      {children}
      <ArrowRight size={17} aria-hidden="true" />
    </Link>
  );
}

const PAPER_PLAN_EXAMPLE = { pair: "BTC/USDT", maxScore: 40, benchmarkScore: 47 };

function PaperPlanExample({ copy }) {
  const { pair, maxScore, benchmarkScore } = PAPER_PLAN_EXAMPLE;
  const meetsScoreRule = benchmarkScore <= maxScore;

  return (
    <figure aria-labelledby="paper-plan-example-title" className="relative min-w-0 overflow-hidden rounded-[26px] bg-[linear-gradient(145deg,#101a35_0%,#172b53_100%)] p-5 text-white sm:p-8">
      <div aria-hidden="true" className="pointer-events-none absolute -bottom-28 -right-20 h-80 w-80 rotate-[-54deg] border border-blue-300/10" />
      <figcaption className="relative flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2"><BrandMark className="h-7 w-7 shrink-0 text-white" /><span id="paper-plan-example-title" className="text-sm font-semibold text-blue-200">{copy.exampleLabel}</span></div>
        <span className="rounded-full border border-white/15 px-2.5 py-1 text-xs font-medium text-slate-200">{pair}</span>
      </figcaption>
      <p className="relative mt-6 text-lg font-semibold leading-snug sm:text-xl">{copy.examplePrompt}</p>
      <dl className="relative mt-5 grid grid-cols-2 gap-3">
        <div className="min-w-0 rounded-xl border border-white/15 bg-white/5 px-3 py-3">
          <dt className="break-words text-xs font-medium text-blue-200">{copy.exampleRuleLabel}</dt>
          <dd className="mt-1 text-lg font-semibold tabular-nums">{copy.exampleMaxLabel} {maxScore}</dd>
        </div>
        <div className="min-w-0 rounded-xl border border-white/15 bg-white/5 px-3 py-3">
          <dt className="break-words text-xs font-medium text-blue-200">{copy.exampleScoreLabel}</dt>
          <dd className="mt-1 text-lg font-semibold tabular-nums">{benchmarkScore}<span className="text-xs font-normal text-slate-300"> / 100</span></dd>
        </div>
      </dl>
      <div className="relative mt-4 rounded-xl border border-white/15 bg-slate-950/25 p-4">
        <p className="text-xs font-semibold text-blue-200">CFO</p>
        <p className="mt-1 text-base font-semibold leading-snug">{meetsScoreRule ? copy.exampleResponseMet : copy.exampleResponse}</p>
        <p className="mt-2 text-sm leading-6 text-slate-300">{copy.exampleDetail}</p>
      </div>
      <p className="relative mt-4 flex items-center gap-2 text-xs font-medium text-blue-200"><ShieldCheck size={16} className="shrink-0" aria-hidden="true" />{copy.exampleGuardrail}</p>
      <p className="relative mt-2 text-xs leading-5 text-slate-400">{copy.exampleDisclaimer}</p>
    </figure>
  );
}

export default function LandingPage() {
  const { isAuthenticated } = useAuth();
  const { t } = useTranslation();
  const c = t.publicPages.landing;
  const destination = isAuthenticated ? "/asset" : "/register";
  const action = isAuthenticated ? c.openDashboard : c.createAccount;
  const steps = [
    [MessageCircle, c.step1Title, c.step1Body],
    [Activity, c.step2Title, c.step2Body],
    [ShieldCheck, c.step3Title, c.step3Body],
  ];
  const monthlyPrice = 99;

  return (
    <div className="min-h-screen bg-white text-slate-950">
      <header className="relative z-20 border-b border-slate-200/80 bg-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5 sm:h-20 sm:px-8">
          <Link href="/" className="flex shrink-0 items-center gap-2 sm:gap-3" aria-label={c.brandHome}>
            <BrandMark className="h-8 w-8 text-slate-950 sm:h-9 sm:w-9" />
            <span className="whitespace-nowrap text-sm font-bold sm:text-lg">{BRANDING.APP_NAME}</span>
          </Link>
          <nav className="hidden items-center gap-8 md:flex" aria-label={c.siteNavigation}>
            <a href="#hoe-het-werkt" className="text-sm font-medium text-slate-600 hover:text-blue-700">{c.seeHow}</a>
            <a href="#prijzen" className="text-sm font-medium text-slate-600 hover:text-blue-700">{c.pricingEyebrow}</a>
          </nav>
          <div className="flex items-center gap-4">
            {!isAuthenticated && <Link href="/login" className="text-sm font-semibold text-slate-700 hover:text-blue-700">{c.login}</Link>}
            <Link href={destination} className="hidden min-h-10 items-center gap-2 rounded-xl bg-slate-950 px-5 text-sm font-semibold text-white hover:bg-blue-700 sm:inline-flex">
              {action}<ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="bg-[#f3f6fb]">
          <div className="mx-auto grid max-w-7xl gap-12 px-5 pb-16 pt-16 sm:px-8 sm:pt-20 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:gap-16 lg:py-24">
            <div>
              <p className="mb-5 flex items-center gap-3 text-xs font-bold tracking-wide text-blue-700">
                <span className="h-px w-7 shrink-0 bg-blue-600" aria-hidden="true" />{c.heroEyebrow}
              </p>
              <h1 className="max-w-[680px] text-5xl font-bold leading-[1.06] tracking-tight text-[#101b36] sm:text-6xl">
                {c.heroTitle}
              </h1>
              <p className="mt-7 max-w-2xl text-lg leading-relaxed text-slate-700">{c.heroBody}</p>
              <div className="mt-9 flex flex-col gap-3 sm:flex-row">
                <ActionLink href={destination}>{action}</ActionLink>
                <ActionLink href="#hoe-het-werkt" light>{c.seeHow}</ActionLink>
              </div>
              <p className="mt-5 text-sm text-slate-600">{c.heroFootnote}</p>
            </div>
            <PaperPlanExample copy={c} />
          </div>
          <div className="border-t border-slate-200/80 bg-white/75">
            <div className="mx-auto grid max-w-7xl gap-0 px-5 sm:grid-cols-3 sm:px-8">
              {[c.heroPoint1, c.heroPoint2, c.heroPoint3].map((point, index) => (
                <div key={point} className="flex items-center gap-3 border-b border-slate-200 py-4 text-sm font-medium text-slate-700 last:border-b-0 sm:border-b-0 sm:border-r sm:px-6 sm:first:pl-0 sm:last:border-r-0">
                  <span className="text-xs font-bold text-blue-600">0{index + 1}</span>{point}
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="hoe-het-werkt" className="py-20 sm:py-28">
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <div className="grid gap-6 lg:grid-cols-[1fr_1fr] lg:gap-16">
              <div>
                <p className="text-sm font-semibold text-blue-700">{c.workflowEyebrow}</p>
                <h2 className="mt-4 max-w-xl text-4xl font-semibold leading-tight sm:text-5xl">{c.workflowTitle}</h2>
              </div>
              <p className="max-w-xl self-end text-lg leading-relaxed text-slate-600">{c.workflowBody}</p>
            </div>
            <div className="mt-14 grid gap-8 border-t border-slate-200 pt-9 md:grid-cols-3 md:gap-12">
              {steps.map(([Icon, title, body], index) => (
                <div key={title}>
                  <div className="flex items-center justify-between text-blue-700"><Icon size={23} strokeWidth={1.7} aria-hidden="true" /><span className="text-sm font-semibold">0{index + 1}</span></div>
                  <h3 className="mt-7 text-xl font-semibold">{title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-slate-600">{body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="over-fomo-officer" className="py-20 sm:py-28">
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <p className="text-sm font-semibold text-blue-700">{c.platformEyebrow}</p>
            <h2 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight sm:text-5xl">{c.platformTitle}</h2>
            <div className="mt-12 grid gap-8 border-t border-slate-200 pt-8 md:grid-cols-2 md:gap-16">
              <div><Activity size={23} className="text-blue-700" aria-hidden="true" /><h3 className="mt-5 text-xl font-semibold">{c.dashboardTitle}</h3><p className="mt-3 max-w-md text-sm leading-relaxed text-slate-600">{c.dashboardBody}</p></div>
              <div><ShieldCheck size={23} className="text-emerald-700" aria-hidden="true" /><h3 className="mt-5 text-xl font-semibold">{c.botTitle}</h3><p className="mt-3 max-w-md text-sm leading-relaxed text-slate-600">{c.botBody}</p></div>
            </div>
          </div>
        </section>

        <section id="prijzen" className="bg-[#f3f6fb] py-20 sm:py-28">
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
              <div><p className="text-sm font-semibold text-blue-700">{c.pricingEyebrow}</p><h2 className="mt-4 text-4xl font-semibold sm:text-5xl">{c.pricingTitle}</h2></div>
              <p className="max-w-sm text-sm text-slate-600">{c.pricingSubtitle}</p>
            </div>
            <div className="mt-12 grid gap-8 border-t border-slate-300 pt-10 md:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] md:gap-16">
              <div>
                <h3 className="text-xl font-semibold">{c.pricing.name}</h3>
                <p className="mt-2 text-sm font-medium text-slate-600">{c.pilot.launchPrice}</p>
                <p className="mt-4 whitespace-nowrap text-5xl font-semibold tracking-tight">€{monthlyPrice}<span className="text-base font-normal tracking-normal text-slate-600"> / {c.pricePeriod}</span></p>
                <p className="mt-4 max-w-xs text-sm leading-relaxed text-slate-600">{c.pricing.coffee}</p>
              </div>
              <div className="md:border-l md:border-slate-200 md:pl-10">
                <ul className="space-y-3">{c.pricing.features.map(feature => <li key={feature} className="flex items-start gap-3 text-sm leading-relaxed text-slate-700"><Check size={17} className="mt-0.5 shrink-0 text-emerald-700" aria-hidden="true" />{feature}</li>)}</ul>
                <p className="mt-7 max-w-md text-sm font-medium leading-relaxed text-slate-900">{c.pricingActionValue}</p>
                <div className="mt-4"><ActionLink href={destination}>{action}</ActionLink></div>
                {!isAuthenticated && <p className="mt-3 text-xs leading-relaxed text-slate-600">{c.pricing.signupNote}</p>}
              </div>
            </div>
          </div>
        </section>

        <section id="pilot" aria-labelledby="pilot-title" className="mx-auto max-w-7xl px-5 py-14 sm:px-8 sm:py-20">
          <div className="rounded-[24px] border border-slate-200 bg-[#f3f6fb] px-5 py-12 text-center sm:px-12 sm:py-16">
            <p className="text-xs font-bold uppercase tracking-wider text-blue-700">{c.pilot.eyebrow}</p>
            <h2 id="pilot-title" className="mx-auto mt-4 max-w-3xl text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">{c.pilot.title}</h2>
            <p className="mx-auto mt-4 max-w-lg text-base leading-relaxed text-slate-700 sm:text-lg">{c.pilot.body}</p>
            <div className="mt-7"><ActionLink href={destination}>{isAuthenticated ? c.openDashboard : c.pilot.action}</ActionLink></div>
            {!isAuthenticated && <p className="mt-3 text-sm text-slate-600">{c.pilot.accountNote}</p>}
          </div>
        </section>
      </main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-7 sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <Link href="/" className="inline-flex w-fit items-center gap-2 text-sm font-semibold text-slate-950" aria-label={c.brandHome}>
            <BrandMark className="h-7 w-7 shrink-0" />
            <span>© {BRANDING.APP_NAME}</span>
          </Link>
          <nav aria-label={c.pilot.footerNavigation} className="flex flex-wrap gap-x-6 gap-y-3 text-sm text-slate-700">
            <a href="#over-fomo-officer" className="hover:text-blue-700 hover:underline">{c.pilot.about}</a>
            <a href="#hoe-het-werkt" className="hover:text-blue-700 hover:underline">{c.seeHow}</a>
            {!isAuthenticated && <Link href="/login" className="hover:text-blue-700 hover:underline">{c.login}</Link>}
          </nav>
        </div>
      </footer>
    </div>
  );
}
