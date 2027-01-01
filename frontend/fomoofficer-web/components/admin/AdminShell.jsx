"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Activity, ArrowLeft, BrainCircuit, ChevronRight, FileText,
  Home, Laptop, LogOut, Menu, Monitor, ShieldCheck, Users, Mail, X } from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";
import { useTranslation } from "@/app/providers/I18nProvider";
import { adminRoutes, adminSection, qualityTarget } from "@/lib/adminRoutes.mjs";
import BrandMark from "@/components/ui/BrandMark";
import { BRANDING } from "@/lib/branding";
import styles from "./AdminShell.module.css";

const groups = [
  [["today", Home], ["quality", ShieldCheck]],
  [["support", Mail], ["ai", BrainCircuit], ["telemetry", Activity], ["users", Users], ["logs", FileText]],
  [["development", Monitor], ["workplaces", Laptop]],
];

export function useAdminSection() {
  const path = usePathname().replace(/\/$/, "");
  const params = useSearchParams();
  return adminSection(path, params.get("tab"));
}

export default function AdminShell({ children }) {
  const { user, sessionChecked, loading, logout, reload } = useAuth();
  const { t } = useTranslation();
  const copy = t.adminShell;
  const router = useRouter();
  const section = useAdminSection();
  const search = useSearchParams();
  const next = section === "quality" ? qualityTarget(search) : adminRoutes[section];
  const [open, setOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [error, setError] = useState(false);
  const [obscured, setObscured] = useState(false);
  const [denied, setDenied] = useState(false);

  useEffect(() => {
    if (sessionChecked && !loading && !user) {
      router.replace("/login?next=" + encodeURIComponent(next));
    }
  }, [sessionChecked, loading, user, router, next]);

  useEffect(() => {
    const deny = () => setDenied(true);
    window.addEventListener("admin-access-denied", deny);
    let revision = 0;
    const hide = () => {
      revision++;
      setObscured(true);
    };
    const recheck = async () => {
      if (document.visibilityState !== "visible") return hide();
      const request = ++revision;
      setObscured(true);
      await reload();
      if (revision === request) setObscured(false);
    };
    const restore = (event) => {
      if (event.persisted) void recheck();
    };
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", restore);
    document.addEventListener("visibilitychange", recheck);
    return () => {
      revision++;
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("admin-access-denied", deny);
      window.removeEventListener("pageshow", restore);
      document.removeEventListener("visibilitychange", recheck);
    };
  }, [reload]);

  useEffect(() => { setOpen(false); }, [section]);

  // A local account hint must never mount a page or start its requests.
  if (!sessionChecked || loading || !user) return <div role="status" className={styles.state}>{copy.check}</div>;
  if (denied || user.role !== "admin") return (
    <main className={styles.state}>
      <h1>{copy.denied}</h1>
      <a href="/asset">{copy.back}</a>
    </main>
  );

  async function signOut() {
    setSigningOut(true);
    try {
      const result = await logout();
      if (!result?.success) setError(true);
      else window.location.replace("/login");
    } catch {
      setError(true);
    } finally {
      setSigningOut(false);
    }
  }

  return <>
    {obscured && <div role="status" className={styles.state}>{copy.check}</div>}
    <div className={styles.shell} key={user.id} hidden={obscured}>
      <aside className={styles.side} onKeyDown={(event) => {
        if (event.key === "Escape" && open) {
          setOpen(false);
          document.getElementById("admin-menu-toggle")?.focus();
        }
      }}>
        <div className={styles.brandRow}>
          <Link prefetch={false} href="/admin" className={styles.brand} onClick={() => setOpen(false)}>
            <BrandMark className={styles.mark} />
            <span><strong>{BRANDING.APP_NAME}</strong><small>{copy.title}</small></span>
          </Link>
          <button id="admin-menu-toggle" className={styles.toggle} type="button" aria-expanded={open}
            aria-controls="admin-menu" aria-label={copy.menu} onClick={() => setOpen(!open)}>
            {open ? <X /> : <Menu />}
          </button>
        </div>
        <div id="admin-menu" className={styles.menu} data-open={open}>
          <nav aria-label={copy.title}>
            {groups.map((group, i) => <div key={group[0][0]} className={styles.group}>
              {i > 0 && <p>{i === 1 ? copy.management : copy.future}</p>}
              {group.map(([name, Icon]) => (
                <Link key={name} prefetch={false} href={adminRoutes[name]} onClick={() => setOpen(false)}
                  aria-current={section === name || (name === "quality" && section === "selfAssessment") ? "page" : undefined}>
                  <Icon size={20} aria-hidden="true" />{copy[name]}
                </Link>
              ))}
            </div>)}
          </nav>
          <a className={styles.back} href="/asset"><ArrowLeft size={18} />{copy.back}</a>
        </div>
      </aside>
      <div className={styles.content}>
        <header className={styles.header}>
          <nav aria-label={copy.trail}>
            <Link href="/admin" prefetch={false}>{copy.title}</Link>
            <ChevronRight size={16} aria-hidden="true" />
            {section === "quality" && <><Link href="/admin/ai" prefetch={false}>{copy.ai}</Link><ChevronRight size={16} aria-hidden="true" /></>}
            {section === "selfAssessment" && <><Link href={adminRoutes.quality} prefetch={false}>{copy.quality}</Link><ChevronRight size={16} aria-hidden="true" /></>}
            <span>{copy[section]}</span>
          </nav>
          <button type="button" disabled={signingOut} onClick={signOut} aria-label={copy.logout} title={copy.logout}>
            <LogOut size={17} aria-hidden="true" /><span>{copy.logout}</span>
          </button>
        </header>
        {error && <p role="alert" className="p-3 text-red-700">{copy.logoutFailed}</p>}
        <main className={styles.main}>{children}</main>
      </div>
    </div>
  </>;
}
