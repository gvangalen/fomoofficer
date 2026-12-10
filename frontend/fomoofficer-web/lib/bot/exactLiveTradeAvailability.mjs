export function canOfferExactLiveTrade(bot, decision) {
  return Boolean(
    bot?.is_live === true
    && bot?.is_active === true
    && bot?.is_paused !== true
    && String(bot?.status || "").toLowerCase() !== "paused"
    && bot?.market_active === true
    && Number.isSafeInteger(Number(bot?.market_id))
    && Number(bot.market_id) > 0
    && Number(bot.strategy_market_id) === Number(bot.market_id)
    && Number(bot.setup_market_id) === Number(bot.market_id)
    && String(bot.symbol || "").toUpperCase() === "BTC"
    && String(bot.market_asset_symbol || "").toUpperCase() === "BTC"
    && String(bot.quote_currency || "").toUpperCase() === "EUR"
    && decision?.assessment_only === true
    && decision?.decision_kind === "live_manual_assessment"
    && decision?.order_not_created === true
    && decision?.decision_stale !== true
    && decision?.status === "planned"
    && Number.isSafeInteger(Number(decision?.id))
    && Number(decision.id) > 0
    && ["buy", "sell"].includes(String(decision.action || "").toLowerCase())
  );
}

export function canOpenBotTradePanel(bot, decision) {
  return decision?.assessment_only !== true || canOfferExactLiveTrade(bot, decision);
}
