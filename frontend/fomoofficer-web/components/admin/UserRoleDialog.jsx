"use client";

import { useRef, useState } from "react";
import OverlayShell from "@/components/ui/OverlayShell";
import { changeAdminUserRole } from "@/lib/api/admin";

export default function UserRoleDialog({ target, actorId, copy, onClose, onFinish }) {
  const [role, setRole] = useState(target.role);
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const sent = useRef(false);
  const eligible = target.is_active === true && target.email_verified === true;
  const changed = role !== target.role;
  const valid = changed && (role === "user" || eligible) && email === target.email
    && Number.isSafeInteger(actorId) && actorId > 0 && target.id !== actorId;

  async function submit(event) {
    event.preventDefault();
    if (!valid || sent.current) return;
    sent.current = true;
    setBusy(true);
    try {
      await changeAdminUserRole(target, actorId, role, email);
    } catch (err) {
      let code;
      try { code = JSON.parse(err.body)?.detail?.code; } catch { /* No trusted receipt. */ }
      setError(code === "ROLE_SIGN_IN_AGAIN" ? copy.again : copy.failed);
      setBusy(false);
      return;
    }
    onFinish(true);
  }

  return (
    <OverlayShell isOpen labelledBy="role-title" isCloseBlocked={busy}
      onClose={error ? () => onFinish(false) : onClose}
      rootClassName="z-50" backdropClassName="bg-slate-900/40"
      positionClassName="relative flex min-h-full items-center justify-center p-4"
      panelClassName="max-h-[90dvh] w-full max-w-md overflow-y-auto rounded-3xl bg-white p-6 text-slate-900 shadow-xl">
      <form onSubmit={submit} className="space-y-4">
        <h2 id="role-title" className="text-xl font-bold">{copy.edit}</h2>
        <div>
          <p className="break-all font-semibold">{target.email}</p>
          <p className="text-sm text-slate-700">{copy.current}: {copy[target.role]}</p>
          <p className="text-sm text-slate-700">{target.email_verified === true ? copy.verified : copy.unverified}</p>
        </div>
        <label className="block text-sm font-medium">{copy.newRole}
          <select value={role} disabled={busy || !!error} className="mt-1 w-full rounded-xl border border-slate-300 p-3"
            onChange={(e) => { setRole(e.target.value); setEmail(""); }}>
            <option value="user">{copy.user}</option>
            <option value="admin" disabled={!eligible && target.role !== "admin"}>{copy.admin}</option>
          </select>
        </label>
        {!eligible && target.role === "user" && <p className="text-sm text-slate-700">{copy.ineligible}</p>}
        {changed && <div className="space-y-3">
          <div className="rounded-xl bg-amber-50 p-4 text-sm text-amber-950">
            <p className="font-semibold">{role === "admin" ? copy.grant : copy.revoke}</p>
            <p className="mt-1">{copy.signIn}</p>
          </div>
          <label className="block text-sm font-medium">{copy.confirm}
            <input type="text" inputMode="email" autoComplete="off" autoCapitalize="none" spellCheck={false}
              required disabled={busy || !!error} value={email} onChange={(e) => setEmail(e.target.value)}
              className="mt-2 block w-full rounded-xl border border-slate-300 p-3" />
          </label>
        </div>}
        {error && <p role="alert" className="text-sm font-semibold text-rose-700">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2">
          <button type="button" disabled={busy} onClick={error ? () => onFinish(false) : onClose}
            className="rounded-xl border px-4 py-3 text-sm font-semibold">{copy.cancel}</button>
          {changed && <button type="submit" disabled={!valid || busy || !!error}
            className="rounded-xl bg-slate-900 px-4 py-3 text-sm font-bold text-white disabled:opacity-40">
            {busy ? copy.busy : role === "admin" ? copy.promote : copy.demote}
          </button>}
        </div>
      </form>
    </OverlayShell>
  );
}
