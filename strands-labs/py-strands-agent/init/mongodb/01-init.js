
const databaseName = process.env.MONGO_INITDB_DATABASE;
const collectionName = process.env.STORAGE_TABLE;

if (!databaseName || !collectionName) {
    throw new Error("MONGO_INITDB_DATABASE and STORAGE_TABLE must be set");
}

const database = db.getSiblingDB(databaseName);

if (!database.getCollectionNames().includes(collectionName)) {
    database.createCollection(collectionName);
}

print(`MongoDB initialized: ${databaseName}.${collectionName}`);