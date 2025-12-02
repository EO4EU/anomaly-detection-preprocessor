import logging
import os
import time
import json
from datetime import datetime
from src.prometheus.prom import Prometheus
from src.configs import config
from src.preprocessor import utils
from src.csv_processing import my_csv
from src.comms.kafka_producer import KafkaProducer
from src.comms.configurations import CONFIG_KAFKA_PRODUCER
import json
import pandas as pd
import zlib

from src.s3_storage.s3 import s3_driver, s3_dir
from pathlib import Path

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

target = config.PROMETHEUS_URL
producer = KafkaProducer(config.WRITING_KAFKA, CONFIG_KAFKA_PRODUCER)

def sort_check(latest_dataset:str, training_dataset:str):
    """
    Get two datasets and check whether they share the same columns.
    If not, align their columns and return 1.
    """
    training_columns = list(pd.read_csv(training_dataset).columns)
    my_csv.align_csv_columns(latest_dataset, training_dataset, latest_dataset, training_dataset)
    new_training_columns = list(pd.read_csv(training_dataset).columns)
    if training_columns != new_training_columns:  # training columns changed after alignment
        return 1
    return 0

def get_data(dataset:str):
    """
    Turn into string the last row of the given dataset.
    Used to send via Kafka the latest metrics for evaluation
    """
    df = pd.read_csv(dataset)
    row = df.tail(1)
    row_dict = row.to_dict(orient='records')[0]
    row_str = json.dumps(row_dict)
    return row_str

def create_msg(namespace:str, name:str, mode:int, data:str='', s3_location:str=''):
    """
    Create the message that will be sent to Kafka
    """
    msg = {
        'source': config.SOURCE,
        'namespace': namespace,
        'name': name,
        'mode': mode,
        'data': data,
        's3_location': s3_location
    }
    msg_str = json.dumps(msg).encode('utf-8')
    return zlib.compress(msg_str)
       
def run():
    current_directory = os.getcwd()
    logger.info(f"The current working directory is: {current_directory}")
    logger.info(config.SOURCE)
    logger.info(f'Prometheus URL: {config.PROMETHEUS_URL}')

    counters = []
    gauges = []
    prometheus = Prometheus()

    # Getting metrics and their type (i.e. counter or gauge). Histograms and summaries are excluded.
    try:
        metric_types = utils.get_metric_types(target)
        for metric_name, metric_type in metric_types.items():
            if metric_type == 'counter':
                counters.append(metric_name)
            elif metric_type == 'gauge':
                gauges.append(metric_name)
    except:
        raise Exception('Could not make contact with Prometheus API')

    # Getting the configuration from the environmental variables
    namespace = os.getenv("NAMESPACE")
    microservice_name = os.getenv("NAME")
    pod_list = json.loads(os.getenv("PODS"))
    step = os.getenv('STEP')
    minutes = int(os.getenv('MINUTES'))
    interval = int(os.getenv('INTERVAL'))
    date1 = datetime.strptime(os.getenv('DATE_START'), '%Y-%m')
    date2 = datetime.strptime(os.getenv('DATE_END'), '%Y-%m')

    logger.info(pod_list)
    logger.info(namespace)
    logger.info(microservice_name)

    # Gathering training dataset for the microservice
    start = time.time()
    data = (counters, gauges, target, namespace, microservice_name, pod_list, date1.month, date1.year, date2.month, date2.year, step)
    namespace, name, _, training_dataset = utils.gather_training_datasets(prometheus, *data) 
    logger.info(f'Gathering training datasets: {round(time.time() - start, 4)} seconds')

    # Uploading dataset to s3 and sending message to next component
    s3_location = f'{s3_dir}/{training_dataset}'
    s3_driver.upload(Path(training_dataset), Path(s3_location))  # upload to s3 bucket
    logger.info("Uploaded dataset to s3 bucket!")
    msg = create_msg(namespace=namespace, name=name, mode=1, s3_location=s3_location)
    producer.send_message(config.SOURCE, msg)

    # Collect data at a given interval (measured in seconds)
    while True:
        start = time.time()
        data = (counters, gauges, target, namespace, microservice_name, pod_list, minutes, step)
        namespace, name, _, dataset = utils.gather_prediction_datasets(prometheus, *data)
        logger.info(f'Gathering data: {round(time.time() - start, 4)} seconds')
        logger.info(f'Next update in {interval/60} minutes')

        # Send message along with data to next component
        if dataset is not None:
            if sort_check(dataset, training_dataset) == 1:  # re-upload training dataset due to column change
                s3_location = f'{s3_dir}/{training_dataset}'
                s3_driver.upload(Path(training_dataset), Path(s3_location))  # upload to s3 bucket
                logger.info("Uploaded dataset to s3 bucket again due to column alignment change")
                msg = create_msg(namespace=namespace, name=name, mode=1, s3_location=s3_location)
                producer.send_message(config.SOURCE, msg)
            msg = create_msg(namespace=namespace, name=name, mode=2, data=get_data(dataset))
            producer.send_message(config.SOURCE, msg)

        time.sleep(interval)

if __name__ == "__main__":
    run()

