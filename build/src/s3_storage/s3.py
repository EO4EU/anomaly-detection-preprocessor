import os
from src.s3_storage.s3_config import BOTO_CONFIG
from eo4eu_data_utils.stream import S3Driver

s3_bucket = os.getenv('S3_BUCKET')
s3_dir = os.getenv('S3_DIR')

s3_driver = S3Driver(
    config = BOTO_CONFIG,
    bucket = s3_bucket,
)