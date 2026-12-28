"""Bounded local cache or optional shared Redis cache, and low-cardinality telemetry."""
import hashlib
import json
import logging
import os
import threading
import time
import uuid

import redis
from fastapi.encoders import jsonable_encoder
from prometheus_client import Counter, Histogram

requests = Counter("travel_requests", "API requests", ["route", "status"])
duration = Histogram("travel_request_seconds", "Time until response headers", ["route"])
cache_events = Counter("travel_cache", "Cache events", ["result"])
log = logging.getLogger("uvicorn.error")
TTL = 120
LIMIT = 128
MAX_BYTES = 2_000_000


class ResponseCache:
    def __init__(self, url=None):
        self.lock = threading.Lock()
        self.entries = {}
        self.epoch = 0
        self.namespace = os.getenv("CACHE_NAMESPACE", "travel-v1") + ":"
        self.shared = redis.Redis.from_url(url, socket_timeout=0.4, socket_connect_timeout=0.4) if url else None

    def lookup(self, key):
        # A fill can only publish into the generation it read before the database query.
        if self.shared:
            try:
                marker = self.namespace + "version"
                epoch = self.shared.get(marker)
                if not epoch:
                    self.shared.set(marker, uuid.uuid4().hex, nx=True)
                    epoch = self.shared.get(marker)
                if not epoch:
                    return None, None
                token = self.namespace + epoch.decode() + ":" + hashlib.sha256(key.encode()).hexdigest()
                raw = self.shared.get(token)
                value = json.loads(raw) if raw else None
            except (redis.RedisError, ValueError):
                cache_events.labels("error").inc()
                return None, None
        else:
            with self.lock:
                now = time.monotonic()
                for old, (expiry, _) in list(self.entries.items()):
                    if expiry <= now:
                        del self.entries[old]
                token = (self.epoch, key)
                value = self.entries.get(key, (0, None))[1]
        cache_events.labels("miss" if value is None else "hit").inc()
        return token, value

    def put(self, token, value):
        if token is None:
            return
        raw = json.dumps(jsonable_encoder(value), separators=(",", ":")).encode()
        if len(raw) > MAX_BYTES:
            return
        if self.shared:
            try:
                self.shared.setex(token, TTL, raw)
            except redis.RedisError:
                cache_events.labels("error").inc()
        else:
            epoch, key = token
            with self.lock:
                if epoch != self.epoch:
                    return
                if len(self.entries) >= LIMIT:
                    del self.entries[next(iter(self.entries))]
                self.entries[key] = (time.monotonic() + TTL, value)

    def clear(self):
        if self.shared:
            try:
                self.shared.set(self.namespace + "version", uuid.uuid4().hex)
            except redis.RedisError:
                cache_events.labels("error").inc()
                log.warning("Cache invalidation unavailable; entries expire within 120 seconds")
        else:
            with self.lock:
                self.epoch += 1
                self.entries.clear()


def permit_login(client, ip, window, maximum):
    """Use Redis time so the rolling window is consistent across replicas."""
    key = os.getenv("CACHE_NAMESPACE", "travel-v1") + ":login:" + hashlib.sha256(ip.encode()).hexdigest()
    return client.eval("""
        local now = redis.call('TIME')
        local stamp = tonumber(now[1]) + tonumber(now[2]) / 1000000
        redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', stamp - tonumber(ARGV[1]))
        if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
        redis.call('ZADD', KEYS[1], stamp, ARGV[3])
        redis.call('EXPIRE', KEYS[1], ARGV[1])
        return 1
    """, 1, key, window, maximum, uuid.uuid4().hex)
