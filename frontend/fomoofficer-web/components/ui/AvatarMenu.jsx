"use client";

import { useState, useRef, useEffect, useId } from "react";
import Link from "next/link";
import { useAuth } from "@/components/auth/AuthProvider";
import { useModal } from "@/components/modal/ModalProvider";
import { getDictionary, useTranslation } from "@/app/providers/I18nProvider";
import { getLocaleLabel } from "@/lib/i18n";

import { ShieldCheck, User, LogOut, Loader2, Moon, Sun, Languages, ChevronDown } from "lucide-react";
import NotificationToggle from "@/components/NotificationToggle";

export default function AvatarMenu() {
  const { t, locale, setLocale, supportedLocales } = useTranslation();
  const [showDropdown, setShowDropdown] = useState(false);
  const [loadingLogout, setLoadingLogout] = useState(false);
  const dropdownRef = useRef(null);
  const triggerRef = useRef(null);
  const dropdownId = useId();

  const { logout, user } = useAuth();
  const { showSnackbar } = useModal();
  
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    const savedTheme = localStorage.getItem('theme');
    const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    if (savedTheme === 'dark' || (!savedTheme && systemPrefersDark)) {
      document.documentElement.classList.add('dark');
      setIsDark(true);
    }
  }, []);

  const menuText = t?.ui?.avatarMenu || {};
  const firstName = user?.first_name?.trim();
  const initial = (firstName?.charAt(0) || user?.email?.charAt(0) || "A").toUpperCase();

  function toggleTheme() {
    const newTheme = isDark ? 'light' : 'dark';
    localStorage.setItem('theme', newTheme);

    if (newTheme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
    setIsDark(!isDark);
    
    const themeLabel = newTheme === "dark" ? menuText.themeDark : menuText.themeLight;
    showSnackbar(`${menuText.themeChanged} ${themeLabel}`, "success");
  }

  function selectLanguage(newLocale) {
    setLocale(newLocale);
    const translatedText = getDictionary(newLocale)?.ui?.avatarMenu;
    showSnackbar(`${translatedText?.languageChanged} ${getLocaleLabel(newLocale)}`, "success");
  }

  /* Close on click outside */
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    if (!showDropdown) return;
    const handleEscape = (event) => {
      if (event.key === "Escape" && dropdownRef.current?.contains(document.activeElement)) {
        event.stopPropagation();
        setShowDropdown(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener("keydown", handleEscape);
    return () => document.removeEventListener("keydown", handleEscape);
  }, [showDropdown]);

  /* LOGOUT WITH LOADER */
  const handleLogout = async () => {
    setLoadingLogout(true);
    setShowDropdown(false);
    try {
      const result = await logout();
      if (!result?.success) {
        showSnackbar(menuText.logoutFailed, "danger");
        return;
      }
      showSnackbar(menuText.loggedOut, "success");
      window.location.replace("/login");
    } finally {
      setLoadingLogout(false);
    }
  };

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setShowDropdown((open) => !open)}
        aria-label={menuText.openMenu}
        aria-expanded={showDropdown}
        aria-controls={showDropdown ? dropdownId : undefined}
        className="
          inline-flex h-11 min-w-11 items-center gap-2 rounded-xl
          border border-[#d9e2ef] bg-workspace-frame px-2.5
          text-sm font-semibold text-slate-950 transition-colors
          hover:border-[#ccd9ee] hover:bg-[#f0f4fc] aria-expanded:bg-[#edf2ff]
          focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600
          dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100
          dark:hover:bg-slate-800 dark:aria-expanded:bg-slate-800
        "
      >
        <span aria-hidden="true" className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#e8efff] text-[13px] font-bold text-[#264ba0] dark:bg-blue-950 dark:text-blue-200">
          {initial}
        </span>
        {firstName && <span className="hidden max-w-28 truncate lg:inline">{firstName}</span>}
        <ChevronDown aria-hidden="true" size={14} className={`shrink-0 text-slate-500 transition-transform dark:text-slate-400 ${showDropdown ? "rotate-180" : ""}`} />
      </button>

      {/* DROPDOWN (ALIVE STYLE) */}
      {showDropdown && (
        <div
          id={dropdownId}
          className="
            absolute right-0 mt-4 w-64
            bg-card dark:bg-[#0f172a]
            border-2 border-slate-100 dark:border-slate-800
            rounded-[1.5rem]
            shadow-2xl shadow-blue-900/10
            py-2 z-50 animate-fade-slide
            overflow-hidden
            transition-colors
          "
        >
          <ul className="text-sm text-foreground dark:text-slate-200">
            {/* User info (Industrial Header) */}
            {user && (
              <li className="px-5 py-4 bg-[var(--color-border-subtle)] dark:bg-slate-900/50 border-b border-slate-100 dark:border-slate-800">
                <p className="text-[10px] font-black text-blue-600 dark:text-blue-500 uppercase tracking-widest mb-1">{menuText.identifiedAs}</p>
                <p className="text-sm font-black text-foreground dark:text-slate-100 tracking-tight">
                  {user.first_name
                    ? `${user.first_name} ${user.last_name || ""}`
                    : user.email}
                </p>
                <div className="flex items-center gap-2 mt-2">
                   <span className="px-2 py-0.5 rounded-md bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300 text-[9px] font-black uppercase tracking-tighter border border-blue-200 dark:border-blue-800">
                     {menuText.role}: {user.role || 'PRO'}
                   </span>
                </div>
              </li>
            )}

            {user?.role === "admin" && (
              <DropdownItem href="/admin" icon={<ShieldCheck size={16} />}>
                {t.adminShell.title}
              </DropdownItem>
            )}
            <DropdownItem href="/profile" icon={<User size={16} />}>
              {menuText.profile}
            </DropdownItem>

            <div className="h-px bg-[var(--color-border-subtle)] dark:bg-slate-800 my-1 mx-4" />

            <li className="px-4 py-2.5 mx-2 my-1 rounded-lg">
              <div className="flex items-center gap-3 mb-2">
                <span className="text-secondary dark:text-slate-500"><Languages size={16} /></span>
                <div className="flex flex-col items-start leading-none">
                  <span className="text-[10px] font-black uppercase tracking-widest opacity-40 mb-1">{t.common.language}</span>
                  <span className="font-bold text-[13px]">
                    {menuText.chooseLanguage}
                  </span>
                </div>
              </div>
              <div className="grid grid-cols-1 gap-2">
                {supportedLocales.map((supportedLocale) => {
                  const isActive = locale === supportedLocale;
                  return (
                    <button
                      key={supportedLocale}
                      type="button"
                      onClick={() => selectLanguage(supportedLocale)}
                      className={`w-full rounded-lg border px-3 py-2 text-left text-[13px] font-semibold transition-all ${
                        isActive
                          ? "border-blue-300 bg-blue-50 text-blue-700 dark:border-blue-800 dark:bg-blue-950/40 dark:text-blue-300"
                          : "border-slate-200 text-dim hover:bg-slate-50 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-900"
                      }`}
                    >
                      {getLocaleLabel(supportedLocale)}
                    </button>
                  );
                })}
              </div>
            </li>

            {/* THEME TOGGLE (V2 ALIVE STYLE) */}
            <DropdownButton 
              icon={isDark ? <Sun size={16} /> : <Moon size={16} />}
              onClick={toggleTheme}
            >
              {isDark ? menuText.lightMode : menuText.darkMode}
            </DropdownButton>

            <div className="h-px bg-[var(--color-border-subtle)] dark:bg-slate-800 my-1 mx-4" />

            {/* PUSH NOTIFICATIONS TOGGLE (Integrated) */}
            <li className="px-2 py-1">
              <NotificationToggle variant="menuItem" />
            </li>

            <div className="h-px bg-[var(--color-border-subtle)] dark:bg-slate-800 my-1 mx-4" />

            {/* LOGOUT */}
            <DropdownButton
              icon={
                loadingLogout ? (
                  <Loader2 className="w-4 h-4 animate-spin text-rose-500" />
                ) : (
                  <LogOut size={16} />
                )
              }
              danger
              onClick={loadingLogout ? undefined : handleLogout}
            >
              {loadingLogout ? menuText.signingOut : menuText.signOut}
            </DropdownButton>
          </ul>
        </div>
      )}
    </div>
  );
}

/* LINKS */
function DropdownItem({ href, icon, children }) {
  return (
    <li>
      <Link
        href={href}
        className="
          flex items-center gap-3 px-4 py-2.5
          hover:bg-slate-50 dark:hover:bg-slate-900
          rounded-lg transition-all
          mx-2 my-1
        "
      >
        <span className="text-secondary dark:text-slate-500">{icon}</span>
        <span className="font-semibold text-[13px]">{children}</span>
      </Link>
    </li>
  );
}

/* BUTTONS */
function DropdownButton({ icon, children, danger = false, onClick }) {
  return (
    <li>
      <button
        onClick={onClick}
        className={`
          w-full text-left flex items-center gap-3 px-4 py-2.5
          rounded-lg transition-all
          mx-2 my-1
          hover:bg-slate-50 dark:hover:bg-slate-900
          ${
            danger
              ? "text-rose-600 dark:text-rose-400 font-bold"
              : "text-dim dark:text-slate-300 font-semibold"
          }
        `}
      >
        <span
          className={`${
            danger ? "text-rose-500 dark:text-rose-400 outline-rose-500" : "text-secondary dark:text-slate-500"
          }`}
        >
          {icon}
        </span>
        <span className="text-[13px]">{children}</span>
      </button>
    </li>
  );
}
