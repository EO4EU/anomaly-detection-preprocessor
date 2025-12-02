import logging
import requests
from src.prometheus.prom import Prometheus
from src.csv_processing import collection
from src.csv_processing import my_csv
import pandas as pd

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def get_metric_types(target:str) -> dict:
    """
    For each Prometheus cAdvisor container metric get the type (counter or gauge) of each metric.
    Return a dict that maps metric mames to their respective type
    """
    response = requests.get(f"{target}/api/v1/targets/metadata")
    if response.status_code == 200:
        metadata = response.json()['data']
        metric_types = {}
        for metric_metadata in metadata:
            metric_name = metric_metadata['metric']
            metric_type = metric_metadata['type']
            if metric_name.startswith('container'):
                metric_types[metric_name] = metric_type
        return metric_types
    else:
        raise

def get_metrics_and_queries(counters:list, gauges:list, namespace:str, pods_regex:str) -> tuple[list, list]:
    """
    For each metric (counter or gauge) craft the appropriate PromQL query
    """
    metrics = []
    queries = []
    for metric in (counters + gauges):
        metrics.append(metric)
        if metric in counters:
            queries.append(f'sum by (pod) (rate({metric}{{namespace="{namespace}",pod=~"{pods_regex}"}}[5m]))')
        elif metric in gauges:
            queries.append(f'sum by (pod) ({metric}{{namespace="{namespace}",pod=~"{pods_regex}"}})')
    return metrics, queries

def group_columns(dataset:str, metrics:list, pod_list:list, drop_nan:bool=True):
    """
    Group all metrics that are share the same pod name (i.e. metrics of pod replicas from the same deployment)
    """
    column_list = []
    regex_list = []
    for metric in metrics:
        for pod in pod_list:
            column_list.append(metric+'/'+pod)
            regex_list.append(metric+'.*'+pod+'.*')
    my_csv.sum_columns(dataset, column_list, regex_list, dataset, drop_nan=drop_nan)

def get_regex_metrics(pod_list:list):
    """
    Create a regex that contains all given pods
    """
    regex = ''
    for pod in pod_list:
        regex += pod + '.*|'
    return regex[:-1]

def gather_training_datasets(prometheus:Prometheus, counters:list, gauges:list, target:str, namespace:str, microservice_name:str, pod_list:list, month1:int, year1:int, month2:int, year2:int, step:str):
    pods = get_regex_metrics(pod_list)
    metrics, queries = get_metrics_and_queries(counters, gauges, namespace, pods)
    logger.info(metrics)
    logger.info(queries)
    try:
        logger.info('Collecting datasets')
        dataset = collection.month_collection_csv(prometheus, month1, year1, month2, year2, metrics, queries, f'{namespace}-{microservice_name}', step, target, drop_nan=False)
        pd.read_csv(dataset)   # just for debugging (check if file exists)
    except Exception as e:
        raise e
    logger.info('Grouping datasets...')
    group_columns(dataset, metrics, pod_list, drop_nan=False)
    my_csv.fill_nan_csv(dataset, 0)      # fill with zero all NaN values
    my_csv.sort_columns_csv(dataset, dataset)
    return (namespace, microservice_name, pod_list, dataset)

def gather_prediction_datasets(prometheus:Prometheus, counters:list, gauges:list, target:str, namespace:str, microservice_name:str, pod_list:list, minutes:int, step:str):
    # Collect latest data
    try:
        pods = get_regex_metrics(pod_list)
        metrics, queries = get_metrics_and_queries(counters, gauges, namespace, pods)
        logger.info(metrics)
        logger.info(queries)
        dataset = collection.range_collection_csv(prometheus, minutes, metrics, queries, f'{namespace}-{microservice_name}', step, target, drop_nan=False)
        pd.read_csv(dataset)   # just for debugging (check if file exists)
    except Exception as e:
        logger.critical(e)
        return (namespace, microservice_name, pod_list, None)

    # Process datasets
    try:
        group_columns(dataset, metrics, pod_list, drop_nan=False)
        my_csv.fill_nan_csv(dataset, 0)
    except Exception as e:
        logger.critical(e)
        return (namespace, microservice_name, pod_list, None)
    
    return (namespace, microservice_name, pod_list, dataset)
    
