// Private support data stays in component memory. IDs never enter URLs.
export const SUPPORT_PHASES = ['new', 'draft', 'approved', 'sending', 'sent', 'uncertain', 'blocked'];
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const text = (value, max) => typeof value === 'string' && value.length <= max;
const date = (value) => typeof value === 'string' && value.length <= 64 && Number.isFinite(Date.parse(value));
export function validSupportDraft(value) {
  return text(value, 8000) && !!value.trim() && !/[\p{Cc}\p{Cf}]/u.test(value.replace(/\n/g, ''));
}
function invalid() { throw new Error('SUPPORT_RESPONSE_INVALID'); }
export function supportItem(value, detail = false) {
  if (!value || !uuid.test(value.id) || !text(value.sender, 512) || !text(value.subject, 2000)
      || !date(value.received_at) || !SUPPORT_PHASES.includes(value.phase)
      || !Number.isSafeInteger(value.version) || value.version < 0) invalid();
  const item = Object.fromEntries(['id', 'sender', 'subject', 'received_at', 'phase', 'version'].map((key) => [key, value[key]]));
  if (!detail) return item;
  if (!text(value.body, 262144) || !(value.draft === null || text(value.draft, 8000))
      || ![null, 'local_guide', 'owner'].includes(value.draft_source)
      || !['password', 'verification', 'general', 'manual', 'connection', 'login', 'technical'].includes(value.topic)
      || !(value.sent_at === null || date(value.sent_at))) invalid();
  return { ...item, body: value.body, draft: value.draft, draft_source: value.draft_source, topic: value.topic, sent_at: value.sent_at };
}
export function supportInbox(value) {
  if (!value || !Array.isArray(value.items) || value.items.length > 30 || typeof value.has_more !== 'boolean'
      || typeof value.mailbox_ready !== 'boolean' || typeof value.send_ready !== 'boolean') invalid();
  const items = value.items.map((row) => supportItem(row));
  if (new Set(items.map((row) => row.id)).size !== items.length) invalid();
  return { items, has_more: value.has_more, mailbox_ready: value.mailbox_ready, send_ready: value.send_ready };
}
// Mail is untrusted text, never HTML/Markdown, anchors, embeds, or remote assets.
export function supportPlainText(value) {
  return String(value ?? '').replace(/(?:https?:\/\/|www\.)[^\s<>]+/gi, '[…]').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, '');
}
export function confirmSupportDiscard(edited, confirm, message) {
  return edited !== true || confirm(message) === true;
}
export function supportActions(item, draft, sendReady, busy = false, edited = false) {
  const editable = !!item && ['new', 'draft', 'approved'].includes(item.phase) && !busy;
  const dirty = !!item && (edited || draft !== (item.draft ?? ''));
  return { editable, dirty, suggest: editable, save: editable && dirty && validSupportDraft(draft),
    approve: editable && !dirty && validSupportDraft(draft) && item.phase === 'draft',
    send: editable && !dirty && validSupportDraft(draft) && item.phase === 'approved' && sendReady === true };
}
const categories = ['verification', 'reset', 'report', 'account', 'other'];
const validRef = (ref) => typeof ref === 'string' && /^[a-zA-Z0-9_-]{80,510}={0,2}$/.test(ref);
export function accountInbox(value) {
  const count = (n) => Number.isSafeInteger(n) && n >= 0;
  if (!value || !count(value.total) || !count(value.registrations) || !count(value.verified)
      || value.verified > value.registrations || !Array.isArray(value.items)
      || value.items.length !== Math.min(value.total, 30)) invalid();
  const items = value.items.map((row) => {
    if (!row || !validRef(row.ref) || !categories.includes(row.kind) || !date(row.received_at)) invalid();
    return { ref: row.ref, kind: row.kind, received_at: row.received_at };
  });
  if (new Set(items.map((entry) => entry.ref)).size !== items.length) invalid();
  return { items, total: value.total, registrations: value.registrations, verified: value.verified };
}
export function createSupportApi(fetcher) {
  const post = async (action, data, signal) => fetcher('/api/admin/support/' + action, {
    method: 'POST', body: JSON.stringify(data), signal, cache: 'no-store', _retry: true, _csrfRetry: true,
  });
  return {
    async noreplyDetail(ref, signal) {
      if (!validRef(ref)) invalid();
      const value = await post('noreply-detail', {ref}, signal);
      if (!value || value.ref !== ref || !categories.includes(value.kind) || !date(value.received_at)
          || !text(value.body, 16000) || !text(value.subject, 400) || !text(value.sender, 254)) invalid();
      return { ref, kind: value.kind, received_at: value.received_at,
        sender: value.sender, subject: value.subject, body: value.body };
    },
    async noreply(signal) {
      return accountInbox(await post('noreply', {}, signal));
    },
    async inbox(offset = 0, signal) {
      if (!Number.isSafeInteger(offset) || offset < 0) invalid();
      return supportInbox(await fetcher(`/api/admin/support/inbox?offset=${offset}&limit=30`, { signal, cache: 'no-store' }));
    },
    async detail(id, signal) { if (!uuid.test(id)) invalid(); const value = supportItem(await post('detail', { id }, signal), true); if (value.id !== id) invalid(); return value; },
    async sync(signal) {
      const value = await post('sync', {}, signal);
      if (!value || !Number.isSafeInteger(value.imported) || value.imported < 0 || !Number.isSafeInteger(value.skipped) || value.skipped < 0) invalid();
      return { imported: value.imported, skipped: value.skipped };
    },
    async act(action, item, draft, signal) {
      if (!['suggest', 'save', 'approve', 'send'].includes(action)) invalid();
      supportItem(item);
      if (action === 'save' && !validSupportDraft(draft)) invalid();
      const value = supportItem(await post(action, { id: item.id, version: item.version, ...(action === 'save' ? { draft } : {}) }, signal), true);
      if (value.id !== item.id) invalid();
      return value;
    },
  };
}
