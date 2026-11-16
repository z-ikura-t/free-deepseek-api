import asyncio
from pathlib import Path
from loguru import logger
from mimetypes import guess_type

from curl_cffi import CurlMime
from curl_cffi.requests import AsyncSession

from . import settings
from .utils import extract_from_response
from .pow_challenge.pow_challenge import PoWChallenge



class Files:
    _max_file_size = 100 * 1024 * 1024
    
    
    @classmethod
    def _failed_file(cls, error_detail: str) -> dict:
        ''' Logs and returns the result for a failed file '''
        logger.error(f'[Upload Files] Not uploaded | Detail: {error_detail}')
        return {
            'ok': False, 
            'file_id': None, 
            'detail': error_detail
        }
    
    
    @classmethod
    async def _upload_file(cls, ds_session: AsyncSession, file_path: str, index: int | None = None) -> dict:
        ''' Uploads a single file by its path '''
        unknown_response_exception_detail = 'Unknown DeepSeek response format'
        
        # Stagger uploads to avoid the rate limit
        if not index is None: await asyncio.sleep(0.55 * index)
        
        try:
            # Validate the file on disk before uploading
            path = Path(file_path)
            if not path.is_absolute(): return cls._failed_file('File path must be an absolute path')
            if not path.exists(): return cls._failed_file('File not found')
            if not path.is_file(): return cls._failed_file('File path must point to a file')
            if path.stat().st_size > cls._max_file_size: return cls._failed_file('File size exceeds 100 MB limit')
            content_type, _ = guess_type(str(path))
            content_type = content_type or 'application/octet-stream'
            
            # Solve the PoW challenge for the file endpoint
            x_ds_pow_response = await PoWChallenge.solve(ds_session, f'{settings.API}/file/upload_file')
            
            logger.info(f'[Upload Files] Uploading {path.name}...')
            
            # Build headers: attach the PoW solution and drop the JSON content type
            headers = settings.HEADERS.copy()
            headers['x-ds-pow-response'] = x_ds_pow_response['result']
            del headers['Content-Type']
            
            # Attach the file as multipart form data
            multipart = CurlMime()
            multipart.addpart(
                name='file', 
                filename=path.name, 
                local_path=str(path), 
                content_type=content_type
            )
            
            # Upload the file to the server
            response = await ds_session.post(
                f'{settings.DEEPSEEK_URL}/file/upload_file', 
                headers=headers, 
                multipart=multipart, 
                timeout=120
            )
            
            response = extract_from_response('Upload Files', response)
            
            # Fail if the file ID is missing from the response
            biz_data = response['data'].get('biz_data')
            if biz_data is None: detail = unknown_response_exception_detail
            file_id = biz_data.get('id')
            if file_id is None: detail = unknown_response_exception_detail
            
            # Poll the file status to verify the upload result
            attempts = 5
            error_detail = None
            for i in range(attempts):
                # Fetch the file by ID and check its upload status
                response = await ds_session.get(
                    f'{settings.DEEPSEEK_URL}/file/fetch_files', 
                    headers=settings.HEADERS, 
                    params = {'file_ids': file_id}, 
                    timeout=15
                )
                
                response = extract_from_response('Upload Files', response)
                
                # Mark the file as failed if status data is missing
                biz_data = response['data'].get('biz_data')
                if biz_data is None: return cls._failed_file(unknown_response_exception_detail)
                if not biz_data.get('files'): return cls._failed_file('File not found in response')
                status = biz_data['files'][0].get('status')
                
                # SUCCESS ends polling, CONTENT_EMPTY is terminal, FAILED retries
                if status is None: return cls._failed_file(unknown_response_exception_detail)
                elif status == 'SUCCESS': break
                elif status == 'CONTENT_EMPTY': return cls._failed_file('No text could be extracted from the file')
                elif status == 'FAILED': continue
                
                await asyncio.sleep(0.5)
            else:
                # Retries exhausted without SUCCESS — return a failed result
                return cls._failed_file('File upload failed')
            
            # No errors — return the uploaded file with its metadata
            return {
                'ok': True, 
                'file_id': file_id, 
                'name': path.name, 
                'size': path.stat().st_size, 
                'content_type': content_type
            }
        except Exception as e:
            # On any error return a failed result for this file
            return cls._failed_file(str(e))
    
    
    @classmethod
    async def upload(cls, ds_session: AsyncSession, file_paths: list[str]) -> dict:
        ''' Uploads files by their paths '''
        files: list[dict] = []
        
        # Upload files to the server in parallel
        uploaded_files = await asyncio.gather(
            *(cls._upload_file(ds_session, file_path, index=i) for i, file_path in enumerate(file_paths))
        )
        
        for uploaded_file in uploaded_files:
            files.append(uploaded_file)
        
        logger.info(f'[Upload Files] Uploaded {len(files)} files')
        return {
            'files': files
        }