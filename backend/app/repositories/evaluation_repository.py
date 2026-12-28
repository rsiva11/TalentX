"""Tenant-scoped retrieval of verified job, assessment and interview evidence."""
from bson import ObjectId
from app.database.collections import CollectionName

class EvaluationEvidenceRepository:
    def __init__(self, db):
        self.applications = db[CollectionName.APPLICATIONS.value]
        self.jobs = db[CollectionName.JOBS.value]
        self.assessments = db[CollectionName.ASSESSMENTS.value]
        self.attempts = db[CollectionName.EVALUATIONS.value]
        self.interviews = db[CollectionName.INTERVIEWS.value]

    async def collect(self, tenant_id: ObjectId, application_id: ObjectId):
        application = await self.applications.find_one(
            {"_id": application_id, "tenant_id": tenant_id},
            projection={"_id": 1, "tenant_id": 1, "job_id": 1, "candidate_id": 1},
        )
        if application is None:
            return None
        job = await self.jobs.find_one(
            {"_id": application["job_id"], "tenant_id": tenant_id},
            projection={"_id": 1, "required_skills": 1},
        )
        if job is None:
            return None
        # Only actual, submitted answers to assessments for THIS job and tenant.
        docs = await self.attempts.find(
            {"tenant_id": tenant_id, "application_id": application_id,
             "candidate_id": application["candidate_id"],
             "job_id": application["job_id"]},
            projection={"assessment_id": 1, "score": 1, "total_points": 1},
        ).limit(50).to_list(length=50)
        scores = []
        for attempt in docs:
            assessment = await self.assessments.find_one({
                "_id": attempt["assessment_id"], "tenant_id": tenant_id,
                "job_id": application["job_id"], "status": {"$in": ["published", "closed"]},
            }, projection={"_id": 1})
            if assessment is not None:
                score = attempt.get("score")
                total = attempt.get("total_points")
                if (isinstance(score, int) and not isinstance(score, bool)
                        and isinstance(total, int) and not isinstance(total, bool)
                        and total > 0 and 0 <= score <= total):
                    scores.append((str(attempt["assessment_id"]), score, total))
        completed = await self.interviews.count_documents({
            "tenant_id": tenant_id, "application_id": application_id,
            "candidate_id": application["candidate_id"], "status": "completed",
        })
        return {
            "application_id": str(application_id), "job_id": str(application["job_id"]),
            "required_skills": list(job.get("required_skills") or [])[:40],
            "assessment_scores": scores, "completed_interviews": completed,
        }
