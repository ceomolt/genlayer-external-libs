# GenLayer External API Libraries

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/license/mit/)
[![GenLayer](https://img.shields.io/badge/GenLayer-Intelligent%20Contracts-blue.svg)](https://genlayer.com)

## Overview

Reusable Intelligent Contract libraries for interacting with external APIs on the GenLayer network. Provides secure, AI-consensus-backed integrations for weather data, price feeds, social media, and more.

## What's Included

### 1. External API Libraries

| Library | Description | Use Cases |
|---------|-------------|-----------|
| **WeatherContract** | Real-time weather data integration | Prompt enrichment, seasonal content generation |
| **PriceFeedContract** | Crypto/stock price feeds | Market-triggered content, NFT art generation |
| **SocialMediaContract** | Social media trends & publishing | Viral content, auto-posting, sentiment analysis |

### 2. Security Services

| Service | Description | Security Pattern |
|---------|-------------|------------------|
| **KeyVaultContract** | Secure API key management | Encrypted storage, scoped access, audit trail |

### 3. Studio UX Improvements

| Feature | Description | Benefit |
|---------|-------------|---------|
| **PromptBuilderContract** | AI-assisted prompt construction | Structured wizard instead of blank text |
| **WorkflowEngineContract** | Automated content pipelines | Schedule-based triggers, multi-step workflows |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    GenLayer Network                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Weather    │  │  PriceFeed   │  │    Social    │     │
│  │  Contract    │  │  Contract    │  │  Contract    │     │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘     │
│         │                 │                 │              │
│         └────────┬────────┴────────┬────────┘              │
│                  │                 │                        │
│         ┌────────▼─────────────────▼────────┐              │
│         │         KeyVault Contract         │              │
│         │    (API Key Security Layer)       │              │
│         └───────────────────────────────────┘              │
│                                                             │
│  ┌──────────────────┐  ┌──────────────────┐               │
│  │  PromptBuilder   │  │ WorkflowEngine   │               │
│  │    Contract      │  │    Contract      │               │
│  └──────────────────┘  └──────────────────┘               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- [GenLayer Studio](https://docs.genlayer.com/developers/intelligent-contracts/tooling-setup#using-the-genlayer-studio) running locally or use [hosted version](https://studio.genlayer.com)
- [GenLayer CLI](https://github.com/genlayerlabs/genlayer-cli) installed: `npm install -g genlayer`

### 1. Deploy Contracts

```bash
# Clone the repository
git clone https://github.com/yourusername/genlayer-external-libs.git
cd genlayer-external-libs

# Deploy using GenLayer CLI
genlayer network  # Select studionet or testnet
genlayer deploy   # Deploys all contracts
```

### 2. Use in Your Contract

```python
from genlayer import *

class MyDApp(gl.Contract):
    def __init__(self):
        # Reference deployed library contracts
        self.weather = WeatherContract("0x...")  # deployed address
        self.pricefeed = PriceFeedContract("0x...")
        self.keyvault = KeyVaultContract("0x...")
    
    @gl.public.write
    def generate_art(self, city: str, asset: str) -> str:
        # Fetch external data
        weather = self.weather.fetch_weather(city)
        price = self.pricefeed.get_price(asset)
        
        # Enrich prompt with real-world data
        base_prompt = f"A {weather['condition']} scene in {city}"
        enriched = self.weather.enrich_prompt_with_weather(base_prompt, city)
        
        return enriched
```

## Library Details

### WeatherContract

Fetches real-time weather data using AI consensus to ensure all validators agree.

```python
# Fetch current weather
weather = contract.fetch_weather("Tokyo")
# Returns: {"city": "Tokyo", "temperature": 18.5, "condition": "light rain", ...}

# Get forecast
forecast = contract.fetch_forecast("London", days=3)

# Enrich a prompt with weather
prompt = contract.enrich_prompt_with_weather("A street scene", "Tokyo")
# Returns: "A street scene, light rain, 18°C, wet reflections, overcast sky"
```

**Supported Providers:**
- wttr.in (free, no API key)
- OpenWeatherMap (requires API key)
- WeatherAPI (requires API key)

### PriceFeedContract

Fetches cryptocurrency and asset prices with alert system.

```python
# Get single price
eth_price = contract.get_price("ethereum")
# Returns: {"asset": "Ethereum", "symbol": "ETH", "price_usd": 3500.00, ...}

# Get multiple prices
prices = contract.get_multiple_prices(["bitcoin", "ethereum", "solana"])

# Create price alert
alert_id = contract.create_price_alert(
    asset="ethereum",
    threshold=5000.0,
    direction="above",
    callback_prompt="ETH hit $5000! Generate celebration art."
)

# Enrich prompt with market sentiment
prompt = contract.enrich_prompt_with_market("A warrior", "bitcoin")
# Returns: "A warrior, bullish energy, green candles rising, triumphant atmosphere"
```

### SocialMediaContract

Integrates with social media for trends, captions, and engagement.

```python
# Get trending topics
trends = contract.get_trending_topics("twitter", "global")

# Generate social caption
caption = contract.generate_social_caption(
    "A stunning sunset over mountains",
    platform="twitter",
    tone="engaging"
)

# Analyze sentiment
sentiment = contract.analyze_sentiment("Bitcoin to the moon! 🚀")
# Returns: {"sentiment": "positive", "score": 0.85, ...}

# Find optimal posting time
timing = contract.find_optimal_posting_time("twitter", "UTC")
```

### KeyVaultContract

Secure API key management with multiple security patterns.

```python
# Store API key (encrypted)
vault.store_api_key("weather", "openweathermap", "sk-xxx", expires_in_days=365)

# Get key status (without exposing key)
status = vault.get_key_status("weather", "openweathermap")
# Returns: {"exists": true, "is_active": true, ...}  (no key exposed!)

# Rotate key
vault.rotate_api_key("weather", "openweathermap", "sk-new-key")

# Create temporary access token
token = vault.create_temp_token("weather", scope="read", ttl_hours=1)

# Proxy API call (key never exposed)
result = vault.proxy_api_call("weather", "openweathermap", "https://api.openweathermap.org/...")
```

**Security Features:**
- Keys never exposed in read functions
- XOR encryption (upgradeable to AES-256-GCM)
- Scoped temporary tokens with TTL
- Complete audit trail
- Key rotation support

### PromptBuilderContract

AI-assisted prompt construction for the Studio.

```python
# Build prompt from structured components
result = builder.build_prompt({
    "subject": "cyberpunk warrior",
    "style": "anime",
    "mood": "dramatic",
    "camera": "close-up",
    "lighting": "neon"
})
# Returns: {"prompt": "...", "quality_score": 85, "suggestions": [...]}

# Improve existing prompt
improved = builder.improve_prompt("A cat on a chair", "Make it more epic")

# Analyze quality
analysis = builder.analyze_prompt_quality("A beautiful landscape")
# Returns: {"overall_score": 65, "specificity": 40, ...}
```

### WorkflowEngineContract

Automated content generation pipelines.

```python
# Create workflow
workflow_id = engine.create_workflow({
    "name": "Daily Crypto Art",
    "trigger": {"type": "schedule", "config": {"cron": "0 9 * * *"}},
    "steps": [
        {"action": "fetch_price", "params": {"asset": "bitcoin"}},
        {"action": "generate_prompt", "params": {"template": "crypto_art"}},
        {"action": "generate_image", "params": {"model": "flux"}},
        {"action": "post_social", "params": {"platform": "twitter"}}
    ]
})

# Execute workflow
result = engine.execute_workflow(workflow_id)
# Returns: {"run_id": "run_0", "status": "completed", "steps_executed": 4, ...}

# Get execution stats
stats = engine.get_workflow_stats(workflow_id)
# Returns: {"total_runs": 30, "successful_runs": 28, "success_rate": 93.3, ...}
```

**Available Actions:**
- `fetch_price` - Get crypto/stock prices
- `fetch_weather` - Get weather data
- `fetch_trends` - Get social media trends
- `generate_prompt` - AI prompt generation
- `generate_image` - AI image generation
- `generate_video` - AI video generation
- `post_social` - Post to social media
- `condition` - Conditional branching
- `notify` - Send notifications

## Integration with Open Generative AI

These libraries are designed to integrate with [Open Generative AI](https://github.com/Anil-matcha/Open-Generative-AI):

```javascript
// In Open Generative AI frontend
import { useGenLayerContract } from '@genlayer/react';

function WeatherStudio() {
    const { readContract } = useGenLayerContract(weatherAddress);
    
    const enrichPrompt = async (prompt, city) => {
        const enriched = await readContract('enrich_prompt_with_weather', [prompt, city]);
        setPrompt(enriched);
    };
    
    return (
        <div>
            <input onChange={(e) => setPrompt(e.target.value)} />
            <button onClick={() => enrichPrompt(prompt, 'Tokyo')}>
                Enrich with Weather
            </button>
        </div>
    );
}
```

## Testing

```bash
# Make sure GenLayer Studio is running
# Then run tests
gltest
```

## Project Structure

```
genlayer-external-libs/
├── contracts/
│   ├── __init__.py
│   └── libs/
│       ├── __init__.py
│       ├── weather.py          # Weather API library
│       ├── pricefeed.py        # Price Feed library
│       ├── social.py           # Social Media library
│       ├── keyvault.py         # KeyVault security service
│       ├── prompt_builder.py   # PromptBuilder UX improvement
│       └── workflow_engine.py  # WorkflowEngine UX improvement
├── services/                   # Off-chain services (optional)
├── studio/                     # Studio extensions
├── tests/
│   └── test_contracts.py       # Comprehensive test suite
├── deploy/
│   └── deployScript.ts         # Deployment script
├── frontend/                   # Example frontend integration
├── README.md
└── LICENSE
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Links

- [GenLayer Documentation](https://docs.genlayer.com)
- [GenLayer Studio](https://studio.genlayer.com)
- [GenLayer Discord](https://discord.gg/8Jm4v89VAu)
- [Open Generative AI](https://github.com/Anil-matcha/Open-Generative-AI)
