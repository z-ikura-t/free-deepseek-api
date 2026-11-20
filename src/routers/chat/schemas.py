from pydantic import Field
from typing import Literal

from src.routers.schemas import FrozenSchema, ChatIDMixin, ChatFileSchema



class MessageSchema(FrozenSchema):
    message_id: int = Field(ge=1)
    parent_message_id: int | None = Field(ge=1, default=None)
    role: Literal['USER', 'ASSISTANT']
    think: str | None = Field(min_length=1)
    content: str = Field(min_length=0)
    files: list[ChatFileSchema]

class ChatSchema(ChatIDMixin):
    title: str | None = Field(min_length=1)
    inserted_at: float
    updated_at: float
    current_message_id: int | None = Field(ge=0)
    messages: list[MessageSchema]



class RequestNewChatTitleSchema(FrozenSchema):
    title: str = Field(min_length=1)

class ResponseNewChatTitleSchema(ChatIDMixin):
    title: str = Field(min_length=1)