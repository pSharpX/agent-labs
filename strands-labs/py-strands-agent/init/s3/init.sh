#!/bin/bash

set -e

BUCKET_NAME="${STORAGE_BUCKET_NAME}"

echo "Initializing S3..."

# Check whether the bucket already exists
if awslocal s3api head-bucket \
    --bucket "$BUCKET_NAME" >/dev/null 2>&1
then
    echo "Bucket '$BUCKET_NAME' already exists."
else
    echo "Creating bucket '$BUCKET_NAME'..."

    awslocal s3 mb "s3://${BUCKET_NAME}"

    echo "Bucket '$BUCKET_NAME' created."
fi

echo "S3 initialization completed."
