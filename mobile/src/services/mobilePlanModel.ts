export function planNumber(value: string, label: string, min = 0, max = 1e9) {
  const n = Number(value.replace(',', '.'));
  if (!value.trim() || !Number.isFinite(n) || n < min || n > max) throw new Error(`${label}: vul een geldig getal in.`);
  return n;
}
export function setupPlanPayload(d: Record<string, string>, editing: boolean) {
  if (!d.name.trim() || d.name.length > 120 || !/^[A-Z0-9._-]{1,20}$/.test(d.symbol)) throw new Error('Controleer naam en asset.');
  if (!['dca', 'trade', 'position'].includes(d.type) || !['1m','5m','15m','30m','1h','4h','1d','1w','1M','5M','15M','30M','1H','4H','1D','1W'].includes(d.timeframe)) throw new Error('Controleer type en timeframe.');
  const result: Record<string, unknown> = { name: d.name.trim(), setup_type: d.type, timeframe: d.timeframe };
  if (!editing || d.conditions !== 'preserve') {
    if (!['off', 'range', 'custom'].includes(d.conditions)) throw new Error('Kies een marktvoorwaarde.');
    for (const field of ['min_macro_score', 'max_macro_score', 'min_technical_score', 'max_technical_score', 'min_market_score', 'max_market_score']) result[field] = null;
    if (d.conditions === 'off') {
      if (d.type !== 'dca') throw new Error('Een trade heeft een marktvoorwaarde nodig.');
      result.min_benchmark_score = null; result.max_benchmark_score = null;
    } else if (d.conditions === 'custom') {
      let count = 0;
      for (const score of ['benchmark','macro','technical','market']) {
        const min = d[`min_${score}`]?.trim() ? planNumber(d[`min_${score}`], `${score} minimum`, 0, 100) : null;
        const max = d[`max_${score}`]?.trim() ? planNumber(d[`max_${score}`], `${score} maximum`, 0, 100) : null;
        if (min != null && max != null && min > max) throw new Error('Minimum mag niet hoger zijn dan maximum.');
        result[`min_${score}_score`] = min; result[`max_${score}_score`] = max;
        if (min != null || max != null) count += 1;
      }
      if (!count) throw new Error('Vul minstens één scorevoorwaarde in of kies geen scorevoorwaarde.');
    } else {
      const min = planNumber(d.min, 'Benchmark minimum', 0, 100); const max = planNumber(d.max, 'Benchmark maximum', 0, 100);
      if (min > max) throw new Error('Minimum mag niet hoger zijn dan maximum.');
      result.min_benchmark_score = min; result.max_benchmark_score = max;
    }
  }
  if (!editing) { result.symbol = d.symbol; if (d.quote) { if (!/^[A-Z]{3,8}$/.test(d.quote)) throw new Error('Controleer de koersvaluta.'); result.quote_currency = d.quote; } }
  if (d.type === 'dca' && (!editing || d.planning !== 'preserve')) {
    if (!['daily', 'weekly', 'monthly'].includes(d.frequency) || !['calendar', 'benchmark'].includes(d.trigger)) throw new Error('Controleer de DCA-planning.');
    result.dca_day = null; result.dca_month_day = null;
    result.dca_frequency = d.frequency; result.dca_trigger_mode = d.trigger;
    if (d.trigger === 'calendar' && d.frequency === 'weekly') result.dca_day = planNumber(d.day, 'Weekdag (1–7)', 1, 7);
    if (d.trigger === 'calendar' && d.frequency === 'monthly') result.dca_month_day = planNumber(d.day, 'Maanddag', 1, 31);
    if ((result.dca_day != null && !Number.isInteger(result.dca_day)) || (result.dca_month_day != null && !Number.isInteger(result.dca_month_day))) throw new Error('Kies een gehele kalenderdag.');
  }
  return result;
}
export function strategyPlanPayload(d: Record<string, string>, setup: Record<string, unknown>, editing: boolean) {
  const payload: Record<string, unknown> = { name: d.name.trim(), base_amount: planNumber(d.amount, 'Basisbedrag', 0.01) };
  if (!d.name.trim() || d.name.length > 120) throw new Error('Vul een strategienaam in.');
  if (!editing) { payload.setup_id = setup.id; payload.setup_type = setup.setup_type; payload.execution_mode = 'fixed'; }
  if (setup.setup_type === 'trade' || setup.setup_type === 'position') {
    const entry = planNumber(d.entry, 'Entry', 0.00000001); const stop = planNumber(d.stop, 'Stop-loss', 0.00000001);
    const targets = d.targets.split(';').map(v => planNumber(v, 'Target', 0.00000001));
    if (targets.length > 8 || targets.some(t => t <= entry) || stop >= entry) throw new Error('Long trade: stop onder entry, targets erboven (maximaal 8).');
    if (!/^[A-Z]{3,8}$/.test(d.currency)) throw new Error('Geef de echte koersvaluta op.');
    Object.assign(payload, { entry, stop_loss: stop, targets, price_currency: d.currency });
  }
  const execution = strategyExecutionPayload(d, setup.setup_type);
  if (setup.setup_type === 'dca' && (d.execution === 'fixed' || (!editing && !d.execution)) && setup.dca_trigger_mode === 'benchmark') throw new Error('Benchmarkgestuurde DCA vereist benchmarkzones voor het bedrag.');
  if (!editing && setup.setup_type === 'dca') payload.dca_amount_semantics = 'planned_exact';
  const curve = (execution as {decision_curve?:{points:{x:number;y:number}[]}|null}).decision_curve;
  const minimum = Number(setup.min_investment || 0);
  const lowest = curve ? Number(payload.base_amount) * Math.min(...curve.points.map(p=>p.y)) : Number(payload.base_amount);
  if (minimum > lowest) throw new Error('Het kleinste geplande bedrag ligt onder de minimuminvestering van de setup.');
  return { ...payload, ...execution };
}
export function assertPlanUnchanged(before: Record<string, unknown>, latest: Record<string, unknown>, keys: string[]) {
  if (keys.some(key => JSON.stringify(before[key] ?? null) !== JSON.stringify(latest[key] ?? null))) throw new Error('Dit plan is ondertussen gewijzigd. Sluit en laad opnieuw voordat je opslaat.');
}

/** Explicit curve edits; omission preserves existing server settings. */
export function strategyExecutionPayload(d: Record<string, string>, setupType?: unknown) {
  if (!d.execution || d.execution === 'preserve') return {};
  if (d.execution === 'fixed') return { execution_mode: 'fixed', decision_curve: null, decision_curve_name: null, decision_curve_id: null };
  if (d.execution !== 'custom' || !d.curveName?.trim() || d.curveName.length > 120) throw new Error('Controleer de curve en naam.');
  const points = d.curvePoints.split(';').map(pair => {
    const parts = pair.split(':');
    if (parts.length !== 2) throw new Error('Gebruik score:factor per punt.');
    return { x: planNumber(parts[0], 'Score', 0, 100), y: planNumber(parts[1], 'Factor', setupType === 'dca' ? 0.05 : 0.1, 3) };
  }).sort((a,b) => a.x-b.x);
  if (points.length < 2 || points.length > 20 || points.some((p,i) => i>0 && points[i-1].x === p.x)) throw new Error('Gebruik 2–20 verschillende scorepunten.');
  if (setupType === 'dca') {
    const boundaries = [0,25.5,45.5,60.5,75.5];
    if (points.length !== 5 || points.some((p,i)=>p.x !== boundaries[i])) throw new Error('Gebruik de vijf benchmarkzones: 0;25.5;45.5;60.5;75.5.');
    if (!points.every((p,i)=>i===0 || points[i-1].y <= p.y) && !points.every((p,i)=>i===0 || points[i-1].y >= p.y)) throw new Error('DCA-factoren moeten gelijkmatig stijgen of dalen.');
    return { execution_mode: 'custom', decision_curve: { input: 'benchmark_score', weights_policy: 'current_market_benchmark_weights', interpolation: 'step', min_multiplier: 0.05, max_multiplier: 3, points }, decision_curve_name: d.curveName.trim(), decision_curve_id: null };
  }
  return { execution_mode: 'custom', decision_curve: { input: setupType === 'dca' ? 'benchmark_score' : 'market_score', points, name: d.curveName.trim() }, decision_curve_name: d.curveName.trim(), decision_curve_id: null };
}
