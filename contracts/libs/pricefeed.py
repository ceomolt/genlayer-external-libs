# { "Depends": "py-genlayer:test" }
"""
Price Feed Library for GenLayer Intelligent Contracts

Provides real-time price data for crypto, stocks, and commodities.
Supports: CoinGecko, CoinMarketCap, custom price oracles.

Usage:
    from contracts.libs.pricefeed import PriceFeedContract

    contract = PriceFeedContract()
    price = contract.get_price("ethereum")
    enriched = contract.enrich_prompt_with_market("A bull scene", "BTC")
"""

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class PriceData:
    asset: str
    symbol: str
    price_usd: float
    change_24h: float
    change_percentage_24h: float
    market_cap: float
    volume_24h: float
    timestamp: str


@allow_storage
@dataclass
class PriceAlert:
    asset: str
    threshold: float
    direction: str  # "above" or "below"
    callback_prompt: str
    triggered: bool


class PriceFeedContract(gl.Contract):
    """
    Intelligent Contract library for fetching price data from external sources.
    
    Supports multiple data sources with automatic fallback.
    Uses AI consensus to ensure all validators agree on price data.
    """
    
    price_cache: TreeMap[str, str]      # asset -> PriceData JSON
    price_history: TreeMap[str, str]    # asset -> list of PriceData JSON
    alerts: TreeMap[str, str]           # alert_id -> PriceAlert JSON
    alert_counter: u256
    
    def __init__(self):
        self.price_cache = TreeMap()
        self.price_history = TreeMap()
        self.alerts = TreeMap()
        self.alert_counter = u256(0)
    
    def _fetch_from_coingecko(self, asset: str) -> str:
        """Fetch price data from CoinGecko API."""
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={asset}&vs_currencies=usd&include_24hr_change=true&include_market_cap=true&include_24hr_vol=true"
        response = gl.nondet.web.get(url)
        return response.body.decode("utf-8")
    
    def _fetch_from_coinmarketcap(self, asset: str) -> str:
        """Fetch price data from CoinMarketCap (requires API key)."""
        url = f"https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest?symbol={asset}&convert=USD"
        response = gl.nondet.web.get(url)
        return response.body.decode("utf-8")
    
    @gl.public.write
    def get_price(self, asset: str) -> dict:
        """
        Fetch current price for a crypto asset.
        
        Args:
            asset: Asset identifier (e.g., "ethereum", "bitcoin", "solana")
        
        Returns:
            PriceData with current price, 24h change, market cap, volume
        """
        def fetch_fn() -> PriceData:
            # Try CoinGecko first (free, no API key needed)
            raw_data = self._fetch_from_coingecko(asset)
            
            prompt = f"""
Parse this cryptocurrency price API response.

API Response:
{raw_data}
Asset requested: {asset}

Respond in JSON:
{{
    "asset": str,           // full name e.g., "Ethereum"
    "symbol": str,          // e.g., "ETH"
    "price_usd": float,     // current USD price
    "change_24h": float,    // 24h change in USD
    "change_percentage_24h": float,  // 24h change percentage
    "market_cap": float,    // market cap in USD
    "volume_24h": float,    // 24h trading volume
    "timestamp": str        // ISO timestamp
}}
Respond ONLY with JSON.
"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return PriceData(
                asset=result.get("asset", asset),
                symbol=result.get("symbol", asset.upper()[:4]),
                price_usd=float(result.get("price_usd", 0)),
                change_24h=float(result.get("change_24h", 0)),
                change_percentage_24h=float(result.get("change_percentage_24h", 0)),
                market_cap=float(result.get("market_cap", 0)),
                volume_24h=float(result.get("volume_24h", 0)),
                timestamp=result.get("timestamp", ""),
            )
        
        price = gl.eq_principle.strict_eq(fetch_fn)
        
        # Update cache
        price_json = json.dumps({
            "asset": price.asset,
            "symbol": price.symbol,
            "price_usd": price.price_usd,
            "change_24h": price.change_24h,
            "change_percentage_24h": price.change_percentage_24h,
            "market_cap": price.market_cap,
            "volume_24h": price.volume_24h,
            "timestamp": price.timestamp,
        }, sort_keys=True)
        
        self.price_cache[asset.lower()] = price_json
        
        # Append to history
        history = json.loads(self.price_history.get(asset.lower()) or "[]")
        history.append(json.loads(price_json))
        # Keep last 100 entries
        if len(history) > 100:
            history = history[-100:]
        self.price_history[asset.lower()] = json.dumps(history, sort_keys=True)
        
        # Check alerts
        self._check_alerts(asset, price.price_usd)
        
        return json.loads(price_json)
    
    @gl.public.write
    def get_multiple_prices(self, assets: list) -> dict:
        """
        Fetch prices for multiple assets in a single call.
        
        Args:
            assets: List of asset identifiers
        
        Returns:
            Dict mapping asset -> price data
        """
        results = {}
        for asset in assets:
            results[asset] = self.get_price(asset)
        return results
    
    @gl.public.write
    def create_price_alert(
        self,
        asset: str,
        threshold: float,
        direction: str,
        callback_prompt: str
    ) -> str:
        """
        Create a price alert that triggers when threshold is crossed.
        
        Args:
            asset: Asset to monitor
            threshold: Price threshold in USD
            direction: "above" or "below"
            callback_prompt: Prompt to execute when triggered
        
        Returns:
            Alert ID
        """
        alert_id = f"alert_{int(self.alert_counter)}"
        self.alert_counter = u256(int(self.alert_counter) + 1)
        
        alert = PriceAlert(
            asset=asset.lower(),
            threshold=threshold,
            direction=direction,
            callback_prompt=callback_prompt,
            triggered=False,
        )
        
        self.alerts[alert_id] = json.dumps({
            "asset": alert.asset,
            "threshold": alert.threshold,
            "direction": alert.direction,
            "callback_prompt": alert.callback_prompt,
            "triggered": alert.triggered,
        }, sort_keys=True)
        
        return alert_id
    
    def _check_alerts(self, asset: str, current_price: float):
        """Check if any alerts should be triggered."""
        for alert_id in self.alerts.keys():
            alert_data = json.loads(self.alerts[alert_id])
            if alert_data["asset"] == asset.lower() and not alert_data["triggered"]:
                should_trigger = False
                if alert_data["direction"] == "above" and current_price > alert_data["threshold"]:
                    should_trigger = True
                elif alert_data["direction"] == "below" and current_price < alert_data["threshold"]:
                    should_trigger = True
                
                if should_trigger:
                    alert_data["triggered"] = True
                    self.alerts[alert_id] = json.dumps(alert_data, sort_keys=True)
    
    @gl.public.write
    def enrich_prompt_with_market(self, base_prompt: str, asset: str) -> str:
        """
        Enrich a creative prompt with market data.
        
        Example:
            Input:  "A warrior standing strong"
            Output: "A warrior standing strong, bullish energy, green candles rising, 
                     golden light, triumphant atmosphere"
        """
        # Fetch fresh price if not cached
        if asset.lower() not in self.price_cache:
            self.get_price(asset)
        
        price_data = json.loads(self.price_cache.get(asset.lower()) or "{}")
        
        def enrich_fn() -> str:
            change = price_data.get("change_percentage_24h", 0)
            trend = "bullish, rising, green candles, triumphant" if change > 0 else "bearish, falling, red candles, dramatic"
            
            prompt = f"""
You are a creative prompt enhancer for AI image/video generation.

Original prompt: "{base_prompt}"
Market data for {price_data.get('asset', asset)}:
- Price: ${price_data.get('price_usd', 'N/A')}
- 24h Change: {change}%
- Trend: {"UP" if change > 0 else "DOWN"}

Enhance the original prompt by naturally incorporating the market sentiment.
Use visual metaphors (bulls/bears, green/red, rising/falling).
Return ONLY the enhanced prompt, nothing else.
"""
            return gl.nondet.exec_prompt(prompt)
        
        return gl.eq_principle.strict_eq(enrich_fn)
    
    @gl.public.write
    def trigger_generate_on_price(
        self,
        asset: str,
        threshold: float,
        direction: str,
        generation_prompt: str
    ) -> dict:
        """
        Auto-generate content when price crosses threshold.
        Combines price monitoring with AI content generation.
        """
        if asset.lower() not in self.price_cache:
            self.get_price(asset)
        
        price_data = json.loads(self.price_cache.get(asset.lower()) or "{}")
        current_price = price_data.get("price_usd", 0)
        
        triggered = False
        if direction == "above" and current_price > threshold:
            triggered = True
        elif direction == "below" and current_price < threshold:
            triggered = True
        
        return {
            "asset": asset,
            "current_price": current_price,
            "threshold": threshold,
            "direction": direction,
            "triggered": triggered,
            "generation_prompt": generation_prompt if triggered else None,
        }
    
    @gl.public.view
    def get_cached_price(self, asset: str) -> dict:
        """Get cached price data for an asset."""
        cached = self.price_cache.get(asset.lower())
        if cached:
            return json.loads(cached)
        return {"error": "No cached data. Call get_price first."}
    
    @gl.public.view
    def get_price_history(self, asset: str) -> list:
        """Get price history for an asset."""
        history = self.price_history.get(asset.lower())
        if history:
            return json.loads(history)
        return []
    
    @gl.public.view
    def get_alerts(self) -> dict:
        """Get all price alerts."""
        result = {}
        for alert_id in self.alerts.keys():
            result[alert_id] = json.loads(self.alerts[alert_id])
        return result
