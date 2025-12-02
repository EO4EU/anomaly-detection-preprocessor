import logging
from confluent_kafka import Producer

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class KafkaProducer:
    def __init__(self, topic: str, config: dict):
        self._topic = topic
        self.producer = Producer(config)

    def set_topic(self, topic: str):
        self._topic = topic

    def send_message(self, key: str, msg: str):
        def _acked(err, msg):
            if err is not None:
                logger.error(f"Failed to deliver message: {str(msg)}: {str(err)}")
                raise Exception
            else:
                logger.info(
                    f"Message produced: {str(msg.value())} on topic {self._topic}"
                )

        self.producer.produce(self._topic, key=key, value=msg, callback=_acked)
        self.producer.flush()
