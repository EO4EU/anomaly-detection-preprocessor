import csv
import shutil
import os
import logging
from src.csv_processing import my_csv

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

def _delete_files(directory):
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        try:
            if os.path.isfile(file_path):
                os.remove(file_path)
                logger.info(f"Deleted {file_path}")
        except Exception as e:
            logger.warning(f"Failed to delete file {file_path}: {e}")

def _delete_directory(directory):
    try:
        shutil.rmtree(directory)
        logger.info(f"Directory '{directory}' successfully deleted.")
    except Exception as e:
        logger.warning(f"Failed to delete directory {directory}: {e}")

def handle_query_results(results:list, dir:str, output:str, column_name:str):
    """
    For each answer of the query create a CSV file with timestamp-value pairs. 
    The column is named after column_name parameter. Finally, merge all CSVs
    into one and save the result to the output file.

    Args:
        results     (list):  result list from prometheus query
        dir         (str):   directory to work within
        output      (str):   file to save work
        column_name (str):   name of csv column
    """
    if not os.path.exists(dir):
       os.makedirs(dir)
    _delete_files(dir)

    # creating as many CSVs as the length of results list: len(results) CSV files
    count = 1
    for result in results:
        data = result['values']
        info = result['metric']
        if info is None or len(info) != 1:                           # may change in the future
            data = [['Time', f"{column_name}{count}"]] + data
        else:
            column = f"{column_name}/"
            keys = list(info.keys())
            first = True
            for key in keys:
                if first is True:
                    column += key + ':' + info[key] 
                    first = False
                else:
                    column += '/' + key + ':' + info[key] 
            data = [['Time', column]] + data                         
        filename = f"{dir}/{column_name}{count}.csv"           # filename for CSV file
        with open(filename, mode='w', newline='') as file:     # writing the list of lists to a CSV file
            writer = csv.writer(file)
            writer.writerows(data)
        count += 1
        logger.info(f"CSV file '{filename}' has been created successfully.")

    # turn unix-time values to datetime format in 'Time' column of all CSVs
    count -= 1
    for i in range(0, count):
        filename = f"{dir}/{column_name}{i+1}.csv"
        my_csv.convert_to_date_unix_time_column(filename, 'Time', filename)   

    # merging all CSVs into one. The new CSV is named after the output parameter
    filename = f"{dir}/{column_name}1.csv"
    shutil.copy(filename, output)
    for i in range(1, count):                                                  # could make conversion to datetime format and merging a single step
        filename = f"{dir}/{column_name}{i+1}.csv"
        my_csv.merge_multiple_csv([output, filename], 'Time', output)
        
    my_csv.remove_duplicates_csv(output, 'Time', output)
    my_csv.sort_csv(output, 'Time', output)

    _delete_directory(dir)
