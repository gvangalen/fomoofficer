#!/usr/bin/env node
/*
 * Post-deploy policy parity gate. It deliberately emits booleans only: the
 * protected environment remains the owner of the actual values and secrets.
 */
var childProcess = require("child_process");
var path = require("path");

var pm2Bin = process.env.PM2_BIN || path.join(
  process.env.HOME || "", ".nvm/versions/node/v20.19.5/bin/pm2"
);
var environment = process.env.APP_ENV || "production";
var requiredApps = require("./ecosystem.shared.js").createEcosystem(environment).apps
  .map(function (app) { return app.name; })
  .filter(function (name) { return name.startsWith("backend") || name.startsWith("celery-worker-"); });
var requiredPolicy = {
  FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT: "",
  FINN_V2_PROPOSALS_ENABLED: "true",
  FINN_V2_CONFIRMATIONS_ENABLED: "true",
  FINN_V2_WRITE_BLOCKED: "true",
  FINN_V2_LIVE_ACTIONS_ENABLED: "false",
  FINN_V2_PAPER_ACTIONS_ENABLED: "false",
  FINN_V2_EXECUTE_LIVE_BOT_ACTIVATION: "false",
  // These owner-scoped actions are still confirmation-gated by their action
  // contracts.  They must be enabled consistently in the API and workers so
  // a release cannot publish proposals that its execution worker always blocks.
  FINN_V2_EXECUTE_ASSET_SELECTION: "true",
  FINN_V2_EXECUTE_WATCHLIST_CHANGES: "true",
  FINN_V2_EXECUTE_INDICATOR_CHANGES: "true",
  FINN_V2_EXECUTE_SETUP_CHANGES: "true",
  FINN_V2_EXECUTE_STRATEGY_CHANGES: "true",
  FINN_V2_EXECUTE_BOT_CHANGES: "true",
  FINN_V2_EXECUTE_TRADE_PLAN_CHANGES: "false",
  FINN_V2_EXECUTE_PAPER_BOT_ACTIVATION: "false"
};
var safeActionPolicy = {
  FINN_V2_EXECUTE_ASSET_SELECTION: "true",
  FINN_V2_EXECUTE_WATCHLIST_CHANGES: "true",
  FINN_V2_EXECUTE_INDICATOR_CHANGES: "true",
  FINN_V2_EXECUTE_SETUP_CHANGES: "true",
  FINN_V2_EXECUTE_STRATEGY_CHANGES: "true",
  FINN_V2_EXECUTE_BOT_CHANGES: "true"
};
var liveTradingPolicy = {
  FINN_V2_LIVE_ACTIONS_ENABLED: "false",
  FINN_V2_PAPER_ACTIONS_ENABLED: "false"
};
var liveBotPolicy = {
  FINN_V2_EXECUTE_LIVE_BOT_ACTIVATION: "false"
};
var brokerExecutionPolicy = {
  FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT: "",
  FINN_V2_EXECUTE_TRADE_PLAN_CHANGES: "false"
};

function processEnv(process) {
  return (process.pm2_env && process.pm2_env.env) || {};
}

function allAppsMatch(runtime, missing, policy) {
  return missing.length === 0 && runtime.every(function (app) {
    var env = processEnv(app);
    return Object.keys(policy).every(function (key) { return env[key] === policy[key]; });
  });
}

function main() {
  var raw;
  try {
    raw = childProcess.execFileSync(pm2Bin, ["jlist"], { encoding: "utf8" });
  } catch (error) {
    console.log(JSON.stringify({ check: "finn_runtime_policy", pass: false, reason: "pm2_unavailable" }));
    process.exit(1);
  }
  var start = raw.indexOf("[");
  var apps;
  try {
    apps = JSON.parse(raw.slice(start));
  } catch (error) {
    console.log(JSON.stringify({ check: "finn_runtime_policy", pass: false, reason: "pm2_payload_invalid" }));
    process.exit(1);
  }
  var runtime = apps.filter(function (app) { return requiredApps.includes(app.name); });
  var missing = requiredApps.filter(function (name) { return !runtime.some(function (app) { return app.name === name; }); });
  var policyMatch = allAppsMatch(runtime, missing, requiredPolicy);
  var safeActionPolicyReady = allAppsMatch(runtime, missing, safeActionPolicy);
  var liveTradingDisabled = allAppsMatch(runtime, missing, liveTradingPolicy);
  var liveBotActivationDisabled = allAppsMatch(runtime, missing, liveBotPolicy);
  var brokerExecutionDisabled = allAppsMatch(runtime, missing, brokerExecutionPolicy);
  var sha = process.env.TRADAMIND_BUILD_COMMIT_SHA || "";
  var shaMatch = !!sha && allAppsMatch(runtime, missing, { TRADAMIND_BUILD_COMMIT_SHA: sha });
  // Match the server-derived binding on every API/worker replica. Never log
  // a raw PM2 entry or include the protected principal in the public result.
  var cohort = process.env.PLAN_COPY_WRITERS || "";
  var owner = process.env.PLAN_COPY_REVIEW_OWNER || "";
  var enabled = cohort === "qa_only" && environment === "production"
    && /^[1-9][0-9]{0,9}$/.test(owner) && Number(owner) <= 2147483647;
  function ownerAllowed(env, key) {
    var selection = env[key] === undefined ? "all" : String(env[key]).trim();
    return selection.toLowerCase() === "all" || selection.split(",").some(function (item) {
      return item.trim() === owner;
    });
  }
  var copyMatch = (enabled || (!cohort && !owner)) && !missing.length && runtime.every(function (app) {
    var env = processEnv(app);
    return env.PLAN_COPY_WRITERS === cohort && env.PLAN_COPY_REVIEW_OWNER === owner
      && env.APP_ENV === environment && env.TRADAMIND_BUILD_COMMIT_SHA === sha
      && (!enabled || (app.pm2_env.status === "online" && app.pid > 0
        && ownerAllowed(env, "PLAN_DRAFT_WRITERS") && ownerAllowed(env, "PLAN_EDIT_WRITERS")));
  });
  var reviewFlags = {
    FINN_V2_PROPOSALS_ENABLED: "true", FINN_V2_CONFIRMATIONS_ENABLED: "true",
    FINN_V2_ACTION_EXECUTION_ENABLED: "true", FINN_V2_EXECUTION_GATE_ENABLED: "true",
    FINN_V2_ACTION_KILL_SWITCH: "false", FINN_V2_EXECUTE_SETUP_CHANGES: "true",
    FINN_V2_EXECUTE_STRATEGY_CHANGES: "true"
  };
  // A closed action gate is valid. Disagreement across replicas is not.
  var reviewParity = !enabled || Object.keys(reviewFlags).every(function (key) {
    var value = processEnv(runtime[0] || {})[key];
    return (value === "true" || value === "false")
      && runtime.every(function (app) { return processEnv(app)[key] === value; });
  });
  var pass = policyMatch && shaMatch && copyMatch && reviewParity;
  console.log(JSON.stringify({
    check: "finn_runtime_policy",
    pass: pass,
    safe_action_policy_ready: safeActionPolicyReady,
    api_worker_policy_parity: policyMatch,
    release_sha_parity: shaMatch,
    plan_copy_binding_matches: copyMatch,
    plan_copy_qa_only: enabled && copyMatch,
    plan_copy_execution_flags_ready: allAppsMatch(runtime, missing, reviewFlags),
    plan_copy_kill_switch_on: allAppsMatch(runtime, missing, { FINN_V2_ACTION_KILL_SWITCH: "true" }),
    live_actions_disabled: liveTradingDisabled,
    live_trading_disabled: liveTradingDisabled,
    live_bot_activation_disabled: liveBotActivationDisabled,
    broker_execution_disabled: brokerExecutionDisabled
  }));
  process.exit(pass ? 0 : 1);
}

main();
