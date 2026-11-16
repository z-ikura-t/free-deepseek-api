from loguru import logger

from curl_cffi.requests import AsyncSession

from . import settings
from .utils import extract_from_response
from .exceptions import UnknownError, DeepSeekResponseError



async def check_health(ds_session: AsyncSession, headers: dict | None = None) -> dict:
    ''' Checks the API health '''
    try:
        # Request the current user to verify the API is reachable and authenticated
        response = await ds_session.get(
            f'{settings.DEEPSEEK_URL}/users/current', 
            headers=settings.HEADERS if headers is None else headers, 
            timeout=10
        )
        
        response = extract_from_response('Health', response)
        
        biz_data = response['data'].get('biz_data')
        if biz_data is None: raise DeepSeekResponseError()
        
        if not biz_data.get('id') is None:
            # User ID present — service is healthy
            user_id = biz_data['id']
            logger.info(f'[Health] OK | User ID: {user_id}')
            return {
                'ok': True, 
                'user_id': user_id, 
                'detail': None
            }
        else:
            # User ID missing — report unhealthy with the reason
            detail = 'User ID not found'
            logger.error(f'[Health] Response exception | Detail: {detail}')
            return {
                'ok': False, 
                'user_id': None, 
                'detail': detail
            }
    except Exception as e:
        # Any unexpected error also means unhealthy, log trace only for unknown errors
        detail = str(e)
        if isinstance(e, UnknownError): logger.exception(f'[Health] Unknown exception | Detail: {detail}')
        return {
            'ok': False, 
            'user_id': None, 
            'detail': detail
        }