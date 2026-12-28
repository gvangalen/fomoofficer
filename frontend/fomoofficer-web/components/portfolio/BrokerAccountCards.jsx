"use client";
import { useState, useRef, useEffect } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { fetchAuth } from "@/lib/api/auth";
import { formatCurrency, formatNumber, formatDateTime } from "@/lib/i18n";
import BrokerAccountResult from "./BrokerAccountResult";
import copies from "@/lib/brokerAccountsCopy.json";

function AccountHistory({account,ownerId,locale,copy}) {
  const [open,setOpen]=useState(false),[snapshot,setSnapshot]=useState(null);
  const identity=useRef(null);const id=account.broker_connection_id, version=account.broker_credential_version;
  if(identity.current?.ownerId!==ownerId||identity.current?.id!==id||identity.current?.version!==version)identity.current={ownerId,id,version};
  const token=identity.current;
  useEffect(()=>{
    if(!open||!ownerId||!version)return;
    let retired=false;const controller=new AbortController();
    fetchAuth(`/api/exchange/connections/${id}/history?credential_version=${version}`,{forceFresh:true,signal:controller.signal})
      .then(data=>{if(!retired&&identity.current===token)setSnapshot({token,data});})
      .catch(()=>{if(!retired&&identity.current===token)setSnapshot({token,data:null});});
    return()=>{retired=true;controller.abort();};
  },[open,ownerId,id,version,token]);
  const points=snapshot?.token===token?snapshot.data?.points||[]:[];
  return <details onToggle={event=>setOpen(event.currentTarget.open)} className="mt-4 text-sm">
    <summary className="cursor-pointer text-slate-500">{copy.history}</summary>
    {points.length?<div className="mt-3 max-h-48 overflow-auto"><table className="w-full text-xs"><tbody>{points.map(point=><tr key={point.ts}><td className="py-1">{formatDateTime(new Date(point.ts),locale,{dateStyle:"short",timeStyle:"short"})}</td><td className="text-right">{formatCurrency(point.equity_eur,locale,"EUR")}</td></tr>)}</tbody></table></div>:<p className="mt-2 text-slate-500">{copy.emptyHistory}</p>}
  </details>;
}

export default function BrokerAccountCards({accounts,ownerId,locale,labels}) {
  const {user}=useAuth();if(!ownerId||user?.id!==ownerId)return null;
  const copy=copies[locale?.slice(0,2)]||copies.en;
  const money=value=>typeof value==="number"&&Number.isFinite(value)?formatCurrency(value,locale,"EUR"):"—";
  return <div className="space-y-4">{accounts.map(account=><section key={`${account.broker_connection_id}:${account.broker_credential_version}`} className="rounded-2xl border border-slate-200 p-5 dark:border-slate-800">
    <div className="flex flex-wrap items-center justify-between gap-2"><h2 className="font-semibold">{account.display_label} · {account.broker_region.toUpperCase()}</h2><span className={`text-xs ${account.status==="complete"?"text-emerald-700":"text-amber-700"}`}>{account.status==="complete"?copy.complete:copy.partial}</span></div>
    <div className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-4">{[[labels.totalValue,account.equity_eur],[labels.brokerCash,account.cash_eur],[labels.positions,account.position_value_eur]].map(([label,value])=><div key={label}><div className="text-xs text-slate-500">{label}</div><div className="mt-1 text-lg font-bold tabular-nums">{money(value)}</div></div>)}
      <BrokerAccountResult ownerId={ownerId} locale={locale} connectionId={account.broker_connection_id} credentialVersion={account.broker_credential_version}/>
    </div>
    {account.holdings?.length?<div className="mt-4 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="text-xs text-slate-500"><th className="py-2">{labels.asset}</th><th>{labels.quantity}</th><th className="text-right">{labels.value}</th></tr></thead><tbody>{account.holdings.map(holding=><tr key={holding.asset} className="border-t border-slate-100 dark:border-slate-800"><th className="py-3">{holding.asset}</th><td className="tabular-nums">{formatNumber(holding.quantity,locale,{maximumFractionDigits:8})}</td><td className="text-right tabular-nums">{money(holding.value_eur)}</td></tr>)}</tbody></table></div>:null}
    <AccountHistory account={account} ownerId={ownerId} locale={locale} copy={copy}/>
  </section>)}</div>;
}
