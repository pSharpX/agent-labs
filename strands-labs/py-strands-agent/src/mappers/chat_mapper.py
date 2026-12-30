from src.domain.chat_record import ChatRecord
from src.models.chat import ChatModel


class ChatMapper:
    @staticmethod
    def to_orm(record: ChatRecord) -> ChatModel:
        return ChatModel(
            chat_id=record.chat_id,
            owner_id=record.owner_id,
            data=record.model_dump(mode="json"),
            run_state=record.run_state,
            updated_at=record.updated_at,
        )

    @staticmethod
    def to_dto(model: ChatModel) -> ChatRecord:
        record = ChatRecord.model_validate(model.data)
        record.run_state = model.run_state
        return record