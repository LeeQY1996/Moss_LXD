import json
import threading
from app.utils.redis_client import get_redis_client

class RedisPubSub:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance

    def _init(self):
        self.redis_client = get_redis_client()
        self.pubsub = self.redis_client.pubsub()
        self.subscribers = []
        self._thread = None
        self._running = False

    def publish(self, channel: str, message: dict):
        self.redis_client.publish(channel, json.dumps(message))

    def subscribe(self, callback):
        self.subscribers.append(callback)
        if not self._running:
            self._start()

    def _start(self):
        self._running = True
        self.pubsub.subscribe("ws:broadcast")
        self._thread = threading.Thread(target=self._listen, daemon=True)
        self._thread.start()

    def _listen(self):
        for message in self.pubsub.listen():
            if not self._running:
                break
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    for cb in self.subscribers:
                        cb(data)
                except Exception:
                    pass

    def stop(self):
        self._running = False
        self.pubsub.unsubscribe()
        if self._thread:
            self._thread.join(timeout=1)

redis_pubsub = RedisPubSub()

def publish_event(event_type: str, payload: dict):
    redis_pubsub.publish("ws:broadcast", {"type": event_type, "payload": payload})
