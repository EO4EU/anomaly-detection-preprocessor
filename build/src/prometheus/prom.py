import logging
from prometheus_api_client import PrometheusConnect
from src.csv_processing import my_csv
from src.csv_processing import handler
from datetime import datetime, timedelta
import shutil
import os
import calendar

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

class Prometheus:
    def get_metrics_month(self, target:str, query:str, step:str, dir:str, year:int, month:int, column_name:str):
        """
        Given a promQL query, save CSVs for each day of the given month. Finally merge them all into
        one CSV file (the CSV is named after the given month)

        Args:
            target      (str): http address of prometheus
            query       (str): promQL query
            step        (str): time step in seconds, minutes, etc.
            dir         (str): directory to work within.
            year        (int)
            month       (int)
            column_name (str): name of column in csv. The other column is 'Time'

        Returns:
            zero if no metrics were available and one otherwise
        """
        if os.path.exists(dir) and os.path.isdir(dir):
            pass
        else:
            os.makedirs(dir)
        prom = PrometheusConnect(url=target, disable_ssl=True)

        current_date = datetime(year, month, 1)                       
        next_month = current_date.replace(day=28) + timedelta(days=4)  # ensure we reach next month
        last_day = next_month - timedelta(days=next_month.day)         
        
        count = 0                              # days that had available metrics
        while current_date <= last_day:        # iterate through each day of the month
            previous_date = current_date
            current_date += timedelta(days=1)
            data = prom.custom_query_range(query=query, start_time=previous_date, end_time=current_date, step=step)
            if data == []:
                continue
            count += 1
            filename = f"{dir}/day{count}.csv"
            handler.handle_query_results(data, f"{dir}/handler-work-dir", filename, column_name)

        if count == 0:
            logger.info(f'No metrics were received during {month}/{year}')
            return 0

        # append all CSVs into one 
        month_name = calendar.month_name[month]
        output = f"{dir}/{month_name}_{year}.csv"
        filename = f"{dir}/day1.csv"
        shutil.copy(filename, output)
        os.remove(filename)
        for i in range(1, count):
            filename = f"{dir}/day{i+1}.csv"
            my_csv.append_multiple_csv([output, filename], output)
            os.remove(filename)

        my_csv.remove_duplicates_csv(output, 'Time', output)
        my_csv.sort_csv(output, 'Time', output)

        return 1

    def get_metrics_range(self, target:str, query:str, step:str, dir:str, start:datetime, end:datetime, column_name:str):
        """
        Given a promQL query, save a CSV for metrics in the given range (the CSV is named recent_metrics.csv)

        Args:
            target      (str):      http address of prometheus
            query       (str):      promQL query
            step        (str):      time step in seconds, minutes, etc.
            dir         (str):      directory to work within.
            start       (datetime)
            end         (datetime)
            column_name (str):      name of value column in csv. The other column is 'Time' column
        
        Returns:
            zero if no metrics were available and one otherwise
        """

        if os.path.exists(dir) and os.path.isdir(dir):
            pass
        else:
            os.makedirs(dir)
        prom = PrometheusConnect(url=target, disable_ssl=True)

        data = prom.custom_query_range(query=query, start_time=start, end_time=end, step=step)
        if data == []:
            logger.info('No metrics were recieved in the specified time range')
            return 0

        filename = f"{dir}/recent_metrics.csv"
        handler.handle_query_results(data, f"{dir}/handler-work-dir", filename, column_name)

        return 1
    
    def get_all_metrics(self, target):
        prom = PrometheusConnect(url=target, disable_ssl=True)
        return prom.all_metrics()

