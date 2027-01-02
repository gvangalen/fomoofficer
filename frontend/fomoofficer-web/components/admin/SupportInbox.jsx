"use client";

import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, CheckCheck, Inbox, LockKeyhole, Mail, RefreshCw, Save, Send, Sparkles } from 'lucide-react';
import { useAuth } from '@/components/auth/AuthProvider';
import { useTranslation } from '@/app/providers/I18nProvider';
import { supportApi } from '@/lib/api/support';
import { supportActions, supportPlainText, validSupportDraft, confirmSupportDiscard } from '@/lib/supportInbox.mjs';
import styles from './SupportInbox.module.css';

export default function SupportInbox() {
  const { user } = useAuth();
  const { t, locale } = useTranslation();
  const c = t.adminSupport;
  const [inbox, setInbox] = useState(null);
  const [readOnly, setReadOnly] = useState(false);
  const [accountMail, setAccountMail] = useState(null);
  const [opened, setOpened] = useState(null);
  const opening = useRef(null);
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState(null);
  const [draft, setDraft] = useState('');
  const [edited, setEdited] = useState(false);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [syncSummary, setSyncSummary] = useState(null);
  const [uncertainId, setUncertainId] = useState(null);
  const [paused, setPaused] = useState(false);
  const [approvalBlocked, setApprovalBlocked] = useState(false);
  const scope = useRef({ epoch: 0, controller: null, busy: false });

  const clearPrivate = useCallback(() => {
    scope.current.epoch++; scope.current.controller?.abort(); scope.current.busy = false;
    setReadOnly(false); setAccountMail(null); setOpened(null); opening.current = null;
    setInbox(null); setDetail(null); setDraft(''); setEdited(false); setOffset(0);
    setBusy(''); setError(''); setNotice(''); setSyncSummary(null); setUncertainId(null); setApprovalBlocked(false); setPaused(true);
  }, []);
  const canDiscard = () => !scope.current.busy && document.visibilityState !== 'hidden'
    && confirmSupportDiscard(edited, (message) => window.confirm(message), c.discardConfirm);
  const backToInbox = () => {
    if (!canDiscard()) return;
    setDetail(null); setDraft(''); setEdited(false);
  };
  const begin = () => {
    if (scope.current.busy || document.visibilityState === 'hidden') return null;
    scope.current.controller?.abort();
    const controller = new AbortController();
    scope.current.controller = controller; scope.current.busy = true;
    return { controller, epoch: scope.current.epoch };
  };
  const current = (op) => op.epoch === scope.current.epoch && !op.controller.signal.aborted;
  const finish = (op) => { if (current(op)) { scope.current.busy = false; setBusy(''); } };
  const errorKind = (err) => {
    let code; try { const body = JSON.parse(err?.body ?? '{}'); code = body?.detail?.code ?? body?.code; } catch {}
    if (err?.status === 404 && code === 'SUPPORT_OWNER_REQUIRED') {
      clearPrivate();
      return 'restricted';
    }
    return err?.status === 409 && code === 'SUPPORT_SIGN_IN_AGAIN' ? 'signInAgain' : err?.status === 403 ? 'restricted' : err?.status === 503 ? 'unavailable' : err?.status === 404 ? 'notFound' : err?.status === 409 ? 'conflict' : 'failed';
  };
  const acceptDetail = (item) => { setDetail(item); setDraft(item.draft ?? ''); setEdited(false); };

  async function loadInbox(next = 0) {
    if (!canDiscard()) return;
    return readInbox(next);
  }
  async function readInbox(next, collect = false) {
    const op = begin(); if (!op) return;
    setBusy('inbox'); setError(''); setNotice(''); setSyncSummary(null); setDetail(null); setDraft(''); setEdited(false);
    try {
      let value = await supportApi.inbox(next, op.controller.signal);
      if (current(op) && collect && value.mailbox_ready) {
        setBusy('sync');
        try {
          const summary = await supportApi.sync(op.controller.signal);
          if (!current(op)) return;
          setSyncSummary(summary);
          if (summary.imported) value = await supportApi.inbox(0, op.controller.signal);
        } catch (err) {
          if (!current(op)) return;
          const kind = errorKind(err);
          if (kind === 'restricted') { clearPrivate(); setError(kind); return; }
          if (current(op)) setError(kind);
        }
      }
      if (current(op)) { setInbox(value); setOffset(next); setPaused(false); }
    } catch (err) { if (current(op)) { setInbox(null); setError(errorKind(err)); } }
    finally { finish(op); }
  }
  useEffect(() => {
    clearPrivate();
    // The verified admin shell owns authentication. No local account hints mount this page.
    if (user?.role === 'admin' && document.visibilityState !== 'hidden') void readInbox(0, true);
    return clearPrivate;
    // Account boundary deliberately resets every private state and aborts old responses.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id, user?.role, clearPrivate]);
  useEffect(() => {
    const visibility = () => { if (document.visibilityState !== 'visible') clearPrivate(); };
    window.addEventListener('tradamind:auth-scope-changed', clearPrivate);
    window.addEventListener('admin-access-denied', clearPrivate);
    window.addEventListener('pagehide', clearPrivate);
    document.addEventListener('visibilitychange', visibility);
    return () => {
      window.removeEventListener('tradamind:auth-scope-changed', clearPrivate);
      window.removeEventListener('admin-access-denied', clearPrivate);
      window.removeEventListener('pagehide', clearPrivate);
      document.removeEventListener('visibilitychange', visibility);
    };
  }, [clearPrivate]);

  async function openMessage(item) {
    if (!canDiscard()) return;
    const op = begin(); if (!op) return;
    setBusy('detail'); setError(''); setNotice(''); setSyncSummary(null); setDetail(null); setDraft(''); setEdited(false);
    try { const value = await supportApi.detail(item.id, op.controller.signal); if (current(op)) acceptDetail(value); }
    catch (err) { if (current(op)) setError(errorKind(err)); }
    finally { finish(op); }
  }
  async function openAccountMail(row) {
    if (!readOnly || !accountMail?.items.includes(row) || !canDiscard()) return;
    if (opened?.ref === row.ref) { setOpened(null); return; }
    const op = begin(); if (!op) return;
    opening.current = row.ref;
    setOpened(null); setBusy('reader'); setError('');
    try {
      const value = await supportApi.noreplyDetail(row.ref, op.controller.signal);
      if (current(op)) setOpened(value);
    } catch (err) { if (current(op)) setError(errorKind(err)); }
    finally { if (current(op)) opening.current = null; finish(op); }
  }
  async function loadNoreply() {
    if (!canDiscard()) return;
    const op = begin(); if (!op) return;
    setBusy('noreply'); setError(''); setNotice(''); setSyncSummary(null);
    setDetail(null); setDraft(''); setEdited(false); setAccountMail(null); setReadOnly(true); setOpened(null);
    try {
      const value = await supportApi.noreply(op.controller.signal);
      if (current(op)) setAccountMail(value);
    } catch (err) { if (current(op)) setError(errorKind(err)); }
    finally { finish(op); }
  }
  async function sync() {
    if (!canDiscard()) return;
    const op = begin(); if (!op) return;
    setBusy('sync'); setError(''); setNotice(''); setSyncSummary(null);
    try {
      const result = await supportApi.sync(op.controller.signal);
      if (!current(op)) return;
      setSyncSummary(result);
      const value = await supportApi.inbox(0, op.controller.signal);
      if (current(op)) { setInbox(value); setOffset(0); setDetail(null); setDraft(''); setEdited(false); setPaused(false); setNotice(result.imported ? 'synced' : 'noNew'); }
    } catch (err) { if (current(op)) setError(errorKind(err)); }
    finally { finish(op); }
  }
  async function act(action) {
    const allowed = supportActions(detail, draft, inbox?.send_ready, !!busy, edited);
    if (!allowed[action] || (['approve', 'send'].includes(action) && approvalBlocked) || (action === 'send' && uncertainId === detail?.id)) return;
    const op = begin(); if (!op) return;
    const selected = detail;
    setBusy(action); setError(''); setNotice(''); setSyncSummary(null);
    try {
      const value = await supportApi.act(action, selected, draft, op.controller.signal);
      if (!current(op)) return;
      acceptDetail(value);
      setInbox((list) => list && ({ ...list, items: list.items.map((row) => row.id === value.id ? value : row) }));
      if (action === 'send' && value.phase !== 'sent') { setUncertainId(selected.id); setNotice('uncertain'); }
      else setNotice(action === 'send' ? 'sent' : action === 'approve' ? 'approved' : action === 'save' ? 'saved' : 'suggested');
    } catch (err) {
      if (!current(op)) return;
      if (['signInAgain', 'restricted'].includes(errorKind(err))) setApprovalBlocked(true);
      if (action === 'send') { setUncertainId(selected.id); setError(['signInAgain', 'restricted'].includes(errorKind(err)) ? errorKind(err) : 'uncertain'); }
      else setError(errorKind(err));
      // A stale version or an unknown send outcome is READ back once, never replayed.
      if (action === 'send' || err?.status === 409) {
        try {
          const value = await supportApi.detail(selected.id, op.controller.signal);
          if (current(op)) { acceptDetail(value); if (action === 'send' && value.phase === 'sent') { setError(''); setNotice('sent'); } setInbox((list) => list && ({ ...list, items: list.items.map((row) => row.id === value.id ? value : row) })); }
        } catch { if (current(op)) { setDetail(null); setDraft(''); setEdited(false); } }
      }
    } finally { finish(op); }
  }

  const actions = supportActions(detail, draft, inbox?.send_ready, !!busy, edited);
  const formatDate = (value) => new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value));
  const status = (phase) => <span className={styles.badge} data-phase={phase}>{c.phases[phase]}</span>;
  return <div className={styles.page}>
    <header className={styles.heading}>
      <div><p className={styles.eyebrow}>{c.eyebrow}</p><h1>{c.title}</h1><p>{c.subtitle}</p></div>
      {!readOnly && <button className={styles.primary} onClick={sync} disabled={!!busy || paused || !inbox?.mailbox_ready}><RefreshCw size={17} className={busy === 'sync' ? styles.spin : ''} aria-hidden="true" />{busy === 'sync' ? c.syncing : c.sync}</button>}
    </header>
    <div className={styles.privacy}><LockKeyhole size={17} aria-hidden="true" /><span>{c.privacy}</span></div>
    {error && <div role="alert" className={styles.alert}>{c[error]}</div>}
    {notice && <p role="status" className={styles.notice}>{c[notice]}</p>}
    {syncSummary && <p role="status" className={styles.privacy}>{c.imported}: {syncSummary.imported.toLocaleString(locale)} · {c.skipped}: {syncSummary.skipped.toLocaleString(locale)}</p>}
    {paused ? <section className={styles.empty}><LockKeyhole size={30} aria-hidden="true" /><h2>{c.paused}</h2><p>{c.pausedHint}</p><button className={styles.primary} disabled={!!busy} onClick={() => loadInbox(0)}>{c.resume}</button></section> : <>
      {inbox && <div className={styles.boxes} role="group" aria-label={c.mailboxes}>
        <button aria-pressed={!readOnly} disabled={!!busy} onClick={() => { setReadOnly(false); setAccountMail(null); setOpened(null); setError(''); }}>support@fomoofficer.com</button>
        <button aria-pressed={readOnly} disabled={!!busy} onClick={loadNoreply}>noreply@fomoofficer.com</button>
      </div>}
      {readOnly ? <section className={styles.systemInbox} aria-busy={!!busy}>
        <div className={styles.sectionTitle}><h2><LockKeyhole size={16} aria-hidden="true" />{c.accountMail}</h2>
          <button onClick={loadNoreply} disabled={!!busy}><RefreshCw size={16} aria-hidden="true" />{c.refresh}</button></div>
        {busy === 'noreply' ? <p className={styles.blank} role="status">{c.loading}</p> : accountMail && <>
          <div className={styles.metrics}>
            <div><span>{c.newAccounts}</span><strong>{accountMail.registrations.toLocaleString(locale)}</strong></div>
            <div><span>{c.confirmedAccounts}</span><strong>{accountMail.verified.toLocaleString(locale)}</strong></div>
            <div><span>{c.inbox}</span><strong>{accountMail.total.toLocaleString(locale)}</strong></div>
          </div>
          <p className={styles.explanation}>{c.accountPrivacy}</p>
          {!accountMail.items.length ? <p className={styles.blank}>{c.empty}</p> :
            <ol className={styles.accountRows}>{accountMail.items.map((row) =>
              <li key={row.ref}>
                <button className={styles.openRow} type="button" aria-expanded={opened?.ref === row.ref}
                  aria-controls={opened?.ref === row.ref ? 'noreply-letter' : undefined}
                  disabled={!!busy} onClick={() => openAccountMail(row)}>
                  <span>{c.mailKinds[row.kind]}</span>
                  <time dateTime={row.received_at}>{formatDate(row.received_at)}</time>
                  <span>{busy === 'reader' && opening.current === row.ref ? c.loading : opened?.ref === row.ref ? c.closeLetter : c.openLetter}</span>
                </button>
                {opened?.ref === row.ref && <article id="noreply-letter" className={styles.reader}>
                  <h3>{supportPlainText(opened.subject) || c.noSubject}</h3>
                  <p>{supportPlainText(opened.sender) || c.unknownSender}</p>
                  <p className={styles.mailBody} dir="auto">{supportPlainText(opened.body) || c.emptyBody}</p>
                  <small>{c.readNotice}</small>
                </article>}
              </li>)}</ol>}
        </>}
      </section> : <>
      {inbox && (!inbox.mailbox_ready || !inbox.send_ready) && <div className={styles.offline}><span className={styles.dot} /><div><strong>{!inbox.mailbox_ready ? c.mailOffline : c.sendOffline}</strong><p>{!inbox.mailbox_ready ? c.mailOfflineHint : c.sendOfflineHint}</p></div></div>}
      <div className={styles.workspace} data-detail={!!detail}>
        <section className={styles.inbox} aria-label={c.inbox}>
          <div className={styles.sectionTitle}><h2><Inbox size={18} aria-hidden="true" />{c.inbox}</h2><button disabled={!!busy} onClick={() => loadInbox(offset)} aria-label={c.refresh} title={c.refresh}><RefreshCw size={16} aria-hidden="true" /></button></div>
          {busy === 'inbox' ? <p className={styles.blank} role="status">{c.loading}</p> : !inbox ? <div className={styles.blank}><p>{c.failed}</p><button onClick={() => loadInbox(0)} disabled={!!busy}>{c.retry}</button></div> : !inbox.items.length ? <div className={styles.blank}><Mail size={28} aria-hidden="true" /><h3>{c.empty}</h3><p>{c.emptyHint}</p></div> : <ul className={styles.messages}>{inbox.items.map((item) => <li key={item.id}><button disabled={!!busy} aria-pressed={detail?.id === item.id} onClick={() => openMessage(item)}><div className={styles.messageTop}><b>{supportPlainText(item.sender)}</b>{status(item.phase)}</div><strong>{supportPlainText(item.subject) || c.noSubject}</strong><time dateTime={item.received_at}>{formatDate(item.received_at)}</time></button></li>)}</ul>}
          {inbox && <div className={styles.pager}><button aria-label={c.previous} disabled={!!busy || offset === 0} onClick={() => loadInbox(Math.max(0, offset - 30))}><ArrowLeft size={17} aria-hidden="true" />{c.previous}</button><span>{Math.floor(offset / 30) + 1}</span><button aria-label={c.next} disabled={!!busy || !inbox.has_more} onClick={() => loadInbox(offset + 30)}>{c.next}<ArrowRight size={17} aria-hidden="true" /></button></div>}
        </section>
        <section className={styles.detail} aria-label={c.message} aria-busy={busy === 'detail'}>
          {busy === 'detail' ? <p className={styles.blank} role="status">{c.loading}</p> : !detail ? <div className={styles.placeholder}><div className={styles.mailIcon}><Mail size={34} aria-hidden="true" /></div><h2>{c.select}</h2><p>{c.selectHint}</p><div className={styles.steps}><span>1 · {c.read}</span><span>2 · {c.review}</span><span>3 · {c.sendLabel}</span></div></div> : <>
            <button className={styles.mobileBack} disabled={!!busy} onClick={backToInbox}><ArrowLeft size={16} aria-hidden="true" />{c.inbox}</button>
            <div className={styles.detailHeader}><div>{status(detail.phase)}<h2>{supportPlainText(detail.subject) || c.noSubject}</h2><p>{supportPlainText(detail.sender)}</p><time dateTime={detail.received_at}>{formatDate(detail.received_at)}</time></div></div>
            <section className={styles.bodySection}><h3>{c.original}</h3><p className={styles.mailBody}>{supportPlainText(detail.body) || c.emptyBody}</p><small>{c.linksRemoved}</small></section>
            <section className={styles.composer}>
              <div className={styles.agent}><span className={styles.agentIcon}><Sparkles size={18} aria-hidden="true" /></span><div><h3>{c.agent} · {c.agentCases[detail.topic]}</h3><p>{detail.topic === 'manual' ? c.manualNotice : c.agentHint}</p></div></div>
              <button className={styles.suggest} disabled={!actions.suggest || edited || detail.topic === 'manual'} onClick={() => act('suggest')}><Sparkles size={16} aria-hidden="true" />{busy === 'suggest' ? c.working : c.suggest}</button>
              <label htmlFor="support-reply">{c.reply}</label><textarea id="support-reply" rows={9} maxLength={8000} value={draft} disabled={!actions.editable} placeholder={c.replyPlaceholder} onChange={(event) => { setDraft(event.target.value); setEdited(true); setNotice(''); }} />
              <div className={styles.draftMeta}><span>{edited ? c.unsaved : detail.draft_source === 'local_guide' ? c.localDraft : detail.draft_source === 'owner' ? c.ownerDraft : c.noDraft}</span><span>{draft.length.toLocaleString(locale)} / {(8000).toLocaleString(locale)}</span></div>
              {draft && !validSupportDraft(draft) && <p className={styles.note}>{c.invalidDraft}</p>}
              {edited && detail.phase === 'approved' && <p className={styles.note}>{c.editInvalidates}</p>}
              {['sending', 'uncertain'].includes(detail.phase) && <p role="status" className={styles.note}>{c.uncertain}</p>}
              {detail.phase === 'blocked' && <p className={styles.note}>{c.locked}</p>}
              {detail.phase === 'sent' && <p className={styles.success}><CheckCheck size={18} aria-hidden="true" />{c.sent}{detail.sent_at && <> · {formatDate(detail.sent_at)}</>}</p>}
              <div className={styles.actions}><button disabled={!actions.save} onClick={() => act('save')}><Save size={16} aria-hidden="true" />{busy === 'save' ? c.working : c.save}</button><button disabled={!actions.approve || approvalBlocked} onClick={() => act('approve')}><Check size={16} aria-hidden="true" />{busy === 'approve' ? c.working : c.approve}</button><button className={styles.primary} disabled={!actions.send || approvalBlocked || uncertainId === detail.id} onClick={() => act('send')}><Send size={16} aria-hidden="true" />{busy === 'send' ? c.working : c.send}</button></div>
              <p className={styles.sendHint}>{c.sendHint}</p>
            </section>
          </>}
        </section>
      </div>
      </>}
    </>}
  </div>;
}
