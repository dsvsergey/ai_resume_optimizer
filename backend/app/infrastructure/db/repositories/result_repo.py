"""SQLAlchemy implementation of IResultRepository."""

from app.domain.entities.result import ResultEntity, ResultStatus
from app.repositories.result_repo import ResultRepository as _BaseRepo


def _to_entity(orm_obj) -> ResultEntity:
    status = orm_obj.status
    if hasattr(status, "value"):
        status = ResultStatus(status.value)
    else:
        status = ResultStatus(status)

    return ResultEntity(
        id=str(orm_obj.id),
        user_id=str(orm_obj.user_id),
        resume_id=str(orm_obj.resume_id),
        job_id=str(orm_obj.job_id),
        status=status,
        task_id=orm_obj.task_id,
        match_score=orm_obj.match_score,
        missing_skills=orm_obj.missing_skills or [],
        improvements=orm_obj.improvements or [],
        preview_content=orm_obj.preview_content,
        full_content=orm_obj.full_content,
        cover_letter=orm_obj.cover_letter,
        interview_qa=orm_obj.interview_qa or [],
        error_message=orm_obj.error_message,
        created_at=orm_obj.created_at,
        updated_at=orm_obj.updated_at,
    )


class SQLAlchemyResultRepo:
    """Implements IResultRepository using the existing SQLAlchemy BaseRepository."""

    def __init__(self, session):
        self._repo = _BaseRepo(session)

    async def get(self, id: str) -> ResultEntity | None:
        obj = await self._repo.get(id)
        return _to_entity(obj) if obj else None

    async def get_by_task_id(self, task_id: str) -> ResultEntity | None:
        obj = await self._repo.get_by_task_id(task_id)
        return _to_entity(obj) if obj else None

    async def get_by_resume_and_job(
        self, resume_id: str, job_id: str
    ) -> ResultEntity | None:
        obj = await self._repo.get_by_resume_and_job(resume_id, job_id)
        return _to_entity(obj) if obj else None

    async def create(self, data: dict) -> ResultEntity:
        obj = await self._repo.create(data)
        return _to_entity(obj)

    async def update(self, id: str, data: dict) -> ResultEntity | None:
        obj = await self._repo.update(id, data)
        return _to_entity(obj) if obj else None
