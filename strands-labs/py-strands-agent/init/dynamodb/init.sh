
#!/bin/sh

set -eu

TABLE_NAME="${STORAGE_COLLECTION}"
ENDPOINT="${DYNAMODB_ENDPOINT}"

echo "Initializing DynamoDB..."

# Wait for DynamoDB availability
until aws dynamodb list-tables \
    --endpoint-url "$ENDPOINT" >/dev/null 2>&1
do
    echo "Waiting for DynamoDB..."
    sleep 2
done

# Check if table already exists
if aws dynamodb describe-table \
    --table-name "$TABLE_NAME" \
    --endpoint-url "$ENDPOINT" >/dev/null 2>&1
then
    echo "Table '$TABLE_NAME' already exists."
else
    echo "Creating table '$TABLE_NAME'..."

    aws dynamodb create-table \
        --table-name "$TABLE_NAME" \
        --attribute-definitions AttributeName=pk,AttributeType=S AttributeName=sk,AttributeType=S \
        --key-schema AttributeName=pk,KeyType=HASH AttributeName=sk,KeyType=RANGE \
        --billing-mode PAY_PER_REQUEST \
        --endpoint-url "$ENDPOINT"

    echo "Table '$TABLE_NAME' created."
fi

echo "DynamoDB initialization completed."
