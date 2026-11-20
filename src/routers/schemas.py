from typing import Annotated
from pydantic import BaseModel, Field, ConfigDict, BeforeValidator

import uuid



class FrozenSchema(BaseModel):
    model_config = ConfigDict(frozen=True)



def validate_uuid(value: str) -> str:
    uuid.UUID(str(value))

def validate_chat_id(value: str) -> str:
    try: validate_uuid(value)
    except ValueError: raise ValueError('Invalid chat ID format. Must be a valid UUID.')
    return value

ChatIDType = Annotated[str, BeforeValidator(validate_chat_id)]

class ChatIDMixin(FrozenSchema):
    chat_id: ChatIDType



def validate_file_id(value: str) -> str:
    detail = 'Invalid file ID format. Must be a valid UUID with "file-" prefix.'
    
    if not value.startswith('file-'): raise ValueError(detail)
    
    try: validate_uuid(value[5:])
    except ValueError: raise ValueError(detail)
    return value

FileIDType = Annotated[str, BeforeValidator(validate_file_id)]

class ChatFileSchema(FrozenSchema):
    file_id: FileIDType
    name: str = Field(min_length=1)
    size: int = Field(ge=1)