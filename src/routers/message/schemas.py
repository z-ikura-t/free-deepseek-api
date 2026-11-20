from pydantic import Field
from typing import Literal

from src.routers.schemas import ChatIDMixin, FileIDType, FrozenSchema, ChatFileSchema



class RequestMessageSchema(ChatIDMixin):
    parent_message_id: int | None = Field(ge=2, default=None)
    prompt: str = Field(min_length=1)
    file_ids: list[FileIDType] = Field(default_factory=list)



class RequestRegenerateSchema(ChatIDMixin):
    message_id: int = Field(ge=2)



class UserMessageSchema(FrozenSchema):
    message_id: int = Field(ge=1)
    parent_message_id: int | None = Field(ge=1, default=None)
    role: Literal['USER', 'ASSISTANT']
    content: str = Field(min_length=1)
    files: list[ChatFileSchema]

class AssistantMessageSchema(FrozenSchema):
    message_id: int = Field(ge=1)
    parent_message_id: int | None = Field(ge=1, default=None)
    role: Literal['USER', 'ASSISTANT']
    think: str | None = Field(min_length=1)
    content: str = Field(min_length=1)

class SplitMessageSchema(FrozenSchema):
    user: UserMessageSchema
    assistant: AssistantMessageSchema