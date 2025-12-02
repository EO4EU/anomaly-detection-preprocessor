import os

s3_region = os.getenv('S3_REGION')
s3_id = os.getenv('S3_ID')
s3_key = os.getenv('S3_KEY')
s3_endpoint = os.getenv('S3_ENDPOINT')

BOTO_CONFIG = {
    "region_name": s3_region,
    "aws_access_key_id": s3_id,
    "aws_secret_access_key": s3_key,
    "endpoint_url": s3_endpoint,
}