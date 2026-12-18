"""Continue one verified Paper-bot read, with fresh decision and account facts."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, mentioned_catalog_symbols, positive_trading_pair_mentions


def _one_bot_subject_from_trace(trace) -> dict | None:
    """Use the last authoritative owner-read history selector, never answer prose."""
    for call in reversed(trace or []):
        if not isinstance(call, dict):
            continue
        for item in reversed((call.get('result') or {}).get('results') or []):
            if (not isinstance(item, dict) or item.get('scope') != 'read_review_history'
                    or item.get('status') != 'completed' or not isinstance(item.get('data'), dict)):
                continue
            data = item['data']
            if not any(key in data for key in ('selected_feed_decision','referenced_bot_decisions','latest_bot_decisions')):
                continue
            selected = data.get('selected_feed_decision')
            if (call.get('arguments') or {}).get('_decision_window_start_utc') and not data.get('referenced_bot_decisions') and not isinstance(selected,dict):
                return None
            rows = ([selected] if isinstance(selected, dict) else
                    data.get('referenced_bot_decisions') or data.get('latest_bot_decisions') or [])
            bot_id = (call.get('arguments') or {}).get('bot_id')
            if type(bot_id) is not int or bot_id <= 0:
                return None
            expected = (call.get('arguments') or {}).get('_previous_bot_decision_id')
            rows = [r for r in rows if isinstance(r, dict) and r.get('bot_id') == bot_id
                    and (expected is None or r.get('decision_id',r.get('id')) == expected)]
            if len(rows) != 1:
                return None
            row = rows[0]
            decision = row.get('decision_id', row.get('id'))
            asset = str(row.get('symbol') or '').upper().split('/',1)[0]
            if (row.get('is_live') is not False or type(decision) is not int or decision <= 0
                    or asset not in DEFAULT_ASSET_CATALOG):
                return None
            try:
                instant = datetime.fromisoformat(str(row.get('decision_at') or '').replace('Z','+00:00'))
                if instant.tzinfo is None:
                    return None
            except ValueError:
                return None
            pair = str(row.get('pair') or '').upper()
            if row.get('bot_pair_bound') is not True or not pair.startswith(asset+'/'):
                pair = None
            start = instant.astimezone(timezone.utc).replace(second=0,microsecond=0)
            return dict(bot_id=bot_id,decision_id=decision,asset=asset,pair=pair,
                        environment='paper',decision_at=row['decision_at'],
                        window_start=start.isoformat(),window_end=(start+timedelta(minutes=1)).isoformat())
    return None


def bot_subject_from_trace(trace) -> dict | None:
    subjects = []
    for call in trace or []:
        if not isinstance(call, dict):
            continue
        subject = _one_bot_subject_from_trace([call])
        authoritative = call.get('name') == 'get_decision_history' or any(
            isinstance(item, dict) and item.get('scope') == 'read_review_history'
            and isinstance(item.get('data'), dict)
            and any(key in item['data'] for key in ('selected_feed_decision','referenced_bot_decisions','latest_bot_decisions'))
            for item in (call.get('result') or {}).get('results') or [])
        if subject is None and authoritative:
            return None
        if subject is not None and subject not in subjects:
            subjects.append(subject)
    return subjects[0] if len(subjects) == 1 else None


def _same_instant(left, right) -> bool:
    try:
        a = datetime.fromisoformat(str(left).replace('Z','+00:00'))
        b = datetime.fromisoformat(str(right).replace('Z','+00:00'))
        return a.tzinfo is not None and b.tzinfo is not None and a == b
    except (TypeError, ValueError):
        return False


def _euro(value):
    from backend.services.finn_v2_coach_source_fallback import _money
    try:
        if isinstance(value, bool) or not Decimal(str(value)).is_finite() or Decimal(str(value)) < 0:
            return None
    except (InvalidOperation, TypeError, ValueError):
        return None
    return '€'+_money(value)


def _positive_quantity(value):
    from backend.services.finn_v2_coach_source_fallback import _number
    try:
        quantity=Decimal(str(value))
        if isinstance(value,bool) or not quantity.is_finite() or quantity <= 0:
            return None
    except (InvalidOperation,TypeError,ValueError):
        return None
    return _number(value)


def continued_bot_subject(message: str, previous: Mapping[str,Any] | None, *, owner_id: int) -> dict | None:
    if (type(owner_id) is not int or owner_id <= 0 or not previous or previous.get('owner_user_id') != owner_id
            or previous.get('terminal_status') != 'completed'
            or previous.get('terminal_kind') != 'factual_source'
            or previous.get('read_focus_is_immediate') is not True):
        return None
    if not (re.search(r'\b(?:dat|dit|die|deze)\s+(?:koopvoorstel|voorstel|besluit|koop|aankoop|bot)\b',message,re.I)
            and re.search(r'\b(?:positiewaarde|kostprijs|kostbasis|botkas|botcash)\b',message,re.I)):
        return None
    if re.search(r'\b(?:score\w*|benchmark\w*|plan|setup|strategie|profiel|handelsstijl|rapport|koers|stoploss|risico\w*|traderprofiel|resultaat|winst|verlies|pnl|performance|belasting|kosten|weging|indicator\w*|rendement|verdeling|doel|watchlist)\b',message,re.I):
        return None
    # This factual contract cannot consume an additional trading/advice request.
    if re.search(r'\b(?:moet|kan|zou)\s+ik\b|\b(?:zou\s+jij|advies|bijkopen|wachten|activeer|wijzig|plaats|koop\s+nu|verkoop|bevestig)\b',message,re.I):
        return None
    subject = bot_subject_from_trace(previous.get('tool_trace'))
    if not subject:
        return None
    ids = {int(v) for v in re.findall(r'\bbot\s*#?\s*(\d+)\b',message,re.I)}
    from backend.services.finn_v2_bot_subject_claims import focused_bot_id
    if ids and focused_bot_id(message, None) != subject['bot_id']:
        return None
    assets = mentioned_catalog_symbols(message)
    pairs = {'/'.join(pair) for pair in positive_trading_pair_mentions(message)}
    raw_pairs = re.findall(r'\b[A-Z][A-Z0-9]*/[A-Z]+\b', message, re.I)
    if (raw_pairs and not pairs or ids and ids != {subject['bot_id']} or assets and assets != {subject['asset']}
            or pairs and set(pairs) != {subject['pair']}
            or re.search(r'\bLive\b|\b(?:andere|ander)\s+(?:bot|voorstel|besluit|aankoop|positie)\b',message,re.I)):
        return None
    return subject


def continuation_history_inputs(subject: Mapping[str,Any]) -> dict:
    return dict(asset=subject['asset'],bot_id=subject['bot_id'],environment='paper',
                _previous_bot_decision_id=subject['decision_id'],
                _decision_window_start_utc=subject['window_start'],
                _decision_window_end_utc=subject['window_end'])


def render_bot_read_continuation(message: str, trace: tuple, *, subject: Mapping[str,Any], user_time_zone=None) -> str | None:
    """Only fresh exact decision-ID facts and an unfiltered Paper account read."""
    from backend.services.finn_v2_coach_source_fallback import _money, _number, _source_moment
    if (len(trace) != 2 or trace[0].get('name') != 'get_decision_history'
            or trace[0].get('arguments') != continuation_history_inputs(subject)
            or trace[1].get('name') != 'get_portfolio_and_exposure'
            or trace[1].get('arguments') != {'environment':'paper'}):
        return None
    asset = subject['asset']; bot_id = subject['bot_id']
    history = [i for i in (trace[0].get('result') or {}).get('results') or []
               if isinstance(i,dict) and i.get('scope')=='read_review_history' and i.get('status')=='completed'
               and isinstance(i.get('data'),dict)]
    rows = [r for i in history for r in i['data'].get('referenced_bot_decisions') or []
            if isinstance(r,dict) and r.get('bot_id')==bot_id and r.get('decision_id')==subject['decision_id']
            and str(r.get('symbol') or '').upper().split('/',1)[0]==asset and r.get('is_live') is False
            and _same_instant(r.get('decision_at'),subject['decision_at'])]
    if subject.get('pair'):
        rows = [r for r in rows if r.get('bot_pair_bound') is True
                and str(r.get('pair') or '').upper() == subject['pair']]
    if len(rows) != 1:
        return (f'Ik kan het eerder besproken besluit van bot {bot_id} nu niet opnieuw controleren. '
                'Bedoel je nog dat voorstel of een nieuw besluit? Ik koppel er geen andere beslissing aan.')
    row=rows[0]
    at=_source_moment(row.get('decision_at'),user_time_zone)
    pair=f" ({subject['pair']})" if subject.get('pair') else ''
    opening=f"Het besproken besluit van bot {bot_id}{pair}"
    if at:opening+=f" is van {at}"
    opening+=f"; opgeslagen status: {str(row.get('persistence_status') or 'onbekend')}."
    reason=row.get('decision_reason') or row.get('safety_reason')
    if isinstance(reason,str) and reason.strip():opening+=' Opgeslagen reden: '+reason.strip().rstrip('.')+'.'
    fills=[f for item in history for f in item['data'].get('paper_fills') or []
           if isinstance(f,dict) and f.get('bot_id')==bot_id
           and str(f.get('symbol') or '').upper().split('/',1)[0]==asset
           and str(f.get('side') or '').lower()=='buy' and type(f.get('execution_id')) is int
           and f['execution_id'] > 0 and _positive_quantity(f.get('filled_qty')) is not None]
    unique={f['execution_id']:f for f in fills}
    conflicts=[f for f in unique.values() if type(f.get('decision_id')) is int
               and f['decision_id']==subject['decision_id'] and subject.get('pair')
               and f.get('pair') and str(f['pair']).upper()!=subject['pair']]
    linked=[f for f in unique.values() if type(f.get('decision_id')) is int
            and f['decision_id']==subject['decision_id'] and f not in conflicts] if not conflicts else []
    selected=linked[0] if len(linked)==1 else next(iter(unique.values())) if len(unique)==1 else None
    if selected:
        quantity=_positive_quantity(selected.get('filled_qty'))
        opening+=f" Daarnaast is een uitgevoerde Paper-aankoop vastgelegd: {quantity or 'onbekend aantal'} {asset}."
        ledger=_euro(selected.get('filled_amount_eur')); displayed=_euro(selected.get('displayed_trade_amount_eur'))
        if displayed:opening+=f" Berekend tradebedrag: {displayed}."
        if ledger:opening+=f" Kasafschrijving volgens de Paper-ledger: {ledger}."
        if selected in linked:
            opening+=' De order is via het besluit-ID exact aan dit voorstel gekoppeld; de gevulde order bewijst uitvoering.'
        elif selected in conflicts:
            opening+=' Het besluit-ID komt overeen, maar het historische orderpaar wijkt af van het bewezen beslispaar. Deze tegenstrijdige bron bewijst niet dat juist dit voorstel correct is uitgevoerd.'
        else:
            opening+=' Voorstel en gevulde order zijn afzonderlijke registraties; de koppeling met juist dit besluit is niet bewezen.'
        order_pair=selected.get('pair')
        if isinstance(order_pair,str) and order_pair.startswith(asset+'/'):
            opening+=f" Het vastgelegde historische orderpaar is {order_pair}."
        else:
            opening+=' Het oorspronkelijke handelspaar van de aankoop is niet bewezen; het huidige waarderingspaar bewijst dat niet.'
    elif len(unique)>1:
        if conflicts:
            opening+=' De ordergegevens bij dit besluit-ID zijn tegenstrijdig over het historische handelspaar. Ik kan de uitvoering van juist dit voorstel niet bevestigen. Welke order wil je controleren?'
        else:
            opening+=' Ik zie meerdere uitgevoerde Paper-aankopen, maar kan niet eenduidig bepalen welke je bedoelt. Welke aankoop wil je met dit voorstel vergelijken?'
    else:
        opening+=' In deze bronlezing kan ik geen exact gekoppelde gevulde Paper-aankoop bevestigen. Het besluit alleen bewijst geen uitvoering.'
    portfolios = [i['data'] for i in (trace[1].get('result') or {}).get('results') or []
                  if isinstance(i,dict) and i.get('scope')=='read_portfolio' and i.get('status')=='completed'
                  and i.get('asset') is None and isinstance(i.get('data'),dict)
                  and i['data'].get('environment')=='paper']
    if len(portfolios) != 1:
        return opening+' Je huidige Paper-portefeuille kan ik nu niet controleren. Zal ik die opnieuw ophalen voor de waarde, kostprijs en kas?'
    portfolio=portfolios[0]
    bots=[b for b in portfolio.get('bots') or [] if isinstance(b,dict) and b.get('bot_id')==bot_id
          and b.get('is_live') is False and str(b.get('symbol') or '').upper()==asset]
    if len(bots)!=1:
        return opening+f' De huidige positie van bot {bot_id} staat niet eenduidig in de nieuwe portefeuillelezing. Welke positie wil je vergelijken?'
    bot=bots[0]
    value=_euro(bot.get('position_value_eur')) if bot.get('valuation_available') is True else None
    cost=_euro(bot.get('invested_eur')); cash=_euro(bot.get('paper_cash_eur'))
    total=_euro((portfolio.get('global') or {}).get('cash_balance'))
    quantity=_number(bot.get('position_qty'))
    parts=[opening,'']
    parts.append(f'Je huidige {asset}-positie: {quantity} {asset}.' if quantity is not None else f'Het huidige {asset}-aantal kan ik niet controleren.')
    parts.append(f'Positiewaarde: {value}.' if value else 'De huidige positiewaarde is niet beschikbaar; een actuele waardering ontbreekt.')
    parts.append(f'Kostprijs volgens de Paper-portefeuille: {cost}.' if cost else 'De geregistreerde kostprijs is niet beschikbaar.')
    parts.append(f'Botkas: {cash}.' if cash else 'De botkas is niet beschikbaar.')
    parts.append(f'Totale Paper-kas: {total}; de botkas zit daarin en telt niet nogmaals mee.' if total else 'De totale Paper-kas is niet beschikbaar.')
    valued=_source_moment(portfolio.get('valuation_as_of_utc') or portfolio.get('valuation_as_of'),user_time_zone)
    read=_source_moment(portfolio.get('read_at_utc') or portfolio.get('read_at'),user_time_zone)
    if valued:parts.append(f'Waarderingsmoment: {valued}.')
    if read:parts.append(f'Portefeuille uitgelezen: {read}.')
    parts.append('Controleer de vastgelegde orderkoppeling voordat je deze aankoop aan juist dit voorstel toeschrijft.')
    return '\n'.join(parts)
