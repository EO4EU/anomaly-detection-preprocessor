import os

PROMETHEUS_URL = os.getenv("PROMETHEUS")
SOURCE = os.getenv('COMPONENT')
WRITING_KAFKA = os.getenv('KAFKA_OUTPUT')
READING_KAFKA = os.getenv('KAFKA_INPUT')


