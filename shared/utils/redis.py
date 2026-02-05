import json
import pickle
from typing import Any, Optional, Union
import redis.asyncio as redis
from datetime import timedelta
import os

class RedisClient:
    """Async Redis client wrapper for caching and session management."""
    
    def __init__(self):
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._client = None
    
    async def connect(self):
        """Initialize Redis connection."""
        if self._client is None:
            self._client = await redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=False,  # We'll handle encoding ourselves
                max_connections=20,
                retry_on_timeout=True,
            )
    
    async def disconnect(self):
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None
    
    @property
    def client(self):
        """Get Redis client, connecting if necessary."""
        if self._client is None:
            raise RuntimeError("Redis client not connected. Call connect() first.")
        return self._client
    
    async def set(
        self,
        key: str,
        value: Any,
        expire: Optional[Union[int, timedelta]] = None,
        serialize: bool = True
    ) -> bool:
        """Set a key-value pair in Redis."""
        await self.connect()
        
        if serialize:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, default=str)
            elif not isinstance(value, (str, bytes)):
                value = str(value)
        
        if isinstance(expire, timedelta):
            expire = int(expire.total_seconds())
        
        return await self.client.set(key, value, ex=expire)
    
    async def get(
        self,
        key: str,
        deserialize: bool = True,
        default: Any = None
    ) -> Any:
        """Get a value from Redis."""
        await self.connect()
        
        value = await self.client.get(key)
        if value is None:
            return default
        
        if deserialize:
            try:
                # Try JSON deserialization first
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                # If not JSON, return as string
                return value.decode('utf-8') if isinstance(value, bytes) else value
        
        return value
    
    async def delete(self, *keys: str) -> int:
        """Delete one or more keys."""
        await self.connect()
        return await self.client.delete(*keys)
    
    async def exists(self, key: str) -> bool:
        """Check if a key exists."""
        await self.connect()
        return await self.client.exists(key) > 0
    
    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration on a key."""
        await self.connect()
        return await self.client.expire(key, seconds)
    
    async def ttl(self, key: str) -> int:
        """Get time to live for a key."""
        await self.connect()
        return await self.client.ttl(key)
    
    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment a numeric value."""
        await self.connect()
        return await self.client.incrby(key, amount)
    
    async def decr(self, key: str, amount: int = 1) -> int:
        """Decrement a numeric value."""
        await self.connect()
        return await self.client.decrby(key, amount)
    
    async def hset(self, name: str, mapping: dict, expire: Optional[int] = None) -> int:
        """Set hash fields."""
        await self.connect()
        
        # Convert all values to strings
        str_mapping = {k: str(v) for k, v in mapping.items()}
        result = await self.client.hset(name, mapping=str_mapping)
        
        if expire:
            await self.client.expire(name, expire)
        
        return result
    
    async def hget(self, name: str, key: str) -> Optional[str]:
        """Get hash field."""
        await self.connect()
        value = await self.client.hget(name, key)
        return value.decode('utf-8') if value else None
    
    async def hgetall(self, name: str) -> dict:
        """Get all hash fields."""
        await self.connect()
        result = await self.client.hgetall(name)
        return {k.decode('utf-8'): v.decode('utf-8') for k, v in result.items()}
    
    async def lpush(self, name: str, *values: Any) -> int:
        """Push values to the left of a list."""
        await self.connect()
        str_values = [str(v) for v in values]
        return await self.client.lpush(name, *str_values)
    
    async def rpush(self, name: str, *values: Any) -> int:
        """Push values to the right of a list."""
        await self.connect()
        str_values = [str(v) for v in values]
        return await self.client.rpush(name, *str_values)
    
    async def lrange(self, name: str, start: int = 0, end: int = -1) -> list:
        """Get range of list elements."""
        await self.connect()
        result = await self.client.lrange(name, start, end)
        return [v.decode('utf-8') for v in result]
    
    async def lpop(self, name: str) -> Optional[str]:
        """Pop left element from list."""
        await self.connect()
        value = await self.client.lpop(name)
        return value.decode('utf-8') if value else None
    
    async def rpop(self, name: str) -> Optional[str]:
        """Pop right element from list."""
        await self.connect()
        value = await self.client.rpop(name)
        return value.decode('utf-8') if value else None

# Global Redis client instance
redis_client = RedisClient()

# Cache key prefixes
CACHE_KEYS = {
    "USER_SESSION": "session:user:",
    "USER_PROFILE": "profile:user:",
    "APPOINTMENT": "appointment:",
    "PATIENT": "patient:",
    "DOCTOR": "doctor:",
    "MEDICATION": "medication:",
    "LAB_RESULT": "lab_result:",
    "BILLING": "billing:",
    "INVENTORY": "inventory:",
    "ADMISSION": "admission:",
    "RATE_LIMIT": "rate_limit:",
    "API_CACHE": "api_cache:",
}

async def cache_user_session(user_id: int, session_data: dict, expire_hours: int = 24) -> bool:
    """Cache user session data."""
    key = f"{CACHE_KEYS['USER_SESSION']}{user_id}"
    return await redis_client.set(key, session_data, expire=timedelta(hours=expire_hours))

async def get_user_session(user_id: int) -> Optional[dict]:
    """Get cached user session data."""
    key = f"{CACHE_KEYS['USER_SESSION']}{user_id}"
    return await redis_client.get(key)

async def invalidate_user_session(user_id: int) -> bool:
    """Invalidate user session."""
    key = f"{CACHE_KEYS['USER_SESSION']}{user_id}"
    return await redis_client.delete(key) > 0

async def cache_api_response(key: str, data: Any, expire_minutes: int = 5) -> bool:
    """Cache API response."""
    cache_key = f"{CACHE_KEYS['API_CACHE']}{key}"
    return await redis_client.set(cache_key, data, expire=timedelta(minutes=expire_minutes))

async def get_cached_api_response(key: str) -> Optional[Any]:
    """Get cached API response."""
    cache_key = f"{CACHE_KEYS['API_CACHE']}{key}"
    return await redis_client.get(cache_key)

async def rate_limit_check(identifier: str, limit: int, window_seconds: int) -> bool:
    """Check rate limit for a given identifier."""
    key = f"{CACHE_KEYS['RATE_LIMIT']}{identifier}"
    
    # Get current count
    current_count = await redis_client.get(key, deserialize=False, default=0)
    current_count = int(current_count) if current_count else 0
    
    if current_count >= limit:
        return False
    
    # Increment counter
    await redis_client.incr(key)
    
    # Set expiration if this is the first request in the window
    if current_count == 0:
        await redis_client.expire(key, window_seconds)
    
    return True
