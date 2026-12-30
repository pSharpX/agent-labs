from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession, AsyncEngine

from src.domain.chat_record import ChatRecord, RunState
from src.domain.stored_message import StoredMessage
from src.mappers.chat_mapper import ChatMapper
from src.mappers.message_mapper import MessageMapper
from src.models.base import Base
from src.models.chat import ChatModel
from src.models.message import MessageModel
from src.utils.hashing import utcnow


class SQLAlchemyChatRepository:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession], engine: AsyncEngine) -> None:
        self._session_maker = session_maker
        self._engine = engine

    async def init(self) -> None:
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    # ---- proposals -------------------------------------------------------------------
    async def create_chat(self, record: ChatRecord) -> None:
        async with self._session_maker() as session:
            async with session.begin():
                orm_model = ChatMapper.to_orm(record)
                session.add(orm_model)

    async def get_chat(self, chat_id: str) -> ChatRecord | None:
        async with self._session_maker() as session:
            model = await session.get(ChatModel, chat_id)
            if not model:
                return None
            return ChatMapper.to_dto(model)

    async def list_chats(self, owner_id: str | None) -> list[ChatRecord]:
        async with self._session_maker() as session:
            stmt = select(ChatModel).order_by(ChatModel.updated_at.desc())
            if owner_id is not None:
                stmt = stmt.where(ChatModel.owner_id == owner_id)
            result = await session.execute(stmt)
            return [ChatMapper.to_dto(m) for m in result.scalars().all()]

    async def update_chat(self, chat_id: str, **fields: Any) -> None:
        async with self._session_maker() as session:
            async with session.begin():
                model = await session.get(ChatModel, chat_id)
                if not model:
                    raise KeyError(chat_id)

                rec = ChatMapper.to_dto(model)
                data = rec.model_dump()
                data.update({k: v for k, v in fields.items() if k != "run_state"})
                data["updated_at"] = utcnow()

                updated_rec = ChatRecord.model_validate(data)
                model.data = updated_rec.model_dump(mode="json")
                model.updated_at = updated_rec.updated_at

    async def try_start_run(self, chat_id: str) -> bool:
        async with self._session_maker() as session:
            async with session.begin():
                stmt = (
                    update(ChatModel)
                    .where(ChatModel.chat_id == chat_id, ChatModel.run_state != RunState.RUNNING)
                    .values(run_state=RunState.RUNNING, updated_at=utcnow())
                )
                result = await session.execute(stmt)
                return result.rowcount == 1

    async def finish_run(self, chat_id: str, run_state: str, error: str | None = None) -> None:
        async with self._session_maker() as session:
            async with session.begin():
                stmt = (
                    update(ChatModel)
                    .where(ChatModel.chat_id == chat_id)
                    .values(run_state=run_state, updated_at=utcnow())
                )
                await session.execute(stmt)
        await self.update_chat(chat_id, last_error=error)

    async def reset_stale_runs(self) -> int:
        async with self._session_maker() as session:
            async with session.begin():
                stmt = (
                    update(ChatModel)
                    .where(ChatModel.run_state == RunState.RUNNING)
                    .values(run_state=RunState.FAILED)
                )
                result = await session.execute(stmt)
                return result.rowcount

    # ---- messages --------------------------------------------------------------------
    async def add_message(self, chat_id: str, role: str, content: str, kind: str = "chat") -> None:
        async with self._session_maker() as session:
            async with session.begin():
                msg = MessageModel(
                    chat_id=chat_id,
                    role=role,
                    content=content,
                    kind=kind,
                    created_at=utcnow(),
                )
                session.add(msg)

    async def list_messages(self, chat_id: str) -> list[StoredMessage]:
        async with self._session_maker() as session:
            stmt = select(MessageModel).where(MessageModel.chat_id == chat_id).order_by(MessageModel.id)
            result = await session.execute(stmt)
            return [MessageMapper.to_dto(m) for m in result.scalars().all()]
