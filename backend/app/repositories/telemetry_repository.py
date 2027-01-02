"""Store cumulative worker snapshots with bounded retention and reads."""
from datetime import datetime, timedelta, timezone

class TelemetryRepository:
    def __init__(self, db):
        self.collection = db["runtime_telemetry"]

    async def initialize(self):
        await self.collection.create_index("expires_at", expireAfterSeconds=0, name="ttl_runtime_telemetry")
        await self.collection.create_index([("captured_at", -1), ("_id", -1)], name="ix_telemetry_time")

    async def save(self, worker, slot, runtime, agents):
        captured = datetime.now(timezone.utc)
        await self.collection.update_one(
            {"_id": f"{worker}:{slot}"},
            {"$set": {"worker": worker, "captured_at": captured,
                      "expires_at": captured + timedelta(days=7),
                      "runtime": runtime, "agents": agents}},
            upsert=True,
        )

    async def history(self, hours, limit, offset):
        query = {"captured_at": {"$gte": datetime.now(timezone.utc) - timedelta(hours=hours)}}
        projection = {"_id": 0, "worker": 1, "captured_at": 1, "runtime": 1, "agents": 1}
        return await self.collection.find(query, projection).sort([("captured_at", -1), ("_id", -1)]).skip(offset).limit(limit).max_time_ms(5000).to_list(length=limit)
