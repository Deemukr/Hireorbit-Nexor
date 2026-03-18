import redis
import json
import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class RedisManager:
    """Manager for Redis Pub/Sub and Streams interaction."""
    
    def __init__(self, host=None, port=None, db=0):
        url = os.getenv("REDIS_URL")
        try:
            if url:
                self.redis = redis.from_url(url, decode_responses=True, socket_timeout=1.0)
            else:
                self.redis = redis.Redis(
                    host=host or os.getenv("REDIS_HOST", "localhost"),
                    port=port or int(os.getenv("REDIS_PORT", 6379)),
                    db=db,
                    decode_responses=True,
                    socket_timeout=1.0
                )
            self.redis.ping()
            self.is_mock = False
            logger.info("Connected to Redis successfully.")
        except (redis.ConnectionError, redis.TimeoutError):
            logger.warning("Redis connection failed/timed out. Using MockRedis.")
            self.redis = MockRedis()
            self.is_mock = True

    def publish(self, channel: str, message: Dict[str, Any]):
        """Publish a message to a channel."""
        self.redis.publish(channel, json.dumps(message))

    def subscribe(self, channel: str):
        """Subscribe to a channel and return a pubsub object."""
        ps = self.redis.pubsub()
        ps.subscribe(channel)
        return ps

    def hset(self, key: str, field: str, value: Any):
        """Set a hash field."""
        self.redis.hset(key, field, json.dumps(value) if isinstance(value, (dict, list)) else value)

    def hget(self, key: str, field: str) -> Optional[Any]:
        """Get a hash field."""
        val = self.redis.hget(key, field)
        if val and isinstance(val, str):
            try:
                return json.loads(val)
            except (json.JSONDecodeError, TypeError):
                return val
        return val

class MockRedis:
    """Fallback for when Redis is unavailable."""
    def __init__(self):
        self.data = {}
        self.pubsub_channels = {}

    def ping(self): return True
    
    def publish(self, channel, message):
        logger.info(f"[MockRedis] Publish to {channel}: {message}")
        return 1

    def hset(self, key, field, value):
        if key not in self.data: self.data[key] = {}
        self.data[key][field] = value
        return 1

    def hget(self, key, field):
        return self.data.get(key, {}).get(field)

    def hgetall(self, key):
        return self.data.get(key, {})

    def pubsub(self):
        return MockPubSub()

class MockPubSub:
    def subscribe(self, *args, **kwargs): pass
    def psubscribe(self, *args, **kwargs): pass
    def get_message(self, ignore_subscribe_messages=True): return None
    def listen(self): yield {"type": "subscribe", "channel": "mock", "data": 1}
