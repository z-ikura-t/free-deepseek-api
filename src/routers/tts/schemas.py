from pydantic import Field
from typing import Literal

from src.routers.schemas import FrozenSchema



class ResponseVoiceSchema(FrozenSchema):
    voice_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    gender: Literal['female', 'male']
    language_count: int = Field(ge=0)

class ResponseVoicesSchema(FrozenSchema):
    voices: list[ResponseVoiceSchema]



class VoiceSchema(FrozenSchema):
    voice_id: str = Field(min_length=1)