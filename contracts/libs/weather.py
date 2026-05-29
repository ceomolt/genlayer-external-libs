# { "Depends": "py-genlayer:test" }
"""
Weather API Library for GenLayer Intelligent Contracts

Provides real-time weather data integration for smart contracts.
Supports: current weather, forecasts, and prompt enrichment.

Usage:
    from contracts.libs.weather import WeatherContract

    contract = WeatherContract()
    weather = contract.get_current_weather("Tokyo")
    enriched = contract.enrich_prompt_with_weather("A street scene", "Tokyo")
"""

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class WeatherData:
    city: str
    temperature: float
    condition: str
    humidity: int
    wind_speed: float
    icon: str
    timestamp: str


@allow_storage
@dataclass
class ForecastDay:
    date: str
    temp_high: float
    temp_low: float
    condition: str
    precipitation_chance: int


class WeatherContract(gl.Contract):
    """
    Intelligent Contract library for fetching weather data from external APIs.
    
    Uses GenLayer's nondeterministic web fetching + AI consensus
    to ensure all validators agree on weather data.
    """
    
    cache: TreeMap[str, str]  # city -> cached WeatherData JSON
    api_provider: str  # "openweathermap", "weatherapi", "wttr"
    
    def __init__(self, provider: str = "wttr"):
        self.cache = TreeMap()
        self.api_provider = provider
    
    def _build_url(self, city: str) -> str:
        """Build the weather API URL based on configured provider."""
        if self.api_provider == "wttr":
            return f"https://wttr.in/{city}?format=j1"
        elif self.api_provider == "openweathermap":
            return f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid=YOUR_API_KEY&units=metric"
        elif self.api_provider == "weatherapi":
            return f"https://api.weatherapi.com/v1/current.json?key=YOUR_API_KEY&q={city}"
        else:
            return f"https://wttr.in/{city}?format=j1"
    
    def _parse_weather(self, raw_data: str, city: str) -> WeatherData:
        """Parse raw API response into structured WeatherData."""
        def parse_fn() -> WeatherData:
            web_data = raw_data
            
            prompt = f"""
Parse the following weather API response and extract key data.

API Response:
{web_data}

City: {city}

Respond in JSON:
{{
    "city": str,
    "temperature": float,  // Celsius
    "condition": str,      // e.g., "sunny", "cloudy", "rainy"
    "humidity": int,       // percentage
    "wind_speed": float,   // km/h
    "icon": str,           // emoji representation
    "timestamp": str       // ISO format
}}
Respond ONLY with JSON, no other text.
"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return WeatherData(
                city=result.get("city", city),
                temperature=float(result.get("temperature", 0)),
                condition=result.get("condition", "unknown"),
                humidity=int(result.get("humidity", 0)),
                wind_speed=float(result.get("wind_speed", 0)),
                icon=result.get("icon", "🌡️"),
                timestamp=result.get("timestamp", ""),
            )
        
        return gl.eq_principle.strict_eq(parse_fn)
    
    @gl.public.write
    def fetch_weather(self, city: str) -> dict:
        """
        Fetch current weather for a city.
        Uses equivalence principle to ensure all validators agree.
        """
        def fetch_fn() -> str:
            url = self._build_url(city)
            response = gl.nondet.web.get(url)
            return response.body.decode("utf-8")
        
        raw_data = gl.eq_principle.strict_eq(fetch_fn)
        weather = self._parse_weather(raw_data, city)
        
        # Cache the result
        self.cache[city.lower()] = json.dumps({
            "city": weather.city,
            "temperature": weather.temperature,
            "condition": weather.condition,
            "humidity": weather.humidity,
            "wind_speed": weather.wind_speed,
            "icon": weather.icon,
            "timestamp": weather.timestamp,
        }, sort_keys=True)
        
        return {
            "city": weather.city,
            "temperature": weather.temperature,
            "condition": weather.condition,
            "humidity": weather.humidity,
            "wind_speed": weather.wind_speed,
            "icon": weather.icon,
            "timestamp": weather.timestamp,
        }
    
    @gl.public.write
    def fetch_forecast(self, city: str, days: int = 3) -> list:
        """
        Fetch weather forecast for upcoming days.
        """
        def fetch_fn() -> str:
            url = f"https://wttr.in/{city}?format=j1"
            response = gl.nondet.web.get(url)
            return response.body.decode("utf-8")
        
        raw_data = gl.eq_principle.strict_eq(fetch_fn)
        
        def parse_forecast() -> list:
            prompt = f"""
Parse this weather data and extract a {days}-day forecast.

Weather Data:
{raw_data}

Respond in JSON:
{{
    "forecast": [
        {{
            "date": str,           // YYYY-MM-DD
            "temp_high": float,    // Celsius
            "temp_low": float,     // Celsius
            "condition": str,
            "precipitation_chance": int  // percentage
        }}
    ]
}}
Respond ONLY with JSON.
"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return result.get("forecast", [])[:days]
        
        return gl.eq_principle.strict_eq(parse_forecast)
    
    @gl.public.write
    def enrich_prompt_with_weather(self, base_prompt: str, city: str) -> str:
        """
        Enrich a creative prompt with real-time weather data.
        
        Example:
            Input:  "A busy street scene in Tokyo"
            Output: "A busy street scene in Tokyo, light rain, 18°C, overcast sky, wet reflections"
        """
        # Fetch fresh weather if not cached
        if city.lower() not in self.cache:
            self.fetch_weather(city)
        
        weather_json = self.cache.get(city.lower(), "{}")
        weather = json.loads(weather_json)
        
        def enrich_fn() -> str:
            prompt = f"""
You are a creative prompt enhancer for AI image/video generation.

Original prompt: "{base_prompt}"
Current weather in {weather.get('city', city)}:
- Temperature: {weather.get('temperature', 'N/A')}°C
- Condition: {weather.get('condition', 'N/A')}
- Humidity: {weather.get('humidity', 'N/A')}%
- Wind: {weather.get('wind_speed', 'N/A')} km/h

Enhance the original prompt by naturally incorporating the weather conditions.
Keep the original intent. Add atmospheric details that match the weather.
Return ONLY the enhanced prompt, nothing else.
"""
            return gl.nondet.exec_prompt(prompt)
        
        return gl.eq_principle.strict_eq(enrich_fn)
    
    @gl.public.view
    def get_cached_weather(self, city: str) -> dict:
        """Get cached weather data for a city."""
        cached = self.cache.get(city.lower())
        if cached:
            return json.loads(cached)
        return {"error": "No cached data. Call fetch_weather first."}
    
    @gl.public.view
    def get_supported_cities(self) -> list:
        """Return list of cities with cached weather data."""
        return [key for key in self.cache.keys()]
