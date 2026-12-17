"use client";

import { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Mail, UserPlus, User, ShieldCheck } from "lucide-react";

import { API_BASE_URL } from "@/lib/config";
import { useAuth } from "@/components/auth/AuthProvider";
import { useModal } from "@/components/modal/ModalProvider";
import { useTranslation } from "@/app/providers/I18nProvider";
import { getOnboardingStatus } from "@/lib/api/onboarding";
import { BRANDING } from "@/lib/branding";

async function resolvePostRegisterDestination() {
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
    return activeAsset ? `/asset?symbol=${encodeURIComponent(activeAsset)}` : "/asset";
  } catch (error) {
    console.warn("⚠️ Could not resolve onboarding status after register:", error);
    return "/onboarding/profile";
  }
}

export default function RegisterPage() {
  const router = useRouter();
  const { isAuthenticated, sessionChecked } = useAuth();
  const { showSnackbar } = useModal();
  const { t, locale } = useTranslation();

  const [name, setName] = useState(""); 
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [registrationError, setRegistrationError] = useState("");
  const [submitted, setSubmitted] = useState(false);

  // voorkomt dubbele redirects zoals bij login
  const redirected = useRef(false);

  // 🚀 Als user al ingelogd is EN de sessie is geverifieerd door backend → direct naar dashboard
  useEffect(() => {
    if (sessionChecked && isAuthenticated && !redirected.current) {
      redirected.current = true;
      void resolvePostRegisterDestination().then((destination) => {
        router.replace(destination);
      });
    }
  }, [isAuthenticated, sessionChecked, router]);

  const handleRegister = async (e) => {
    e.preventDefault();

    setLoading(true);
    setRegistrationError("");

    try {
      // 1️⃣ Account aanmaken
      const res = await fetch(`${API_BASE_URL}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          first_name: name,
          email,
          locale,
        }),
      });

      if (!res.ok) {
        const message = res.status === 429
          ? t?.auth?.registerRateLimited
          : res.status === 400
            ? t?.auth?.registerFailed
            : t?.auth?.registerUnavailable;
        setRegistrationError(message || t?.auth?.registerFailed);
        return;
      }

      setSubmitted(true);
      showSnackbar(t?.auth?.registerSuccess, "success");
    } catch (err) {
      console.error("❌ Register fout:", err);
      setRegistrationError(typeof navigator !== "undefined" && !navigator.onLine
        ? t?.auth?.offline
        : t?.auth?.serverUnreachable);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg-premium-gradient)] px-4">
      <div className="w-full max-w-md card bg-white/95 backdrop-blur-sm p-10 animate-fade-in">

        <div className="text-center mb-10">
          <div className="flex items-center justify-center gap-4 mb-10 scale-110 group">
            <div className="relative">
              <img 
                src="/fomoofficer-icon.svg"
                alt="CFO"
                className="h-20 w-20 object-contain rounded-2xl transition-all duration-500" 
              />
            </div>
            <div className="flex flex-col items-start justify-center text-left">
              <div className="text-3xl font-black text-slate-900 dark:text-white tracking-tight leading-none mb-1.5 transition-colors duration-300 group-hover:text-blue-600 dark:group-hover:text-blue-400">
                {BRANDING.APP_NAME}
              </div>
              <div className="flex items-center gap-1.5 text-blue-600 dark:text-blue-500 mb-2">
                <div className="animate-pulse-soft">
                  <ShieldCheck size={18} strokeWidth={2.5} />
                </div>
                <div className="text-[11px] font-black uppercase tracking-[0.3em]">
                  {t?.auth?.professional}
                </div>
              </div>
              <div className="text-[8px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-[0.25em] opacity-80 border-t border-slate-100 dark:border-slate-800 pt-2 w-full">
                {t?.auth?.taglineLine1}<br/>{t?.auth?.taglineLine2}
              </div>
            </div>
          </div>
          <div className="page-label mb-3">{t?.auth?.brandEyebrow}</div>
          <h1 className="text-3xl font-bold text-foreground dark:text-slate-100 tracking-tighter text-center">
            {t?.auth?.brandTitle}
          </h1>
          <p className="page-subtitle mx-auto mt-4">
            {t?.auth?.brandRegisterDescription}
          </p>
          <p className="mt-4 text-sm font-semibold text-slate-500">
            {t?.auth?.registrationVerificationInfo}
          </p>
        </div>

        {submitted ? (
          <div className="rounded-xl border border-blue-200 bg-blue-50 px-5 py-5 text-sm text-blue-900">
            <p>{t?.auth?.registerSuccess}</p>
            <p className="mt-4">{t?.auth?.registrationExistingAccountHelp}</p>
            <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 font-bold text-blue-700 underline">
              <Link href="/login">{t?.auth?.signIn}</Link>
              <Link href="/forgot-password">{t?.auth?.forgotPassword}</Link>
            </div>
            <p className="mt-5">{t?.auth?.registrationCheckSpam}</p>
            <Link href="/verify-email" className="mt-4 inline-block font-bold text-blue-700 underline">
              {t?.auth?.resendVerificationLink}
            </Link>
          </div>
        ) : <form onSubmit={handleRegister} className="space-y-6">
          {registrationError && (
            <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
              {registrationError}
            </p>
          )}

          {/* Naam */}
          <div className="space-y-3">
            <label className="metric-label ml-1">
              {t?.auth?.fullName}
            </label>
            <div className="relative group">
              <User 
                size={18} 
                className="absolute right-5 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-blue-600 transition-colors z-10" 
              />
              <input
                type="text"
                required
                className="trade-input pr-14"
                placeholder={t?.auth?.fullNamePlaceholder}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
          </div>

          {/* E-mail */}
          <div className="space-y-3">
            <label className="metric-label ml-1">
              {t?.auth?.email}
            </label>
            <div className="relative group">
              <Mail 
                size={18} 
                className="absolute right-5 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-blue-600 transition-colors z-10" 
              />
              <input
                type="email"
                required
                className="trade-input pr-14"
                placeholder={t?.auth?.emailPlaceholder}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
          </div>

          {/* Submit */}
          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full flex items-center justify-center gap-3 py-5 text-[13px] mt-4"
          >
            {loading ? (
              <>{t?.auth?.creatingAccount}</>
            ) : (
              <>
                <UserPlus size={18} />
                {t?.auth?.createAccount?.toUpperCase?.() || t?.auth?.createAccount}
              </>
            )}
          </button>
        </form>}

        <div className="text-center mt-10 pt-8 border-t-2 border-slate-50">
          <p className="metric-label text-slate-400 mb-0 lowercase normal-case tracking-normal">
            {t?.auth?.alreadyHaveAccount}
            <Link
              href="/login"
              className="text-blue-600 font-bold hover:underline ml-2 uppercase tracking-widest text-[10px]"
            >
              {t?.auth?.signInLink}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
