import os
from src.configs.config import SOURCE

bootstrap = os.getenv("KAFKA_INTERNAL_BOOTSTRAP_SERVERS")

CONFIG_KAFKA_CONSUMER = {
    "bootstrap.servers": bootstrap,
    "client.id": SOURCE,
    "group.id": SOURCE,
    "api.version.fallback.ms": 0,
    "enable.auto.commit": False,
    "auto.offset.reset": "latest",
}

CONFIG_KAFKA_PRODUCER = {
    "bootstrap.servers": bootstrap,
    "client.id": SOURCE,
    "api.version.fallback.ms": 0,
}