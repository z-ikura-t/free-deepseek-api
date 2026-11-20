from pydantic import Field

from src.routers.schemas import FrozenSchema, FileIDType



class FilePathsSchema(FrozenSchema):
    file_paths: list[str] = Field(min_length=1)



class UploadedFileSchema(FrozenSchema):
    ok: bool
    file_id: FileIDType | None = None
    name: str | None = Field(min_length=1, default=None)
    size: int | None = Field(ge=1, default=None)
    content_type: str | None = Field(min_length=1, default=None)
    detail: str | None = Field(min_length=1, default=None)

class UploadedFilesSchema(FrozenSchema):
    files: list[UploadedFileSchema]