
const database = db.getSiblingDB("app_db");

if (!database.getCollectionNames().includes("agent_session")) {
    database.createCollection("agent_session");
}

database.agent_session.createIndex(
    { email: 1 },
    { unique: true }
);

print("MongoDB initialization completed.");
print("Database: app_db");
print("Collection: users");
