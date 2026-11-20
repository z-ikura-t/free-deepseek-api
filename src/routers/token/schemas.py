from pydantic import Field

from src.routers.schemas import FrozenSchema



class ValueSchema(FrozenSchema):
    value: str = Field(min_length=1)