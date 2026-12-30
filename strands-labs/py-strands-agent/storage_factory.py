from strands.storage import InMemoryStorage, S3Storage, LocalFileStorage
from strands_dynamodb_storage import DynamoDBStorage
from strands_mongodb import MongoDBStorage
from strands_mongodb.types import MongoDBConfig

from settings import StorageProvider, StorageSettings


class StorageResolver:
    def __init__(self, provider: StorageProvider):
        self.storage_provider = provider

    def resolve(self, config: StorageSettings):
        if self.storage_provider is StorageProvider.FILE:
            return LocalFileStorage(
                base_dir=config.base_dir,
            )
        elif self.storage_provider is StorageProvider.S3:
            return S3Storage(
                bucket=config.bucket_name,
                prefix=config.prefix,
                region_name=config.region,
            )
        elif self.storage_provider is StorageProvider.MONGODB:
            connection: MongoDBConfig = {
                "connection_string": config.mongo_uri,
                "database": config.database,
            }
            return MongoDBStorage(
                connection,
                collection=config.collection,
            )
        elif self.storage_provider is StorageProvider.DYNAMODB:
            return DynamoDBStorage(
                table_name=config.collection,
                region_name=config.region,
                prefix=config.prefix,
            )
        return InMemoryStorage()
