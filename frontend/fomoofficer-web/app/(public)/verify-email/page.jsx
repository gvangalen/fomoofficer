"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { API_BASE_URL } from "@/lib/config";
import { useTranslation } from "@/app/providers/I18nProvider";
import { BRANDING } from "@/lib/branding";

export default function VerifyEmailPage() {
  const { t, locale } = useTranslation();
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [state, setState] = useState("ready");
  const [resending, setResending] = useState(false);

  useEffect(() => {
    const raw = new URLSearchParams(window.location.hash.slice(1)).get("token") || "";
    setToken(raw);
    if (window.location.hash) window.history.replaceState(null, "", "/verify-email");
  }, []);

  const confirm = async () => {
    if (!token || state === "working") return;
    if (password.length < 8 || password !== confirmPassword) {
      setState("password_invalid");
      return;
    }
    setState("working");
    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/verify-email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, password }),
      });
      setState(response.ok ? "done" : "invalid");
      setToken("");
      setPassword("");
      setConfirmPassword("");
    } catch {
      setState("error");
    }
  };

  const resend = async (event) => {
    event.preventDefault();
    if (!email || resending) return;
    setResending(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/verify-email/resend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, locale }),
      });
      setState(response.ok ? "resent" : "error");
    } catch {
      setState("error");
    } finally {
      setResending(false);
    }
  };

  const message = state === "done" ? t?.auth?.verificationSuccess
    : state === "password_invalid" ? t?.auth?.verificationPasswordInvalid
    : state === "invalid" ? t?.auth?.verificationInvalid
    : state === "resent" ? t?.auth?.verificationResent
    : state === "error" ? t?.auth?.verificationError
    : state === "working" ? t?.auth?.verificationWorking
    : token ? t?.auth?.verificationPrompt : t?.auth?.verificationNoLink;

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg-premium-gradient)] px-4">
      <div className="w-full max-w-md card bg-white/95 backdrop-blur-sm p-10">
        <img src="/fomoofficer-icon.svg" alt="CFO" className="mx-auto h-16 w-16 rounded-2xl" />
        <h1 className="mt-6 text-center text-2xl font-bold">{BRANDING.APP_NAME}</h1>
        <p role="status" className="mt-6 text-center text-sm text-slate-700">{message}</p>
        {token && state !== "done" && (
          <div className="mt-8 space-y-3">
            <label htmlFor="verify-password" className="block text-sm font-medium">{t?.auth?.newPassword}</label>
            <input id="verify-password" type="password" required minLength={8} maxLength={72}
              autoComplete="new-password" value={password}
              onChange={(event) => setPassword(event.target.value)} className="trade-input w-full" />
            <label htmlFor="verify-confirm-password" className="block text-sm font-medium">{t?.auth?.confirmPassword}</label>
            <input id="verify-confirm-password" type="password" required minLength={8} maxLength={72}
              autoComplete="new-password" value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)} className="trade-input w-full" />
            <button type="button" onClick={confirm} disabled={state === "working"}
              className="btn-primary w-full py-4">{t?.auth?.confirmEmail}</button>
          </div>
        )}
        {state !== "done" && (
          <form onSubmit={resend} className="mt-8 space-y-3">
            <label htmlFor="verification-email" className="block text-sm font-medium">{t?.auth?.email}</label>
            <input id="verification-email" type="email" required value={email}
              onChange={(event) => setEmail(event.target.value)} className="trade-input w-full"
              placeholder={t?.auth?.emailPlaceholder} />
            <button type="submit" disabled={resending} className="btn-primary w-full py-4">
              {t?.auth?.resendVerificationLink}
            </button>
          </form>
        )}
        <Link href="/login" className="mt-8 block text-center text-sm font-bold text-blue-700 underline">
          {t?.auth?.backToLogin}
        </Link>
      </div>
    </div>
  );
}
