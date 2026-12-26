"use client";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { useTranslation } from "@/app/providers/I18nProvider";
import { fetchAuth } from "@/lib/api/auth";
import copies from "@/lib/brokerAccountsCopy.json";

/** No implicit first-account selection; every option is tied to a credential epoch. */
export default function BrokerAccountPicker({ connectionId, credentialVersion, onChange, onValidityChange, locked = false, refreshKey = 0 }) {
  const { user } = useAuth(); const owner = user?.id;
  const { locale } = useTranslation(); const copy = copies[locale?.slice(0,2)] || copies.en;
  const identity = useRef(null);
  if (identity.current?.owner !== owner || identity.current?.refreshKey !== refreshKey) identity.current = {owner, refreshKey};
  const token = identity.current;
  const [snapshot, setSnapshot] = useState(null);
  const callbacks = useRef({onValidityChange}); callbacks.current = {onValidityChange};
  useEffect(() => {
    let retired = false; const controller = new AbortController();
    const current = () => !retired && identity.current === token;
    if (owner) fetchAuth("/api/exchange/connections", {forceFresh:true, signal:controller.signal})
      .then(data => { if (current()) setSnapshot({token, accounts:(data?.accounts || []).filter(account => account.status === "active" && Number.isSafeInteger(account.broker_credential_version))}); })
      .catch(() => { if (current()) setSnapshot({token,accounts:[]}); });
    return () => { retired = true; controller.abort(); };
  }, [owner, token]);
  const accounts = snapshot?.token === token ? snapshot.accounts : [];
  const selected = accounts.find(account => account.broker_connection_id === connectionId && account.broker_credential_version === credentialVersion);
  useEffect(() => { callbacks.current.onValidityChange?.(Boolean(selected)); }, [selected]);
  const value = selected ? `${connectionId}:${credentialVersion}` : "";
  return <label className="block text-sm font-semibold">
    {copy.account}{locked ? ` · ${copy.locked}` : ""}
    <select value={value} disabled={locked} onChange={event => {
      const account = accounts.find(item => `${item.broker_connection_id}:${item.broker_credential_version}` === event.target.value);
      onChange?.(account ? {broker_connection_id:account.broker_connection_id,broker_credential_version:account.broker_credential_version} : {broker_connection_id:null,broker_credential_version:null});
    }} className="mt-2 block w-full rounded-xl border border-slate-300 bg-card p-3 disabled:opacity-70 dark:border-slate-700">
      <option value="">{connectionId ? copy.unavailable : copy.choose}</option>
      {accounts.map(account => <option key={`${account.broker_connection_id}:${account.broker_credential_version}`} value={`${account.broker_connection_id}:${account.broker_credential_version}`}>{account.display_label} · {account.broker_region.toUpperCase()}</option>)}
    </select>
  </label>;
}
