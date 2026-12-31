"use client";

import { Suspense, useState, useEffect, useRef } from "react";
import { adminDestination } from "@/lib/adminRoutes.mjs";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/components/auth/AuthProvider";
import { ArrowLeft, Eye, EyeOff } from "lucide-react";
import { useModal } from "@/components/modal/ModalProvider";
import { useTranslation } from "@/app/providers/I18nProvider";
import Link from "next/link";
import { clearOnboardingStatusCache, getOnboardingStatus } from "@/lib/api/onboarding";
import { BRANDING } from "@/lib/branding";
import BrandMark from "@/components/ui/BrandMark";

function normalizeAssetSymbolFromPath(path) {
  if (!path || !path.startsWith("/asset")) return "";
  try {
    const url = new URL(path, "https://tradamind.local");
    return String(url.searchParams.get("symbol") || "").trim().toUpperCase();
  } catch {
    return "";
  }
}

async function resolvePostLoginDestination(nextPath) {
  const adminPath = adminDestination(nextPath);
  if (adminPath) return adminPath;
  try {
    const status = await getOnboardingStatus();
    const isComplete = status?.onboarding_complete ?? status?.phases_completed?.complete ?? (
      status?.has_profile &&
      status?.has_asset &&
      status?.has_market &&
      status?.has_macro &&
      status?.has_technical &&
      status?.has_setup &&
      status?.has_strategy &&
      status?.has_bot
    );
    if (!isComplete) return status?.next_route || "/onboarding/profile";
    const activeAsset = String(status?.active_asset || "").trim().toUpperCase();
    if (activeAsset) {
      const nextAsset = normalizeAssetSymbolFromPath(nextPath);
      if (nextAsset && nextAsset === activeAsset) {
        return nextPath;
      }
      if (nextPath && !nextPath.startsWith("/login") && !nextPath.startsWith("/register")) {
        if (!nextPath.startsWith("/asset") && !nextPath.startsWith("/onboarding")) {
          return nextPath;
        }
      }
      return `/asset?symbol=${encodeURIComponent(activeAsset)}`;
    }
  } catch (error) {
    console.warn("⚠️ Could not resolve onboarding status after login:", error);
  }

  if (!nextPath || nextPath.startsWith("/login") || nextPath.startsWith("/register")) {
    return "/asset";
  }
  return nextPath;
}

function LoginPageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { login, isAuthenticated, sessionChecked } = useAuth();
  const { showSnackbar } = useModal();
  const { t, locale } = useTranslation();
  const copy = t?.auth || {};
  const nextPath = searchParams.get("next") || "/asset";
  const reason = searchParams.get("reason");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // voorkomt dubbele redirects
  const redirected = useRef(false);

  /* -------------------------------------------------------
     🚀 Als al ingelogd EN geverifieerd → dashboard
  ------------------------------------------------------- */
  useEffect(() => {
    if (!sessionChecked || !isAuthenticated || redirected.current) return;
    redirected.current = true;
    void resolvePostLoginDestination(nextPath).then((destination) => {
      router.push(destination);
    });
  }, [isAuthenticated, sessionChecked, nextPath, router]);

  /* -------------------------------------------------------
     LOGIN HANDLER
  ------------------------------------------------------- */
  const handleLogin = async (e) => {
    e.preventDefault();

    if (submitting) return;

    setSubmitting(true);

    const res = await login(email, password, locale);

    if (!res.success) {
      showSnackbar(res.message || t?.auth?.loginFailed, "danger");
      setSubmitting(false);
      return;
    }

    showSnackbar(t?.auth?.welcomeBack, "success");
    clearOnboardingStatusCache();
    const destination = await resolvePostLoginDestination(nextPath);
    router.push(destination);
  };

  return (
    <main className="min-h-screen bg-white text-[#101b36]">
      <div className="mx-auto grid min-h-screen max-w-[1440px] gap-12 p-6 lg:grid-cols-[minmax(0,600px)_minmax(0,1fr)] lg:gap-16">
        <aside className="relative hidden min-h-[calc(100vh-3rem)] overflow-hidden rounded-[26px] bg-[linear-gradient(145deg,#101a35_0%,#172b53_100%)] p-12 text-white lg:flex lg:flex-col" aria-label={copy.coachEyebrow}>
          <div className="relative z-10 flex items-center gap-3">
            <BrandMark className="h-9 w-9 text-white" />
            <span className="text-2xl font-bold tracking-tight">{BRANDING.APP_NAME}</span>
          </div>
          <div className="relative z-10 my-auto pb-16">
            <p className="flex items-center gap-3 text-[11px] font-bold uppercase tracking-[0.22em] text-blue-200">
              <span className="h-px w-7 bg-blue-300" />{copy.coachEyebrow}
            </p>
            <h2 className="mt-6 text-5xl font-bold leading-[1.08] tracking-tight xl:text-6xl">
              {copy.coachTitleLine1}<br /><span className="text-[#a8baff]">{copy.coachTitleLine2}</span>
            </h2>
            <p className="mt-7 max-w-[420px] text-base leading-7 text-slate-300">{copy.coachDescription}</p>
            <section className="mt-8 max-w-[470px] rounded-2xl border border-blue-200/20 bg-[#233a60]/75 p-5 shadow-[0_16px_50px_rgba(4,13,35,0.2)] backdrop-blur-md" aria-label={copy.sampleBadge}>
              <div className="flex items-center justify-between gap-3 border-b border-blue-200/15 pb-4">
                <div className="flex min-w-0 items-center gap-3">
                  <BrandMark aria-hidden="true" className="h-9 w-9 shrink-0 rounded-lg bg-blue-300/15 p-1.5 text-white" />
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-white">{copy.sampleTitle}</p>
                    <p className="mt-0.5 text-xs text-blue-100">{copy.coachEyebrow}</p>
                  </div>
                </div>
                <span className="shrink-0 rounded-md bg-blue-300/15 px-2 py-1 text-[10px] font-bold uppercase tracking-widest text-blue-100">{copy.sampleBadge}</span>
              </div>
              <div className="mt-5 space-y-5">
                <div className="ml-auto max-w-[80%] rounded-2xl rounded-br-md bg-[#456bc3] px-4 py-3">
                  <span className="sr-only">{copy.sampleUserLabel}: </span>
                  <p className="text-sm leading-6 text-white">{copy.sampleUserMessage}</p>
                </div>
                <div className="flex items-start gap-3">
                  <BrandMark aria-hidden="true" className="mt-1 h-6 w-6 shrink-0 text-white" />
                  <div className="min-w-0 flex-1 space-y-3">
                    <span className="sr-only">{copy.sampleCoachLabel}: </span>
                    <p className="text-sm leading-6 text-slate-100">{copy.sampleCoachMessage}</p>
                    <p className="text-sm leading-6 text-slate-100">{copy.sampleCoachReply}</p>
                  </div>
                </div>
              </div>
            </section>
          </div>
          <div aria-hidden="true" className="pointer-events-none absolute -bottom-16 right-[-80px] h-72 w-80 rotate-[-54deg] border border-blue-300/10" />
          <div aria-hidden="true" className="pointer-events-none absolute -bottom-16 right-[50px] h-72 w-80 rotate-[-54deg] border border-blue-300/10" />
        </aside>

        <div className="flex min-w-0 flex-col px-0 sm:px-6 lg:px-0">
          <div className="flex items-center border-b border-slate-200 pb-6 pt-5 lg:hidden">
            <BrandMark className="h-11 w-11 text-[#101b36]" />
            <span className="ml-3 text-2xl font-bold tracking-tight">{BRANDING.APP_NAME}</span>
          </div>
          <Link href="/" className="mt-5 hidden items-center justify-end gap-2 text-sm font-semibold text-slate-500 hover:text-blue-700 lg:flex"><ArrowLeft size={16} />{copy.backHome}</Link>

          <div className="mx-auto flex w-full max-w-[405px] flex-1 flex-col justify-center py-16 lg:py-12">
            <h1 className="text-4xl font-bold tracking-tight text-[#101b36]">{copy.signIn}</h1>
            <p className="mt-3 text-base text-slate-600">{copy.loginWelcome}</p>
            {reason === "session_expired" ? <p role="status" className="mt-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-800">{copy.sessionExpired}</p> : null}

            <form onSubmit={handleLogin} className="mt-10 space-y-6">
              <div>
                <label htmlFor="login-email" className="mb-2 block text-sm font-semibold">{copy.email}</label>
                <input id="login-email" name="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder={copy.emailPlaceholder} className="h-14 w-full rounded-xl border border-slate-300 bg-white px-4 text-base text-slate-950 outline-none transition focus:border-blue-600 focus:ring-4 focus:ring-blue-600/10" />
              </div>
              <div>
                <div className="mb-2 flex items-center justify-between gap-3">
                  <label htmlFor="login-password" className="text-sm font-semibold">{copy.password}</label>
                  <Link href="/forgot-password" className="text-sm font-semibold text-blue-700 hover:underline">{copy.forgotPassword}</Link>
                </div>
                <div className="relative">
                  <input id="login-password" name="password" type={showPassword ? "text" : "password"} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder={copy.passwordPlaceholder} className="h-14 w-full rounded-xl border border-slate-300 bg-white px-4 pr-14 text-base text-slate-950 outline-none transition focus:border-blue-600 focus:ring-4 focus:ring-blue-600/10" />
                  <button type="button" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? copy.hidePassword : copy.showPassword} aria-pressed={showPassword} className="absolute right-2 top-1/2 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-blue-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-600">
                    {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                  </button>
                </div>
              </div>
              <button type="submit" disabled={submitting} className="flex h-14 w-full items-center justify-center rounded-xl bg-[#315cf5] px-5 text-base font-semibold text-white transition hover:bg-blue-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 disabled:cursor-wait disabled:opacity-60">{submitting ? copy.signingIn : copy.signIn}</button>
            </form>

            <div className="mt-8 border-t border-slate-200 pt-5 text-sm text-slate-600">
              {copy.noAccount}<Link href="/register" className="ml-2 font-semibold text-blue-700 hover:underline">{copy.createOne}</Link>
            </div>
            <Link href="/" className="mt-14 flex items-center gap-3 text-base font-semibold text-slate-600 hover:text-blue-700 lg:hidden"><ArrowLeft size={19} />{copy.backHome}</Link>
          </div>
        </div>
      </div>
    </main>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-white" />}>
      <LoginPageContent />
    </Suspense>
  );
}
