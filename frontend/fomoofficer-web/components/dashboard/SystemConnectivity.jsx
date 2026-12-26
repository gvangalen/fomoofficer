"use client";

import { useEffect, useRef, useState } from "react";
import { Link as LinkIcon, RefreshCcw } from "lucide-react";
import ExchangeSettingsForm from "@/components/bot/ExchangeSettingsForm";
import { useModal } from "@/components/modal/ModalProvider";
import Drawer from "@/components/ui/Drawer";
import { useTranslation } from "@/app/providers/I18nProvider";
import { formatCurrency } from "@/lib/i18n";
import { useAuth } from "@/components/auth/AuthProvider";
import brokerAccountCopies from "@/lib/brokerAccountsCopy.json";
import { fetchAuth } from "@/lib/api/auth";

function exchangeErrorMessage(error, fallback) {
  try {
    const detail = JSON.parse(error?.body || "{}").detail;
    if (typeof detail === "string" && detail.trim()) return detail;
  } catch {}
  return error?.message || fallback;
}

export default function SystemConnectivity({ variant = "default", onConnectionChanged, onConnectionStatusChange }) {
  const { user } = useAuth();
  const ownerId = user?.id;
  const ownerRef = useRef(ownerId);
  ownerRef.current = ownerId;
  const requestId = useRef(0);
  const [snapshotOwner, setSnapshotOwner] = useState(null);
  const inline = variant === "inline";
  const { showSnackbar } = useModal();
  const { t, locale } = useTranslation();
  const [exchanges, setExchanges] = useState([]);
  const [connections, setConnections] = useState([]);
  const [statusError, setStatusError] = useState(false);
  const [loading, setLoading] = useState(true);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [disconnecting, setDisconnecting] = useState("");
  const exchangeFormRef = useRef(null);
  const copy = t?.dashboard?.systemConnectivity || {};
  const accountCopy = brokerAccountCopies[locale?.slice(0, 2)] || brokerAccountCopies.en;

  const fetchExchanges = async () => {
    const owner = ownerId, request = ++requestId.current;
    const current = () => owner && ownerRef.current === owner && requestId.current === request;
    if (!owner) return;
    try {
      setStatusError(false);
      const statusData = await fetchAuth("/api/exchange/status", { forceFresh: true });
      if (!current()) return;
      setSnapshotOwner(owner);
      const nextConnections = Array.isArray(statusData) ? statusData.filter(account => account.status !== "disabled") : [];
      setConnections(nextConnections);
      onConnectionStatusChange?.(nextConnections.some(account => account.is_connected));
      if (variant === "default") {
        try {
          const balances = await fetchAuth("/api/exchange/balances", { forceFresh: true });
          if (!current()) return;
          setExchanges(Array.isArray(balances) ? balances : []);
        } catch {
          if (current()) setExchanges([]);
        }
      }
    } catch (err) {
      if (!current()) return;
      setStatusError(true);
      onConnectionStatusChange?.(false);
      setConnections([]); setExchanges([]); setSnapshotOwner(owner);
    } finally {
      if (current()) setLoading(false);
    }
  };

  useEffect(() => {
    setConnections([]); setExchanges([]); setSnapshotOwner(null); setIsDrawerOpen(false);
    setDisconnecting(""); setLoading(true);
    void fetchExchanges();
    return () => { requestId.current += 1; };
  }, [ownerId]);

  const handleSave = async (payload) => {
    const owner = ownerId;
    if (!owner || ownerRef.current !== owner) throw new Error(copy.saveError);
    await fetchAuth("/api/exchange/connections", {
      method: "POST",
      body: JSON.stringify(payload),
    }).catch((error) => { throw new Error(exchangeErrorMessage(error, copy.saveError)); });
    if (ownerRef.current !== owner) return;
    await fetchExchanges();
    if (ownerRef.current === owner) onConnectionChanged?.();
  };

  const closeDrawer = () => {
    if (exchangeFormRef.current?.isSubmitting?.()) return;
    setIsDrawerOpen(false);
  };

  const disconnectExchange = async (account) => {
    const owner = ownerId;
    if (!owner || ownerRef.current !== owner || snapshotOwner !== owner || !Number.isSafeInteger(account.broker_connection_id)) return;
    const exchangeName = account.display_label || account.exchange;
    setDisconnecting(account.broker_connection_id);
    try {
      await fetchAuth(`/api/exchange/connections/${account.broker_connection_id}`, {
        method: "DELETE",
      });
      if (ownerRef.current !== owner) return;
      await fetchExchanges();
      if (ownerRef.current !== owner) return;
      onConnectionChanged?.();
      showSnackbar(copy.disconnected?.replace("{exchange}", exchangeName) || copy.statusDisconnected, "success");
    } catch (error) {
      if (ownerRef.current !== owner) return;
      showSnackbar(exchangeErrorMessage(error, copy.disconnectError), "error");
    } finally {
      if (ownerRef.current === owner) setDisconnecting("");
    }
  };

  const handleOpenSettings = () => {
    setIsDrawerOpen(true);
  };

  const visibleConnections = snapshotOwner === ownerId ? connections : [];
  const visibleBalances = snapshotOwner === ownerId ? exchanges : [];
  const isConnected = visibleConnections.some(account => account.is_connected);
  const settingsContent = (
    <>
      {visibleConnections.length > 0 && <div className="mb-5 space-y-2">
        <p className="text-xs font-bold text-slate-600 dark:text-slate-300">{copy.connectedExchanges}</p>
        {visibleConnections.map((connection) => <div key={connection.broker_connection_id} className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 p-3 dark:border-slate-700">
          <span className="text-sm font-bold text-slate-900 dark:text-white">{connection.display_label || connection.exchange} · {connection.broker_region}</span>
          <button type="button" aria-label={`${accountCopy.disconnect} · ${connection.display_label || connection.exchange}`} disabled={Boolean(disconnecting)} onClick={() => disconnectExchange(connection)} className="text-xs font-bold text-red-700 disabled:opacity-50 dark:text-red-300">
            {disconnecting === connection.broker_connection_id ? accountCopy.disconnecting : accountCopy.disconnect}
          </button>
        </div>)}
      </div>}
      <ExchangeSettingsForm
        key={ownerId || "signed-out"}
        ref={exchangeFormRef}
        onSave={handleSave}
        onCancel={closeDrawer}
        onSaved={(status) => {
          if (ownerRef.current !== ownerId) return;
          showSnackbar(status?.message || copy.statusConnected, "success");
          setIsDrawerOpen(false);
        }}
      />
    </>
  );

  return (
    <div className={variant === "bot" || inline ? "flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900" : "flex items-center gap-6"}>
      {(variant === "bot" || inline) && (
        <div>
          <div className="text-[10px] font-black uppercase tracking-widest text-blue-700">{t?.botPage?.focus?.exchangeTitle}</div>
          <div className="mt-1 text-sm font-bold text-slate-900 dark:text-white">
            {statusError ? t?.botPage?.focus?.exchangeUnknown : isConnected ? visibleConnections.filter(account => account.is_connected).map((connection) => connection.display_label || connection.exchange).join(", ") : t?.botPage?.focus?.exchangeMissing}
          </div>
          <p className="mt-1 text-xs text-slate-500">{t?.botPage?.focus?.exchangeDescription}</p>
        </div>
      )}
      <button
        type="button"
        onClick={handleOpenSettings}
        className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border text-[11px] font-black uppercase tracking-widest transition-all shadow-sm active:scale-95 ${
          isConnected 
          ? 'bg-emerald-50 border-emerald-100 text-emerald-600 hover:bg-emerald-100 hover:shadow-emerald-600/5' 
          : 'bg-blue-50 border-blue-100 text-blue-600 hover:bg-blue-100 hover:shadow-blue-600/5'
        }`}
        >
        <LinkIcon size={14} />
        {isConnected ? copy.manageButton : copy.connectButton}
      </button>

      {variant === "default" && <div className="flex items-center gap-3">
        {visibleBalances.map((ex, idx) => (
          <div key={idx} className="hidden md:flex items-center gap-2 px-3 py-1.5 bg-slate-50 dark:bg-slate-900 border border-slate-100 dark:border-slate-800 rounded-lg">
             <span className="text-[9px] font-black text-slate-400 uppercase">{ex.exchange}</span>
             <span className="text-[11px] font-black text-slate-900 dark:text-white">
               {ex.total_eur == null
                 ? copy.valueUnavailable
                 : formatCurrency(Number(ex.total_eur), locale, "EUR", { maximumFractionDigits: 0 })}
             </span>
          </div>
        ))}
        
        {isConnected && (
          <button 
            type="button"
            onClick={fetchExchanges}
            disabled={loading}
            className={`p-2 rounded-lg bg-slate-100 dark:bg-slate-900 text-secondary hover:text-blue-600 transition-all ${loading ? 'animate-spin' : ''}`}
          >
            <RefreshCcw size={14} />
          </button>
        )}
      </div>}

      {inline && isDrawerOpen ? (
        <section className="w-full rounded-2xl border border-blue-100 bg-white p-4 dark:border-blue-900 dark:bg-slate-950" role="region" aria-label={copy.manageTitle}>
          {settingsContent}
        </section>
      ) : null}

      {!inline && <Drawer
        isOpen={isDrawerOpen}
        onClose={closeDrawer}
        isCloseBlocked={() => Boolean(exchangeFormRef.current?.isSubmitting?.())}
        title={copy.manageTitle}
        subtitle={isConnected ? copy.statusConnected : copy.statusDisconnected}
        description={isConnected ? copy.contextConnected : copy.contextDisconnected}
        width="max-w-2xl"
      >{settingsContent}</Drawer>}
    </div>
  );
}
