from pydantic import Field

from src.routers.schemas import ChatIDMixin, FrozenSchema, ChatIDType



class ChatSchema(ChatIDMixin):
    title: str = Field(min_length=1)
    updated_at: float

class ChatHistorySchema(FrozenSchema):
    chats: list[ChatSchema]



class DeleteChatsSchema(FrozenSchema):
    chat_ids: list[ChatIDType] = Field(min_length=1)