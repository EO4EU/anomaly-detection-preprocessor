from src.prometheus.prom import Prometheus
from src.csv_processing import my_csv
from datetime import datetime, timedelta
import calendar
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

def _month_handling(prometheus: Prometheus, month:int, year:int, column_names:list[str], user_queries:list[str], workdir:str, step:str, target:str, result_list:list):
    """
    Given a month and a list of PromQL queries, have them all collected in a single CSV file
    """
    months = []
    month_name = calendar.month_name[month]
    for column_name, user_query in zip(column_names, user_queries):
        dir = f"{workdir}/{column_name}"
        if prometheus.get_metrics_month(target, user_query, step, dir, year, month, column_name) == 1:
            months.append(f"{dir}/{month_name}_{year}.csv")
    if months != []:
        output = f"{workdir}/Total_{month_name}_{year}.csv"
        my_csv.merge_multiple_csv(months, 'Time', output)
        my_csv.remove_duplicates_csv(output, 'Time', output)
        my_csv.sort_csv(output, 'Time', output)
        result_list.append(output)

def month_collection_csv(prometheus: Prometheus, m1:int, y1:int, m2:int, y2:int, column_names:list[str], user_queries:list[str], workdir:str, step:str, target:str, drop_nan:bool=False) -> str:
    """
    Given a month range (1 year maximum) and some promQL queries, save to CSV all the data.
    The CSV is named Total.csv and is saved inside workdir directory
    """
    if (m1 < 1 or m1 >12) or (m2 < 1 or m2 > 12) or (y1 > y2):
        raise Exception('Invalid input argumements')
    
    result_list = []  # list containing the paths of monthly CSVs
    if (y1 < y2):
        for month in range(m1, 13):
            _month_handling(prometheus, month, y1, column_names, user_queries, workdir, step, target, result_list)
        for month in range(1, m2+1):
            _month_handling(prometheus, month, y2, column_names, user_queries, workdir, step, target, result_list)          
    else:
        for month in range(m1, m2+1):
            _month_handling(prometheus, month, y1, column_names, user_queries, workdir, step, target, result_list)   

    if result_list == []:     
        raise Exception(f'No metrics received between {m1}/{y1} and {m2}/{y2}')

    # append all month CSVs one after the other
    output = f"{workdir}/Total.csv"
    my_csv.append_multiple_csv(result_list, output)           # should delete all files inside result_list and their corresponding directories
    my_csv.remove_duplicates_csv(output, 'Time', output)
    my_csv.sort_csv(output, 'Time', output)

    if drop_nan == True:
        my_csv.drop_nan_csv(output)

    return output

def range_collection_csv(prometheus: Prometheus, minutes: int, column_names:list[str], user_queries:list[str], workdir:str, step:str, target:str, drop_nan:bool=False) -> str:
    """
    Given some minutes acting as a time range and some promQL queries, save to a CSV all the data.
    The CSV is named Total_recent.csv and is saved inside workdir directory.
    """
    if minutes < 0:
        raise Exception('Minutes must be a positive integer')
    
    current_datetime = datetime.now()
    prior_datetime = current_datetime - timedelta(minutes=minutes)

    result_list = []
    for column_name, user_query in zip(column_names, user_queries):
        dir = f"{workdir}/{column_name}"
        if prometheus.get_metrics_range(target, user_query, step, dir, prior_datetime, current_datetime, column_name) == 1:
            result_list.append(f"{dir}/recent_metrics.csv")

    if result_list == []:
        raise Exception(f'No metrics received in the past {minutes} minutes')

    # merge all CSVs (one CSV for each query) into one. The new CSV is named Total_recent.csv
    output = f"{workdir}/Total_recent.csv"
    my_csv.merge_multiple_csv(result_list, 'Time', output)
    my_csv.remove_duplicates_csv(output, 'Time', output)
    my_csv.sort_csv(output, 'Time', output)

    if drop_nan == True:
        my_csv.drop_nan_csv(output)
    
    return output