from fastapi import APIRouter, Depends, status

from curl_cffi.requests import AsyncSession

from src.services.files import Files
from src.routers.locks import spaced
from src.routers.deps import get_ds_session
from .schemas import FilePathsSchema, UploadedFilesSchema

router = APIRouter(prefix='/api/files', tags=['Files'], dependencies=[Depends(spaced)])



@router.post('/upload', status_code=status.HTTP_201_CREATED)
async def upload_files(payload: FilePathsSchema, ds_session: AsyncSession = Depends(get_ds_session)) -> UploadedFilesSchema:
    '''
    Uploads one or more files to the DeepSeek server.
    
    Maximum file size: 100 MB per file.
    
    Args:
    - file_paths (list[str]): list of absolute paths to files
    
    Returns:
    - files (list[dict]): list of uploaded files
        - ok (bool): True if uploaded successfully, False otherwise
        - file_id (str | None): ID of the uploaded file
        - name (str | None): name of the file
        - size (int | None): size of the file in bytes
        - content_type (str | None): MIME type of the file
        - detail (str | None): error message (if any)
    
    Raises:
    - 500: unexpected errors
    '''
    
    uploaded_files = await Files.upload(ds_session, payload.file_paths)
    
    return UploadedFilesSchema(
        files=uploaded_files['files']
    )