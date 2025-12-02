import pandas as pd
import logging
import re
import warnings

warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

"""
Functions that manipulate CSVs 
"""

def merge_multiple_csv(csv_files:list, common_column:str, output_csv:str):
    merged_df = pd.read_csv(csv_files[0])
    for file in csv_files[1:]:
        current_df = pd.read_csv(file)
        merged_df = pd.merge(merged_df, current_df, on=common_column, how='outer')  # outer preserves NaN values in dataframe. If inner is used then all rows with NaN are erased
    merged_df.to_csv(output_csv, index=False)


def remove_column_csv(input_csv:str, output_csv:str, column_to_remove:str):
    df = pd.read_csv(input_csv)
    df = df.drop(column_to_remove, axis=1)
    df.to_csv(output_csv, index=False)


def remove_duplicates_csv(input_csv:str, column_name:str, output_csv:str):
    df = pd.read_csv(input_csv)
    df.drop_duplicates(subset=[column_name], keep='first', inplace=True)
    df.to_csv(output_csv, index=False)


def append_csv(source_csv:str, target_csv:str, output_file:str):
    source_df = pd.read_csv(source_csv)
    target_df = pd.read_csv(target_csv)
    combined_df = pd.concat([source_df, target_df], ignore_index=True)
    combined_df.to_csv(output_file, index=False)    


def convert_to_date_string_column(csv_file:str, column_name:str, output_file:str):
    df = pd.read_csv(csv_file)
    df[column_name] = pd.to_datetime(df[column_name], utc=True)
    df.to_csv(output_file, index=False)


def convert_to_date_unix_time_column(csv_file:str, column_name:str, output_file:str):
    df = pd.read_csv(csv_file)
    df[column_name] = pd.to_datetime(df[column_name], utc=True, unit='s')
    df.to_csv(output_file, index=False)


def sort_csv(csv_file:str, sort_column:str, output_file:str):
    df = pd.read_csv(csv_file)
    df = df.sort_values(by=sort_column)
    df.to_csv(output_file, index=False)

def sort_columns_csv(csv_file:str, output_file:str):
    df = pd.read_csv(csv_file)
    df = df[sorted(df.columns)]
    df.to_csv(output_file, index=False)

def append_multiple_csv(files:list, output_file:str):
    all_data = pd.DataFrame()
    for file in files:
        df = pd.read_csv(file)
        all_data = pd.concat([all_data, df], ignore_index=True)
    all_data.to_csv(output_file, index=False)


def drop_nan_csv(csv_file:str):
    df = pd.read_csv(csv_file)
    df = df.dropna()
    df.to_csv(csv_file, index=False)


def fill_nan_csv(input_file:str, value):
    df = pd.read_csv(input_file)
    df = df.fillna(value)
    df.to_csv(input_file, index=False)


def sum_columns(input_file:str, column_list:list, regex_list:list, output_file:str, drop_nan:bool=True):
    df = pd.read_csv(input_file)
    columns = list(df.columns)
    temp = column_list.copy()
    for regex, columns_name in zip(regex_list, column_list):
        columns_to_add = []
        for column in columns:
            if re.match(regex, column):
                columns_to_add.append(column)
        if columns_to_add == []:
            temp.remove(columns_name)
        else:
            df[columns_name] = df[columns_to_add].sum(axis=1) / (len(columns_to_add) - df[columns_to_add].isna().sum(axis=1))
    new_df = df[['Time']+temp].copy()
    if drop_nan is True:
        new_df = new_df.dropna(axis=0)
    new_df.to_csv(output_file, index=False)

def align_csv_columns(file1:str, file2:str, output_file1:str, output_file2:str):
    df1 = pd.read_csv(file1)
    df2 = pd.read_csv(file2)
    missing_in_file2 = [col for col in df1.columns if col not in df2.columns]
    missing_in_file1 = [col for col in df2.columns if col not in df1.columns]
    for col in missing_in_file2:
        df2[col] = 0
    for col in missing_in_file1:
        df1[col] = 0
    df1 = df1[sorted(df1.columns)]
    df2 = df2[sorted(df2.columns)]
    df1.to_csv(output_file1, index=False)
    df2.to_csv(output_file2, index=False)