from pydantic import Field

from src.routers.schemas import FrozenSchema



class HealthSchema(FrozenSchema):
    ok: bool
    user_id: str | None = Field(min_length=1)
    detail: str | None = Field(min_length=1)
    is_muted: bool = Field(default=False)
    is_exhausted: bool = Field(default=False)
    service: str = Field(min_length=1, default='free-deepseek-api')