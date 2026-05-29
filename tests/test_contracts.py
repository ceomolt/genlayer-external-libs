"""
Tests for GenLayer External API Libraries

Run with: gltest (requires GenLayer Studio running)
"""

import json
import pytest
from genlayer_py import create_client, create_account
from genlayer_py.chains import localnet


# Contract addresses (set after deployment)
WEATHER_CONTRACT = None
PRICEFEED_CONTRACT = None
SOCIAL_CONTRACT = None
KEYVAULT_CONTRACT = None
PROMPT_BUILDER_CONTRACT = None
WORKFLOW_ENGINE_CONTRACT = None


@pytest.fixture
def client():
    return create_client(chain=localnet)


@pytest.fixture
def account():
    return create_account()


# ============================================
# Weather Contract Tests
# ============================================

class TestWeatherContract:
    """Tests for the Weather API library contract."""
    
    def test_fetch_weather(self, client, account):
        """Test fetching weather for a city."""
        result = client.read_contract(
            address=WEATHER_CONTRACT,
            function_name="fetch_weather",
            args=["Tokyo"],
            state_status="accepted"
        )
        
        assert "city" in result
        assert "temperature" in result
        assert "condition" in result
        assert result["city"] == "Tokyo"
    
    def test_fetch_forecast(self, client, account):
        """Test fetching weather forecast."""
        result = client.read_contract(
            address=WEATHER_CONTRACT,
            function_name="fetch_forecast",
            args=["London", 3],
            state_status="accepted"
        )
        
        assert isinstance(result, list)
        assert len(result) <= 3
    
    def test_enrich_prompt_with_weather(self, client, account):
        """Test prompt enrichment with weather data."""
        result = client.read_contract(
            address=WEATHER_CONTRACT,
            function_name="enrich_prompt_with_weather",
            args=["A busy street scene", "Tokyo"],
            state_status="accepted"
        )
        
        assert isinstance(result, str)
        assert len(result) > 0
        # Should contain weather-related terms
        assert any(word in result.lower() for word in ["rain", "sun", "cloud", "snow", "clear", "storm"])
    
    def test_cached_weather(self, client, account):
        """Test weather caching."""
        # First call fetches fresh data
        client.write_contract(
            account=account,
            address=WEATHER_CONTRACT,
            function_name="fetch_weather",
            args=["Paris"],
            value=0
        )
        
        # Second call should use cache
        result = client.read_contract(
            address=WEATHER_CONTRACT,
            function_name="get_cached_weather",
            args=["Paris"],
            state_status="accepted"
        )
        
        assert "city" in result


# ============================================
# PriceFeed Contract Tests
# ============================================

class TestPriceFeedContract:
    """Tests for the Price Feed library contract."""
    
    def test_get_price(self, client, account):
        """Test fetching price for a crypto asset."""
        result = client.read_contract(
            address=PRICEFEED_CONTRACT,
            function_name="get_price",
            args=["ethereum"],
            state_status="accepted"
        )
        
        assert "asset" in result
        assert "price_usd" in result
        assert "change_24h" in result
        assert result["price_usd"] > 0
    
    def test_get_multiple_prices(self, client, account):
        """Test fetching multiple prices."""
        result = client.read_contract(
            address=PRICEFEED_CONTRACT,
            function_name="get_multiple_prices",
            args=[["bitcoin", "ethereum", "solana"]],
            state_status="accepted"
        )
        
        assert isinstance(result, dict)
        assert "bitcoin" in result
        assert "ethereum" in result
    
    def test_create_price_alert(self, client, account):
        """Test creating a price alert."""
        result = client.write_contract(
            account=account,
            address=PRICEFEED_CONTRACT,
            function_name="create_price_alert",
            args=["ethereum", 5000.0, "above", "ETH hit $5000!"],
            value=0
        )
        
        assert result.startswith("alert_")
    
    def test_enrich_prompt_with_market(self, client, account):
        """Test prompt enrichment with market data."""
        result = client.read_contract(
            address=PRICEFEED_CONTRACT,
            function_name="enrich_prompt_with_market",
            args=["A warrior standing strong", "bitcoin"],
            state_status="accepted"
        )
        
        assert isinstance(result, str)
        assert len(result) > 0
    
    def test_price_history(self, client, account):
        """Test price history tracking."""
        # Fetch price multiple times
        for _ in range(3):
            client.write_contract(
                account=account,
                address=PRICEFEED_CONTRACT,
                function_name="get_price",
                args=["ethereum"],
                value=0
            )
        
        result = client.read_contract(
            address=PRICEFEED_CONTRACT,
            function_name="get_price_history",
            args=["ethereum"],
            state_status="accepted"
        )
        
        assert isinstance(result, list)
        assert len(result) >= 3


# ============================================
# Social Media Contract Tests
# ============================================

class TestSocialMediaContract:
    """Tests for the Social Media library contract."""
    
    def test_get_trending_topics(self, client, account):
        """Test fetching trending topics."""
        result = client.read_contract(
            address=SOCIAL_CONTRACT,
            function_name="get_trending_topics",
            args=["twitter", "global"],
            state_status="accepted"
        )
        
        assert isinstance(result, list)
        assert len(result) > 0
    
    def test_enrich_prompt_with_trends(self, client, account):
        """Test prompt enrichment with trending topics."""
        result = client.read_contract(
            address=SOCIAL_CONTRACT,
            function_name="enrich_prompt_with_trends",
            args=["A beautiful landscape", "twitter", 3],
            state_status="accepted"
        )
        
        assert isinstance(result, str)
        assert len(result) > 0
    
    def test_analyze_sentiment(self, client, account):
        """Test sentiment analysis."""
        result = client.read_contract(
            address=SOCIAL_CONTRACT,
            function_name="analyze_sentiment",
            args=["Bitcoin just hit a new all-time high! 🚀"],
            state_status="accepted"
        )
        
        assert "sentiment" in result
        assert "score" in result
        assert result["sentiment"] in ["positive", "negative", "neutral"]
    
    def test_generate_social_caption(self, client, account):
        """Test social caption generation."""
        result = client.read_contract(
            address=SOCIAL_CONTRACT,
            function_name="generate_social_caption",
            args=["A stunning sunset over the mountains", "twitter", "engaging"],
            state_status="accepted"
        )
        
        assert isinstance(result, str)
        assert len(result) <= 280  # Twitter character limit
    
    def test_find_optimal_posting_time(self, client, account):
        """Test optimal posting time discovery."""
        result = client.read_contract(
            address=SOCIAL_CONTRACT,
            function_name="find_optimal_posting_time",
            args=["twitter", "UTC"],
            state_status="accepted"
        )
        
        assert "best_time" in result
        assert "best_day" in result


# ============================================
# KeyVault Contract Tests
# ============================================

class TestKeyVaultContract:
    """Tests for the KeyVault security service."""
    
    def test_store_api_key(self, client, account):
        """Test storing an API key."""
        result = client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="store_api_key",
            args=["weather", "openweathermap", "sk-test-key-123", 365],
            value=0
        )
        
        assert result == True
    
    def test_get_key_status(self, client, account):
        """Test getting key status without exposing the key."""
        # Store a key first
        client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="store_api_key",
            args=["pricefeed", "coingecko", "sk-test-key-456", 365],
            value=0
        )
        
        # Get status
        result = client.read_contract(
            address=KEYVAULT_CONTRACT,
            function_name="get_key_status",
            args=["pricefeed", "coingecko"],
            state_status="accepted"
        )
        
        assert result["exists"] == True
        assert result["is_active"] == True
        assert "encrypted_key" not in result  # Key should NOT be exposed
    
    def test_rotate_api_key(self, client, account):
        """Test key rotation."""
        # Store original key
        client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="store_api_key",
            args=["social", "twitter", "sk-old-key", 365],
            value=0
        )
        
        # Rotate to new key
        result = client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="rotate_api_key",
            args=["social", "twitter", "sk-new-key-789"],
            value=0
        )
        
        assert result == True
    
    def test_revoke_api_key(self, client, account):
        """Test key revocation."""
        # Store a key
        client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="store_api_key",
            args=["weather", "weatherapi", "sk-to-revoke", 365],
            value=0
        )
        
        # Revoke it
        client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="revoke_api_key",
            args=["weather", "weatherapi"],
            value=0
        )
        
        # Check status
        result = client.read_contract(
            address=KEYVAULT_CONTRACT,
            function_name="get_key_status",
            args=["weather", "weatherapi"],
            state_status="accepted"
        )
        
        assert result["is_active"] == False
    
    def test_create_temp_token(self, client, account):
        """Test temporary token creation."""
        result = client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="create_temp_token",
            args=["weather", "read", 1],
            value=0
        )
        
        assert isinstance(result, str)
        assert len(result) > 0
    
    def test_audit_log(self, client, account):
        """Test audit logging."""
        # Perform some operations
        client.write_contract(
            account=account,
            address=KEYVAULT_CONTRACT,
            function_name="store_api_key",
            args=["test", "test-provider", "sk-audit-test", 365],
            value=0
        )
        
        # Check audit log
        result = client.read_contract(
            address=KEYVAULT_CONTRACT,
            function_name="get_audit_log",
            args=[10],
            state_status="accepted"
        )
        
        assert isinstance(result, list)
        assert len(result) > 0


# ============================================
# PromptBuilder Contract Tests
# ============================================

class TestPromptBuilderContract:
    """Tests for the PromptBuilder Studio UX improvement."""
    
    def test_build_prompt(self, client, account):
        """Test prompt building from structured components."""
        result = client.read_contract(
            address=PROMPT_BUILDER_CONTRACT,
            function_name="build_prompt",
            args=[{
                "subject": "cyberpunk warrior",
                "style": "anime",
                "mood": "dramatic",
                "camera": "close-up",
                "lighting": "neon"
            }],
            state_status="accepted"
        )
        
        assert "prompt" in result
        assert "quality_score" in result
        assert result["quality_score"] > 0
    
    def test_improve_prompt(self, client, account):
        """Test prompt improvement."""
        result = client.read_contract(
            address=PROMPT_BUILDER_CONTRACT,
            function_name="improve_prompt",
            args=["A cat sitting on a chair", "Make it more epic"],
            state_status="accepted"
        )
        
        assert "improved_prompt" in result
        assert "changes_made" in result
    
    def test_analyze_prompt_quality(self, client, account):
        """Test prompt quality analysis."""
        result = client.read_contract(
            address=PROMPT_BUILDER_CONTRACT,
            function_name="analyze_prompt_quality",
            args=["A beautiful landscape painting"],
            state_status="accepted"
        )
        
        assert "overall_score" in result
        assert "specificity" in result
        assert "technical_completeness" in result


# ============================================
# WorkflowEngine Contract Tests
# ============================================

class TestWorkflowEngineContract:
    """Tests for the WorkflowEngine Studio UX improvement."""
    
    def test_create_workflow(self, client, account):
        """Test workflow creation."""
        result = client.write_contract(
            account=account,
            address=WORKFLOW_ENGINE_CONTRACT,
            function_name="create_workflow",
            args=[{
                "name": "Test Workflow",
                "trigger": {"type": "manual", "config": {}},
                "steps": [
                    {"action": "fetch_price", "params": {"asset": "bitcoin"}},
                    {"action": "generate_prompt", "params": {"template": "crypto_art"}},
                ]
            }],
            value=0
        )
        
        assert result.startswith("wf_")
    
    def test_execute_workflow(self, client, account):
        """Test workflow execution."""
        # Create a workflow first
        wf_id = client.write_contract(
            account=account,
            address=WORKFLOW_ENGINE_CONTRACT,
            function_name="create_workflow",
            args=[{
                "name": "Simple Test",
                "trigger": {"type": "manual", "config": {}},
                "steps": [
                    {"action": "fetch_price", "params": {"asset": "bitcoin"}},
                ]
            }],
            value=0
        )
        
        # Execute it
        result = client.write_contract(
            account=account,
            address=WORKFLOW_ENGINE_CONTRACT,
            function_name="execute_workflow",
            args=[wf_id],
            value=0
        )
        
        assert "run_id" in result
        assert result["status"] in ["completed", "failed"]
    
    def test_get_available_actions(self, client, account):
        """Test getting available workflow actions."""
        result = client.read_contract(
            address=WORKFLOW_ENGINE_CONTRACT,
            function_name="get_available_actions",
            args=[],
            state_status="accepted"
        )
        
        assert isinstance(result, list)
        assert len(result) > 0
        action_names = [a["action"] for a in result]
        assert "fetch_price" in action_names
        assert "generate_prompt" in action_names
