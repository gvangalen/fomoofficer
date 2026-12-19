export type PaperCashBot = { bot_id: number; name: string | null; is_live: boolean; cash_eur: number | null };
export type PaperTransferContext = { ownerId: number | null; summaryOwnerId: number | null; environment: string; summaryEnvironment: string | null; bots: PaperCashBot[] };
export type PaperTransferDraft = { source: number | null; target: number | null; amount: string; confirmed: boolean };
export type PaperTransferPayload = { source_bot_id: number; target_bot_id: number; amount_eur: number; idempotency_key: string };
export const PAPER_TRANSFER_PATH = '/api/bot/paper/cash-transfer';
export const PAPER_TRANSFER_CONFIRM = 'Ik bevestig dat dit bedrag uit de bestaande Paper-kas van de bronbot komt.';
export function paperTransferBots(context: PaperTransferContext) {
  if (!Number.isSafeInteger(context.ownerId) || Number(context.ownerId) <= 0 || context.ownerId !== context.summaryOwnerId || context.environment !== 'paper' || context.summaryEnvironment !== 'paper') return [];
  return context.bots.filter(bot => bot.is_live === false && Number.isSafeInteger(bot.bot_id) && bot.bot_id > 0);
}
export function paperTransferAmount(amount: string) {
  if (!/^\d+(?:[.,]\d{1,2})?$/.test(amount)) return null;
  const value = Number(amount.replace(',', '.'));
  return Number.isFinite(value) && value > 0 && value <= 1e12 ? value : null;
}
export function validatePaperTransfer(context: PaperTransferContext, draft: PaperTransferDraft) {
  const bots = paperTransferBots(context);
  const source = bots.find(bot => bot.bot_id === draft.source); const target = bots.find(bot => bot.bot_id === draft.target);
  const amount = paperTransferAmount(draft.amount);
  if (bots.length < 2 || !source || !target || source.bot_id === target.bot_id || !draft.confirmed || amount === null || typeof source.cash_eur !== 'number' || !Number.isFinite(source.cash_eur) || amount > source.cash_eur) {
    throw new Error('Kies twee eigen Paper-bots, bevestig de overboeking en gebruik een bedrag dat beschikbaar is in de bronkas.');
  }
  return { source_bot_id: source.bot_id, target_bot_id: target.bot_id, amount_eur: amount };
}
// A logical operation identifier, not a credential. It deliberately has no native crypto dependency.
export function paperTransferKey(ownerId: number) {
  const random = Array.from({ length: 32 }, () => Math.floor(Math.random() * 16).toString(16)).join('');
  return `paper-${ownerId}-${Date.now().toString(16)}-${random}`;
}
export function createPaperTransferController(ownerId: number, post: (path: string, payload: PaperTransferPayload) => Promise<unknown>, makeKey = paperTransferKey) {
  let busy = false; let pending: { signature: string; payload: PaperTransferPayload } | null = null;
  return {
    changed(draft: PaperTransferDraft) {
      if (busy) return false;
      const signature = JSON.stringify({ source_bot_id: draft.source, target_bot_id: draft.target, amount_eur: paperTransferAmount(draft.amount) });
      if (pending?.signature !== signature) pending = null;
      return true;
    },
    async submit(context: PaperTransferContext, draft: PaperTransferDraft) {
      if (busy) throw new Error('De overboeking wordt nog verwerkt.');
      if (context.ownerId !== ownerId) throw new Error('Account gewijzigd. Laad de portefeuille opnieuw.');
      const transfer = validatePaperTransfer(context, draft); const signature = JSON.stringify(transfer);
      if (!pending || pending.signature !== signature) pending = { signature, payload: { ...transfer, idempotency_key: makeKey(ownerId) } };
      const payload = pending.payload; busy = true;
      try { await post(PAPER_TRANSFER_PATH, payload); pending = null; } finally { busy = false; }
    },
  };
}
