import logging
import json
from typing import List
from confluent_kafka import Consumer

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

class KafkaConsumer:
    def __init__(self, topics: List[str], config: dict, handler):
        self.consumer = Consumer(config)
        self.topics = topics
        self.handler = handler

    def consume(self):
        try:
            self.consumer.subscribe(self.topics)
            while True:
                msg = self.consumer.poll(timeout=5.0)
                if msg is None:
                    continue
                if msg.error():
                    continue
                else:
                    decoded_msg = json.loads(msg.value().decode("utf-8"))
                    logger.info(
                        f"New message received from topic {msg.topic()}"
                    )
                    self.handler(decoded_msg)
        finally:
            logger.warning("Failed to connect to Kafka!")
            self.consumer.close()
