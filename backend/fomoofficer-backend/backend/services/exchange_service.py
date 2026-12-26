import ccxt.async_support as ccxt
import logging
import asyncio
import math
import time
from uuid import UUID
from decimal import Decimal, InvalidOperation
from typing import Dict, Any, Optional, List
from backend.utils.encryption_utils import EncryptionUtils

logger = logging.getLogger(__name__)

class ExchangeService:
    @staticmethod
    async def require_bitvavo_order_history_access(client: Any, pair: str) -> None:
        """Verify order-history access without submitting an exchange order."""
        if (str(getattr(client, "id", "")).lower() != "bitvavo"
                or not isinstance(pair, str) or pair.count("/") != 1
                or not pair.endswith("/EUR")):
            raise ValueError("Exact Bitvavo EUR spot pair required")
        result = await client.private_get_orders({
            "market": pair.replace("/", "-"), "limit": 1,
        })
        if not isinstance(result, list):
            raise ValueError("Bitvavo order-history permission could not be verified")

    @staticmethod
    async def require_exact_spot_order_market(
        client: Any, asset: str, quote_currency: str, amount: float, price: float,
    ) -> str:
        """Verify the selected execution exchange can accept this exact spot limit order."""
        base = str(asset or "").strip().upper()
        quote = str(quote_currency or "").strip().upper()
        if not base or quote != "EUR":
            raise ValueError("Only exact EUR spot execution is supported")
        pair = f"{base}/{quote}"
        markets = await client.load_markets()
        market = markets.get(pair) if isinstance(markets, dict) else None
        if not isinstance(market, dict) or (
            market.get("symbol") != pair
            or str(market.get("base") or "").upper() != base
            or str(market.get("quote") or "").upper() != quote
            or market.get("spot") is not True
            or market.get("active") is not True
            or market.get("contract") is True
        ):
            raise ValueError("Exact active spot market is unavailable on execution exchange")
        try:
            quantity = Decimal(str(amount))
            limit_price = Decimal(str(price))
            if not quantity.is_finite() or not limit_price.is_finite() or quantity <= 0 or limit_price <= 0:
                raise ValueError("Invalid spot order amount or price")
            if Decimal(str(client.amount_to_precision(pair, amount))) != quantity:
                raise ValueError("Spot order amount exceeds exchange precision")
            if Decimal(str(client.price_to_precision(pair, price))) != limit_price:
                raise ValueError("Spot order price exceeds exchange precision")
            limits = market.get("limits") or {}
            for name, value in (("amount", quantity), ("price", limit_price),
                                ("cost", quantity * limit_price)):
                band = limits.get(name) or {}
                minimum = band.get("min")
                maximum = band.get("max")
                if minimum is not None and value < Decimal(str(minimum)):
                    raise ValueError(f"Spot order {name} is below exchange minimum")
                if maximum is not None and value > Decimal(str(maximum)):
                    raise ValueError(f"Spot order {name} exceeds exchange maximum")
        except (InvalidOperation, TypeError, OverflowError) as exc:
            raise ValueError("Exchange spot precision or limits are invalid") from exc
        return pair

    @staticmethod
    def verified_spot_ticker_price(
        ticker: Dict[str, Any], asset: str, quote_currency: str,
        max_age_seconds: int = 300, *, require_timestamp: bool = False,
    ) -> float:
        if not isinstance(ticker, dict):
            raise ValueError("Missing exchange ticker")
        quote = str(quote_currency or "").strip().upper()
        if quote not in {"EUR", "USD", "USDT"}:
            raise ValueError("Unsupported exchange quote currency")
        pair = str(ticker.get("symbol") or "").strip().upper().replace("-", "/")
        if pair != f"{str(asset or '').strip().upper()}/{quote}":
            raise ValueError(f"Exchange ticker is not the expected spot {quote} pair")
        last = float(ticker.get("last") or 0)
        bid = float(ticker.get("bid") or 0)
        ask = float(ticker.get("ask") or 0)
        if not all(math.isfinite(value) and value > 0 for value in (last, bid, ask)):
            raise ValueError("Invalid exchange quote")
        midpoint = (bid + ask) / 2
        if bid > ask or (ask - bid) / midpoint > 0.05 or abs(last - midpoint) / midpoint > 0.05:
            raise ValueError("Exchange quote is too wide or inconsistent")
        timestamp = ticker.get("timestamp")
        if require_timestamp and timestamp is None:
            raise ValueError("Exchange quote timestamp is missing")
        if timestamp is not None:
            age_seconds = time.time() - float(timestamp) / 1000
            if not math.isfinite(age_seconds) or age_seconds < -60 or age_seconds > max_age_seconds:
                raise ValueError("Exchange quote is stale")
        return last

    @staticmethod
    def verified_eur_ticker_price(ticker: Dict[str, Any], asset: str, max_age_seconds: int = 300) -> float:
        return ExchangeService.verified_spot_ticker_price(ticker, asset, "EUR", max_age_seconds)

    @staticmethod
    async def get_client(exchange_name: str, api_key: str, api_secret: str, api_passphrase: str = None) -> Any:
        """
        Initializes an async CCXT client for the given exchange.
        """
        if str(exchange_name).lower() == 'bybit':
            # EU credentials must never reach the global default through an
            # unconverted import/read caller. New EU callers use the explicit
            # owner-bound bybiteu factory; legacy region is unverified.
            raise ValueError("Explicit owner-bound Bybit region required")
        try:
            exchange_class = getattr(ccxt, exchange_name.lower())
        except AttributeError:
            raise ValueError(f"❌ Exchange '{exchange_name}' not supported by CCXT")

        config = {
            'apiKey': EncryptionUtils.decrypt(api_key),
            'secret': EncryptionUtils.decrypt(api_secret),
            'enableRateLimit': True,
        }
        
        if api_passphrase:
            config['password'] = EncryptionUtils.decrypt(api_passphrase)

        # Bybit settings
        if exchange_name.lower() == 'bybit':
            config['options'] = {'defaultType': 'spot'}
            
        # Bitvavo settings - requires operatorId for orders
        if exchange_name.lower() == 'bitvavo':
            config['options'] = {'operatorId': 1} # Mandatory integer ID for Bitvavo

        client = exchange_class(config)
        client.verbose = False
        client.logger = logging.getLogger(f"fomoofficer.broker_transport.{exchange_name.lower()}")
        client.logger.disabled = True
        return client

    @staticmethod
    async def fetch_balance(client: Any) -> Dict[str, Any]:
        """
        Fetches the total account balance.
        """
        try:
            balance = await client.fetch_balance()
            return balance
        except Exception:
            logger.error("Exchange balance fetch failed on %s", client.id)
            raise
        finally:
            await client.close()

    @staticmethod
    async def fetch_trading_fees(client: Any, symbol: str) -> Dict[str, Any]:
        """
        Fetches trading fees for a symbol.
        """
        try:
            ccxt_symbol = symbol
            if '-' not in symbol and '/' not in symbol:
                ccxt_symbol = f"{symbol}/EUR"
            
            # Bitvavo/Bybit support fetch_trading_fees
            if hasattr(client, 'fetch_trading_fees'):
                fees = await client.fetch_trading_fees()
                if ccxt_symbol in fees:
                    return fees[ccxt_symbol]
            return {}
        except Exception:
            logger.error("Exchange trading fee fetch failed on %s", client.id)
            return {}
        finally:
            await client.close()

    @staticmethod
    async def fetch_ticker(client: Any, symbol: str) -> Dict[str, Any]:
        """
        Fetches the latest ticker for a symbol.
        """
        try:
            ccxt_symbol = symbol
            if '-' not in symbol and '/' not in symbol:
                ccxt_symbol = f"{symbol}/EUR"
            return await client.fetch_ticker(ccxt_symbol)
        except Exception:
            logger.error("Exchange ticker fetch failed on %s", client.id)
            return {}
        finally:
            await client.close()

    @staticmethod
    async def fetch_positions(client: Any) -> List[Dict[str, Any]]:
        """
        Fetches active positions.
        """
        try:
            if hasattr(client, 'fetch_positions'):
                return await client.fetch_positions()
            return []
        except Exception:
            logger.error("Exchange positions fetch failed on %s", client.id)
            return []
        finally:
            await client.close()

    @staticmethod
    async def create_order(client: Any, symbol: str, side: str, amount: float, price: float = None,
                           order_type: str = 'market', *, client_order_id: Optional[str] = None,
                           operator_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Creates an order on the exchange.
        """
        try:
            # Map symbol if needed (Bitvavo uses BTC-EUR)
            ccxt_symbol = symbol
            if '-' not in symbol and '/' not in symbol:
                ccxt_symbol = f"{symbol}/EUR" # Default to EUR pair

            logger.info(f"🚀 Executing {order_type} {side} order for {amount} {ccxt_symbol} at {price}")
            params = {}
            if str(getattr(client,'id','')).lower() == 'bybiteu' and client_order_id is None:
                raise ValueError('Bybit EU requires persisted client order identity')
            if client_order_id is not None:
                adapter = str(getattr(client, 'id', '')).lower()
                if adapter not in {'bitvavo','bybiteu'} or order_type != 'limit':
                    raise ValueError('Client order identity requires a supported spot limit adapter')
                params['clientOrderId'] = str(UUID(str(client_order_id)))
                if adapter == 'bitvavo':
                    if not isinstance(operator_id, int) or isinstance(operator_id, bool) or not 1 <= operator_id <= 9223372036854775807:
                        raise ValueError('Exact Bitvavo order requires a stable integer operator ID')
                    params['operatorId'] = operator_id
                else:
                    if (client.hostname != 'bybit.eu' or client.options.get('defaultType') != 'spot'
                            or not ccxt_symbol.endswith('/EUR')):
                        raise ValueError('Exact Bybit EU EUR spot route required')
                    params.update(category='spot',isLeverage=0,orderFilter='Order')
            
            if order_type == 'market':
                order = await client.create_order(ccxt_symbol, 'market', side, amount)
            else:
                if params:
                    order = await client.create_order(ccxt_symbol, 'limit', side, amount, price, params)
                else:
                    order = await client.create_order(ccxt_symbol, 'limit', side, amount, price)
                
            return order
        except Exception:
            logger.error("Exchange order submission failed on %s", client.id)
            raise
        finally:
            await client.close()

    @staticmethod
    async def fetch_order(client: Any, order_id: str, symbol: str) -> Dict[str, Any]:
        try:
            ccxt_symbol = symbol if '-' in symbol or '/' in symbol else f"{symbol}/EUR"
            return await client.fetch_order(order_id, ccxt_symbol)
        finally:
            await client.close()

    @staticmethod
    async def fetch_bitvavo_order_by_client_id(
        client: Any, symbol: str, client_order_id: str,
    ) -> Dict[str, Any]:
        """Look up an existing order; never submit or infer absence from an error."""
        try:
            if str(getattr(client, 'id', '')).lower() != 'bitvavo':
                raise ValueError('Bitvavo client required')
            parts = str(symbol).split('/')
            if len(parts) != 2 or not parts[0] or parts[1] != 'EUR':
                raise ValueError('Exact EUR pair required')
            return await client.private_get_order({
                'market': f'{parts[0]}-EUR',
                'clientOrderId': str(UUID(str(client_order_id))),
            })
        finally:
            await client.close()
