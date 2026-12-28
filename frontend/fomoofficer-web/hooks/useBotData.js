"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { mergeTradeHead } from "@/lib/tradePageSync.mjs";
import { useAuth } from "@/components/auth/AuthProvider";
import { useForegroundSync } from "./useForegroundSync";
import { getBotApiErrorMessage } from "@/lib/bot/botApiErrorMessage.mjs";

import {
  fetchBotConfigs,
  fetchBotToday,
  fetchBotHistory,
  fetchBotPortfolios,
  fetchBotTrades,
  fetchAllBotTrades,
  fetchTradePlan,
  saveTradePlan,
  generateBotDecision,
  assessLiveBot,
  markBotExecuted,
  skipBotToday,
  createBotConfig,
  updateBotConfig,
  deleteBotConfig,
  createManualOrder as apiCreateManualOrder,
  runBotBacktest,
} from "@/lib/api/botApi";

/**
 * useBotData — FINAL + TRADE PLAN SUPPORT (EDIT/SAVE)
 * --------------------------------------------------
 * ✅ Backend = single source of truth
 * ❌ Geen business logic
 * ✅ Trade plans lazy loaded & cached
 * ✅ Trade plans editable via saveTradePlan
 */

export default function useBotData(options = {}) {
  const { skipInitialLoad = false, synchronize = false, syncConfigs = true, syncBotId = null } = options;
  const { user } = useAuth();

  /* =====================================================
     📦 STATE
  ===================================================== */

  const [configs, setConfigs] = useState([]);
  const [today, setToday] = useState(null);
  const [history, setHistory] = useState([]);
  const [portfolios, setPortfolios] = useState([]);
  const [tradesByBot, setTradesByBot] = useState({});
  const [allTrades, setAllTrades] = useState({ items: [], has_more: false, next_offset: null });
  const [tradePlans, setTradePlans] = useState({});

  const readEpoch = useRef(0);
  const [loading, setLoadingState] = useState({
    configs: false,
    today: false,
    history: false,
    portfolios: false,
    trades: false,
    tradePlan: false,
    saveTradePlan: false,
    generate: false,
    action: false,
    create: false,
    update: false,
    delete: false,
    backtest: false,
  });

  const [error, setError] = useState(null);

  /* =====================================================
     🔄 LOADERS
  ===================================================== */

  const setLoading = useCallback(update => { readEpoch.current += 1; setLoadingState(update); }, []);

  const loadConfigs = useCallback(async () => {
    setLoading((l) => ({ ...l, configs: true }));
    try {
      const data = await fetchBotConfigs();
      setConfigs(Array.isArray(data) ? data : []);
      return true;
    } catch (err) {
      console.error(err);
      setError(err.message || "Configs laden mislukt");
      return false;
    } finally {
      setLoading((l) => ({ ...l, configs: false }));
    }
  }, []);

  /**
   * ⚠️ BELANGRIJK
   *
   * Backend = single source of truth.
   * We transformeren hier NIET de data.
   *
   * Alleen veilige alias velden voor UI backward compatibility.
   */
  const loadToday = useCallback(async () => {
    setLoading((l) => ({ ...l, today: true }));

    try {

      const data = await fetchBotToday();

      if (data?.decisions) {

        data.decisions = data.decisions.map((d) => {

          const scores = d.scores_json || {};

          return {
            ...d,

            scores_json: scores,

            /**
             * ⚠️ Guardrails contract
             *
             * Backend veld:
             * decision.guardrails_result
             *
             * UI compat:
             * decision.guardrails
             */
            guardrails_result: d.guardrails_result || null,
            guardrails: d.guardrails_result || null,

            /**
             * Backwards compatibility
             */
            requested_amount_eur:
              d.requested_amount_eur ??
              scores.requested_amount_eur ??
              0,

            amount_eur:
              d.amount_eur ??
              scores.amount_eur ??
              0,
          };
        });
      }

      setToday(data ?? null);
      return data ?? null;

    } catch (err) {

      console.error(err);
      setError(err.message || "Today data laden mislukt");
      return null;

    } finally {

      setLoading((l) => ({ ...l, today: false }));

    }

  }, []);

  const loadHistory = useCallback(async (days = 30) => {
    setLoading((l) => ({ ...l, history: true }));
    try {
      const data = await fetchBotHistory(days);
      setHistory(Array.isArray(data) ? data : []);
      return true;
    } catch (err) {
      console.error(err);
      setError(err.message || "History laden mislukt");
      return false;
    } finally {
      setLoading((l) => ({ ...l, history: false }));
    }
  }, []);

  const loadPortfolios = useCallback(async () => {
    setLoading((l) => ({ ...l, portfolios: true }));
    try {
      const data = await fetchBotPortfolios();
      setPortfolios(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error(err);
      setError(err.message || "Portfolios laden mislukt");
    } finally {
      setLoading((l) => ({ ...l, portfolios: false }));
    }
  }, []);

  /* =====================================================
     📈 TRADES
  ===================================================== */

  const loadTradesForBot = useCallback(
    async (bot_id, limit = 50) => {

      if (!bot_id) return;

      setLoading((l) => ({ ...l, trades: true }));

      try {

        const data = await fetchBotTrades(bot_id, limit);

        setTradesByBot((prev) => ({
          ...prev,
          [bot_id]: Array.isArray(data) ? data : [],
        }));

      } catch (err) {

        console.error(err);
        setError(err.message || "Trades laden mislukt");

      } finally {

        setLoading((l) => ({ ...l, trades: false }));

      }
    },
    []
  );

  const loadAllTrades = useCallback(async (offset = 0) => {
    setLoading((state) => ({ ...state, trades: true }));
    try {
      const page = await fetchAllBotTrades(50, offset);
      setAllTrades((previous) => offset === 0 ? page : {
        ...page, items: [...previous.items, ...page.items],
      });
      return page;
    } catch (err) {
      setError(err.message || "Trades laden mislukt");
      throw err;
    } finally {
      setLoading((state) => ({ ...state, trades: false }));
    }
  }, []);

  /* =====================================================
     📊 TRADE PLAN
  ===================================================== */

  const loadTradePlan = useCallback(
  async (decision_id) => {

    if (!decision_id) return;

    setLoading((l) => ({ ...l, tradePlan: true }));
    setError(null);

    try {

      // 🔥 ALTIJD ophalen → GEEN cache block
      const plan = await fetchTradePlan(decision_id);

      setTradePlans((prev) => ({
        ...prev,
        [decision_id]: plan || {},
      }));

      return plan;

    } catch (err) {

      console.error("Trade plan load failed", err);
      setError(err.message || "Trade plan laden mislukt");
      return null;

    } finally {

      setLoading((l) => ({ ...l, tradePlan: false }));

    }

  },
  []
);

  /* =====================================================
     💾 SAVE TRADE PLAN
  ===================================================== */

  const saveTradePlanForDecision = useCallback(
  async ({ decision_id, draft }) => {

    if (!decision_id) throw new Error("decision_id is verplicht");

    setLoading((l) => ({ ...l, saveTradePlan: true }));
    setError(null);

    try {

      const saved = await saveTradePlan(decision_id, draft);

      // 🔥 DIRECT UI UPDATE → GEEN reload nodig
      setTradePlans((prev) => ({
        ...prev,
        [decision_id]: saved || {},
      }));

      return saved;

    } catch (err) {

      console.error("saveTradePlan failed", err);
      setError(err.message || "Opslaan mislukt");
      throw err;

    } finally {

      setLoading((l) => ({ ...l, saveTradePlan: false }));

    }

  },
  []
);

  /* =====================================================
     🧠 DERIVED
  ===================================================== */

  const decisionsByBot = useMemo(() => {
    const map = {};
    (today?.decisions || []).forEach((d) => {
      map[d.bot_id] = d;
    });
    return map;
  }, [today]);

  const ordersByBot = useMemo(() => {
    const map = {};
    (today?.orders || []).forEach((o) => {
      map[o.bot_id] = o;
    });
    return map;
  }, [today]);

  /* =====================================================
     ➕ CREATE / UPDATE / DELETE
  ===================================================== */

  const createBot = useCallback(
    async (payload) => {

      setLoading((l) => ({ ...l, create: true }));

      try {

        const res = await createBotConfig(payload);

        // 🔥 NON-BLOCKING REFRESH
        loadConfigs();
        loadPortfolios();
        loadToday();

        return res;

      } catch (err) {

        console.error(err);
        setError(getBotApiErrorMessage(err, "Bot aanmaken mislukt."));
        throw err;

      } finally {

        setLoading((l) => ({ ...l, create: false }));

      }

    },
    [loadConfigs, loadPortfolios, loadToday]
  );

  const updateBot = useCallback(
    async (bot_id, payload) => {

      setLoading((l) => ({ ...l, update: true }));

      try {

        const currentBot = configs.find((bot) => Number(bot.id) === Number(bot_id));
        if (!currentBot?.updated_at) {
          throw new Error("Botinstellingen zijn niet actueel. Vernieuw de pagina en probeer opnieuw.");
        }
        const res = await updateBotConfig(bot_id, {
          ...payload,
          expected_updated_at: payload?.expected_updated_at ?? currentBot.updated_at,
        });

        // 🔥 NON-BLOCKING REFRESH
        loadConfigs();
        loadPortfolios();
        loadToday();

        return res;

      } catch (err) {

        console.error(err);
        setError(getBotApiErrorMessage(err, "Bot bijwerken mislukt."));
        throw err;

      } finally {

        setLoading((l) => ({ ...l, update: false }));

      }

    },
    [configs, loadConfigs, loadPortfolios, loadToday]
  );

  const deleteBot = useCallback(
    async (bot_id) => {

      setLoading((l) => ({ ...l, delete: true }));

      try {

        const res = await deleteBotConfig(bot_id);

        // 🔥 NON-BLOCKING REFRESH
        loadConfigs();
        loadPortfolios();
        loadToday();

        return res;

      } catch (err) {

        console.error(err);
        setError(err.message);
        throw err;

      } finally {

        setLoading((l) => ({ ...l, delete: false }));

      }

    },
    [loadConfigs, loadPortfolios, loadToday]
  );

  /* =====================================================
     🔁 DAILY FLOW
  ===================================================== */

  const generateDecisionForBot = useCallback(
    async ({ bot_id }) => {
  
      setLoading((l) => ({ ...l, generate: true }));
  
      try {
  
        const res = await generateBotDecision({ bot_id });
  
        await Promise.all([
          loadToday(),
          loadHistory(30),
          loadPortfolios(),
          loadTradesForBot(bot_id),
          loadConfigs(), // 🔥 FIX → last_run + status
        ]);
  
        return res;
  
      } catch (err) {
  
        console.error(err);
        setError(err.message);
        throw err;
  
      } finally {
  
        setLoading((l) => ({ ...l, generate: false }));
  
      }
  
    },
    [loadToday, loadHistory, loadPortfolios, loadTradesForBot, loadConfigs]
  );

  const assessLiveBotForBot = useCallback(async (bot_id) => {
    setLoading((current) => ({ ...current, liveAssessment: true }));
    try {
      const result = await assessLiveBot(bot_id);
      const [todayResult, historyLoaded, configsLoaded] = await Promise.all([
        loadToday(), loadHistory(30), loadConfigs(),
      ]);
      const decisionVisible = todayResult?.decisions?.some((decision) =>
        Number(decision.id) === Number(result.decision_id) && decision.assessment_only === true);
      return { ...result, refreshed: Boolean(decisionVisible && historyLoaded && configsLoaded) };
    } finally {
      setLoading((current) => ({ ...current, liveAssessment: false }));
    }
  }, [loadToday, loadHistory, loadConfigs]);

/* =====================================================
     🔁 Execute Bot Decision
  ===================================================== */
const executeBotDecision = useCallback(
  async ({ bot_id, decision_id }) => {

    if (!bot_id || !decision_id) {
      throw new Error("bot_id en decision_id verplicht");
    }

    setLoading((l) => ({ ...l, action: true }));

    try {

      const res = await markBotExecuted({ bot_id, decision_id });

      await Promise.all([
        loadToday(),
        loadHistory(30),
        loadPortfolios(),
        loadTradesForBot(bot_id),
        loadConfigs(), // 🔥 last_run fix
      ]);

      return res;

    } catch (err) {

      console.error(err);
      setError(err.message);

    } finally {

      setLoading((l) => ({ ...l, action: false }));

    }

  },
  [loadToday, loadHistory, loadPortfolios, loadTradesForBot, loadConfigs]
);

/* =====================================================
     🔁 Skip Bot Decision
  ===================================================== */  
const skipBot = useCallback(
  async ({ bot_id }) => {

    if (!bot_id) {
      throw new Error("bot_id verplicht");
    }

    setLoading((l) => ({ ...l, action: true }));

    try {

      const res = await skipBotToday({ bot_id });

      await Promise.all([
        loadToday(),
        loadHistory(30),
        loadPortfolios(),
        loadConfigs(), // 🔥 last_run fix
      ]);

      return res;

    } catch (err) {

      console.error(err);
      setError(err.message);

    } finally {

      setLoading((l) => ({ ...l, action: false }));

    }

  },
  [loadToday, loadHistory, loadPortfolios, loadConfigs]
);  

/* =====================================================
     🔁 Run Bot Backtest
  ===================================================== */
const runBacktest = useCallback(
  async (bot_id, scenario = "default") => {
    if (!bot_id) return;

    setLoading((l) => ({ ...l, backtest: true }));
    setError(null);

    try {
      const res = await runBotBacktest(bot_id, scenario);
      return res;
    } catch (err) {
      console.error("Backtest failed", err);
      setError(err.message || "Backtest mislukt");
      throw err;
    } finally {
      setLoading((l) => ({ ...l, backtest: false }));
    }
  },
  []
);

const createManualOrder = useCallback(
  async (payload) => {
    setLoading((l) => ({ ...l, action: true }));
    setError(null);

    try {
      const res = await apiCreateManualOrder(payload);

      // 🔥 REFRESH ALL DATA
      await Promise.all([
        loadPortfolios(),
        loadToday(),
        loadTradesForBot(payload.bot_id),
        loadConfigs(),
      ]);

      return res;
    } catch (err) {
      console.error("Manual order failed", err);
      setError(err.message || "Order plaatsen mislukt");
      throw err;
    } finally {
      setLoading((l) => ({ ...l, action: false }));
    }
  },
  [loadPortfolios, loadToday, loadTradesForBot, loadConfigs]
);

  const reloadAll = useCallback(
    async ({ includeHistory = false, forceFresh = true } = {}) => {
      await Promise.all([
        loadConfigs(forceFresh),
        loadToday(forceFresh),
        loadPortfolios(forceFresh),
        includeHistory ? loadHistory(30) : Promise.resolve(),
      ]);
    },
    [loadConfigs, loadHistory, loadPortfolios, loadToday]
  );

  /* =====================================================
     🔁 INIT LOAD
  ===================================================== */

  useEffect(() => {
    if (skipInitialLoad) {
      return;
    }

    loadConfigs();
    loadToday();
    loadHistory(30);
    loadPortfolios();

  }, [loadConfigs, loadToday, loadHistory, loadPortfolios, skipInitialLoad]);

  useForegroundSync(async (current) => {
    const epoch = readEpoch.current;
    const [remoteToday, remotePortfolios, remoteTrades, remoteAll, remoteConfigs] = await Promise.all([
      fetchBotToday(), fetchBotPortfolios(), syncBotId ? fetchBotTrades(syncBotId, 50) : Promise.resolve(null),
      fetchAllBotTrades(50, 0), syncConfigs ? fetchBotConfigs() : Promise.resolve(null),
    ]);
    if (!current() || epoch !== readEpoch.current) return;
    setToday(remoteToday?.decisions ? { ...remoteToday, decisions: remoteToday.decisions.map(decision => ({ ...decision,
      scores_json: decision.scores_json || {}, guardrails_result: decision.guardrails_result || null,
      guardrails: decision.guardrails_result || null,
      requested_amount_eur: decision.requested_amount_eur ?? decision.scores_json?.requested_amount_eur ?? 0,
      amount_eur: decision.amount_eur ?? decision.scores_json?.amount_eur ?? 0,
    })) } : remoteToday);
    setPortfolios(Array.isArray(remotePortfolios) ? remotePortfolios : []);
    if (remoteConfigs) setConfigs(previous => JSON.stringify(previous) === JSON.stringify(remoteConfigs) ? previous : remoteConfigs);
    if (remoteTrades) setTradesByBot(previous => ({ ...previous, [syncBotId]: remoteTrades }));
    setAllTrades(previous => mergeTradeHead(previous.items, remoteAll));
  }, synchronize && Boolean(user?.id) && !Object.values(loading).some(Boolean), `${user?.id}:${syncBotId}:${syncConfigs}`);

  /* =====================================================
     📤 EXPORT
  ===================================================== */

  return {

    configs,
    today,
    history,
    portfolios,
    tradesByBot,
    allTrades,
    tradePlans,
  
    decisionsByBot,
    ordersByBot,
  
    loading,
    error,
  
    createBot,
    updateBot,
    deleteBot,
  
    generateDecisionForBot,
    assessLiveBotForBot,
  
    // 🔥 NIEUW
    executeBotDecision,
    skipBot,
  
    createManualOrder,
    runBacktest,
    reloadAll,
    loadConfigs,
    loadToday,
    loadHistory,
    loadPortfolios,
    loadTradesForBot,
    loadAllTrades,
  };
}
