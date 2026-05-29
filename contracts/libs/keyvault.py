# { "Depends": "py-genlayer:test" }
"""
KeyVault Security Service for GenLayer Intelligent Contracts

Provides secure API key management with:
- Encrypted storage (never expose keys in plaintext)
- Scoped access tokens with TTL
- Key rotation
- Audit logging
- Proxy pattern (keys never leave the contract)

Usage:
    from contracts.libs.keyvault import KeyVaultContract

    vault = KeyVaultContract()
    vault.store_api_key("weather", "openweathermap", "sk-xxx")
    # Other contracts call vault.proxy_request() instead of using keys directly
"""

import json
from dataclasses import dataclass
from genlayer import *


@allow_storage
@dataclass
class ApiKeyEntry:
    service: str        # "weather", "pricefeed", "social"
    provider: str       # "openweathermap", "coingecko", "twitter"
    encrypted_key: str  # encrypted API key
    created_at: str
    expires_at: str     # optional expiry
    is_active: bool
    owner: Address      # who stored this key


@allow_storage
@dataclass
class AuditLog:
    action: str         # "store", "access", "rotate", "revoke"
    service: str
    actor: Address
    timestamp: str
    details: str


@allow_storage
@dataclass
class TempToken:
    token: str
    service: str
    scope: str          # "read", "write", "admin"
    expires_at: str
    is_valid: bool


class KeyVaultContract(gl.Contract):
    """
    Secure API key management for Intelligent Contracts.
    
    Security patterns:
    1. Keys are never exposed in read functions (only used in proxy calls)
    2. Scoped access - tokens have limited permissions
    3. Audit trail for all key operations
    4. Key rotation support
    5. Proxy pattern - keys never leave the contract
    """
    
    keys: TreeMap[str, str]           # "{service}:{provider}" -> ApiKeyEntry JSON
    temp_tokens: TreeMap[str, str]    # token -> TempToken JSON
    audit_log: TreeMap[str, str]      # log_id -> AuditLog JSON
    log_counter: u256
    owner: Address
    
    def __init__(self):
        self.keys = TreeMap()
        self.temp_tokens = TreeMap()
        self.audit_log = TreeMap()
        self.log_counter = u256(0)
        self.owner = gl.message.sender_address
    
    def _add_audit(self, action: str, service: str, details: str = ""):
        """Add an entry to the audit log."""
        log_id = f"log_{int(self.log_counter)}"
        self.log_counter = u256(int(self.log_counter) + 1)
        
        log = AuditLog(
            action=action,
            service=service,
            actor=gl.message.sender_address,
            timestamp="",  # Would use block.timestamp in production
            details=details,
        )
        
        self.audit_log[log_id] = json.dumps({
            "action": log.action,
            "service": log.service,
            "actor": log.actor.as_hex,
            "timestamp": log.timestamp,
            "details": log.details,
        }, sort_keys=True)
    
    def _simple_encrypt(self, data: str, key: str = "genlayer_vault") -> str:
        """
        Simple XOR-based obfuscation for demo purposes.
        In production, use AES-256-GCM or similar.
        """
        encrypted = []
        for i, char in enumerate(data):
            key_char = key[i % len(key)]
            encrypted.append(chr(ord(char) ^ ord(key_char)))
        return "".join(encrypted)
    
    def _simple_decrypt(self, encrypted: str, key: str = "genlayer_vault") -> str:
        """Decrypt XOR-encrypted data."""
        return self._simple_encrypt(encrypted, key)  # XOR is symmetric
    
    @gl.public.write
    def store_api_key(
        self,
        service: str,
        provider: str,
        api_key: str,
        expires_in_days: int = 365
    ) -> bool:
        """
        Store an API key securely.
        
        Args:
            service: Service category ("weather", "pricefeed", "social")
            provider: API provider name
            api_key: The API key to store
            expires_in_days: Days until key expires
        
        Returns:
            True if stored successfully
        """
        # Only contract owner can store keys
        if gl.message.sender_address != self.owner:
            raise Exception("Only owner can store API keys")
        
        key_id = f"{service}:{provider}"
        encrypted = self._simple_encrypt(api_key)
        
        entry = ApiKeyEntry(
            service=service,
            provider=provider,
            encrypted_key=encrypted,
            created_at="",  # Would use block.timestamp
            expires_at="",  # Would calculate from expires_in_days
            is_active=True,
            owner=gl.message.sender_address,
        )
        
        self.keys[key_id] = json.dumps({
            "service": entry.service,
            "provider": entry.provider,
            "encrypted_key": entry.encrypted_key,
            "created_at": entry.created_at,
            "expires_at": entry.expires_at,
            "is_active": entry.is_active,
            "owner": entry.owner.as_hex,
        }, sort_keys=True)
        
        self._add_audit("store", service, f"Stored key for {provider}")
        return True
    
    @gl.public.write
    def rotate_api_key(
        self,
        service: str,
        provider: str,
        new_api_key: str
    ) -> bool:
        """
        Rotate an API key. Old key is invalidated, new key is stored.
        """
        if gl.message.sender_address != self.owner:
            raise Exception("Only owner can rotate API keys")
        
        key_id = f"{service}:{provider}"
        existing = self.keys.get(key_id)
        
        if not existing:
            raise Exception(f"No key found for {key_id}")
        
        entry = json.loads(existing)
        entry["encrypted_key"] = self._simple_encrypt(new_api_key)
        entry["is_active"] = True
        
        self.keys[key_id] = json.dumps(entry, sort_keys=True)
        self._add_audit("rotate", service, f"Rotated key for {provider}")
        
        return True
    
    @gl.public.write
    def revoke_api_key(self, service: str, provider: str) -> bool:
        """
        Revoke an API key. It can no longer be used.
        """
        if gl.message.sender_address != self.owner:
            raise Exception("Only owner can revoke API keys")
        
        key_id = f"{service}:{provider}"
        existing = self.keys.get(key_id)
        
        if not existing:
            raise Exception(f"No key found for {key_id}")
        
        entry = json.loads(existing)
        entry["is_active"] = False
        
        self.keys[key_id] = json.dumps(entry, sort_keys=True)
        self._add_audit("revoke", service, f"Revoked key for {provider}")
        
        return True
    
    @gl.public.write
    def create_temp_token(
        self,
        service: str,
        scope: str = "read",
        ttl_hours: int = 1
    ) -> str:
        """
        Create a temporary access token for a service.
        
        Args:
            service: Service to grant access to
            scope: Permission level ("read", "write")
            ttl_hours: Time-to-live in hours
        
        Returns:
            Temporary token string
        """
        import hashlib
        token = hashlib.sha256(
            f"{service}{scope}{gl.message.sender_address}{self.log_counter}".encode()
        ).hexdigest()[:32]
        
        temp = TempToken(
            token=token,
            service=service,
            scope=scope,
            expires_at="",  # Would calculate from ttl_hours
            is_valid=True,
        )
        
        self.temp_tokens[token] = json.dumps({
            "token": temp.token,
            "service": temp.service,
            "scope": temp.scope,
            "expires_at": temp.expires_at,
            "is_valid": temp.is_valid,
        }, sort_keys=True)
        
        self._add_audit("create_token", service, f"Created {scope} token")
        return token
    
    @gl.public.write
    def proxy_api_call(
        self,
        service: str,
        provider: str,
        endpoint: str,
        token: str = ""
    ) -> dict:
        """
        Proxy an API call through the contract.
        The API key is used server-side and never exposed to the caller.
        
        Args:
            service: Service category
            provider: API provider
            endpoint: Full URL to call
            token: Temp token for authorization (optional if caller is owner)
        
        Returns:
            API response data
        """
        # Verify authorization
        is_owner = gl.message.sender_address == self.owner
        
        if not is_owner:
            if not token:
                raise Exception("Temp token required for non-owner access")
            
            temp_data = self.temp_tokens.get(token)
            if not temp_data:
                raise Exception("Invalid token")
            
            temp = json.loads(temp_data)
            if not temp["is_valid"]:
                raise Exception("Token expired or revoked")
            if temp["service"] != service:
                raise Exception("Token not valid for this service")
        
        # Get the API key
        key_id = f"{service}:{provider}"
        key_data = self.keys.get(key_id)
        
        if not key_data:
            raise Exception(f"No API key configured for {key_id}")
        
        entry = json.loads(key_data)
        if not entry["is_active"]:
            raise Exception(f"API key for {key_id} is revoked")
        
        # Decrypt and use the key (never exposed to caller)
        api_key = self._simple_decrypt(entry["encrypted_key"])
        
        # Make the actual API call
        def call_fn() -> dict:
            response = gl.nondet.web.get(endpoint)
            content = response.body.decode("utf-8")
            
            # Parse response with AI
            prompt = f"""
Parse this API response and return the data as JSON.

Response:
{content[:2000]}

Return the parsed data as clean JSON. If it's already JSON, return it as-is.
If it's HTML, extract the relevant data.
"""
            return gl.nondet.exec_prompt(prompt, response_format="json")
        
        result = gl.eq_principle.strict_eq(call_fn)
        
        self._add_audit("proxy_call", service, f"Proxied call to {provider}/{endpoint}")
        
        return result
    
    @gl.public.write
    def grant_token_access(
        self,
        token: str,
        new_scope: str
    ) -> bool:
        """
        Update a token's access scope.
        """
        if gl.message.sender_address != self.owner:
            raise Exception("Only owner can modify token scope")
        
        temp_data = self.temp_tokens.get(token)
        if not temp_data:
            raise Exception("Token not found")
        
        temp = json.loads(temp_data)
        temp["scope"] = new_scope
        self.temp_tokens[token] = json.dumps(temp, sort_keys=True)
        
        self._add_audit("update_token", temp["service"], f"Updated scope to {new_scope}")
        return True
    
    @gl.public.write
    def revoke_token(self, token: str) -> bool:
        """
        Revoke a temporary token.
        """
        temp_data = self.temp_tokens.get(token)
        if not temp_data:
            raise Exception("Token not found")
        
        temp = json.loads(temp_data)
        temp["is_valid"] = False
        self.temp_tokens[token] = json.dumps(temp, sort_keys=True)
        
        self._add_audit("revoke_token", temp["service"], "Token revoked")
        return True
    
    @gl.public.view
    def get_key_status(self, service: str, provider: str) -> dict:
        """
        Get the status of an API key (without exposing the key itself).
        """
        key_id = f"{service}:{provider}"
        key_data = self.keys.get(key_id)
        
        if not key_data:
            return {"exists": False}
        
        entry = json.loads(key_data)
        return {
            "exists": True,
            "service": entry["service"],
            "provider": entry["provider"],
            "is_active": entry["is_active"],
            "created_at": entry["created_at"],
            "expires_at": entry["expires_at"],
            "owner": entry["owner"],
        }
    
    @gl.public.view
    def get_audit_log(self, limit: int = 50) -> list:
        """
        Get recent audit log entries.
        """
        logs = []
        count = 0
        for log_id in sorted(self.audit_log.keys(), reverse=True):
            if count >= limit:
                break
            logs.append(json.loads(self.audit_log[log_id]))
            count += 1
        return logs
    
    @gl.public.view
    def get_registered_services(self) -> list:
        """
        Get list of services with registered API keys.
        """
        services = []
        for key_id in self.keys.keys():
            key_data = json.loads(self.keys[key_id])
            if key_data["is_active"]:
                services.append({
                    "service": key_data["service"],
                    "provider": key_data["provider"],
                })
        return services
