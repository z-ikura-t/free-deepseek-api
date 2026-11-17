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
            # User ID is present, service is healthy
            user_id = biz_data['id']
            
            chat = biz_data.get('chat')
            is_muted = False
            is_exhausted = False
            msg = None
            # Check if the response contains is_muted or is_exhausted flags
            if not chat is None:
                is_muted = True if chat.get('mute') else False
                quotas = chat.get('quotas')
                if not quotas is None:
                    for quota in quotas:
                        is_exhausted = True if quota.get('is_exhausted') else False
                        msg = quota.get('msg')
                        if is_exhausted: break
            
            # If any restriction is present, the service is unhealthy
            if is_muted or is_exhausted: logger.error(f'[Health] Restriction | Muted: {is_muted}, Exhausted: {is_exhausted}')
            else: logger.info(f'[Health] OK | User ID: {user_id}')
            return {
                'ok': not(is_muted or is_exhausted), 
                'user_id': user_id, 
                'detail': msg, 
                'is_muted': is_muted, 
                'is_exhausted': is_exhausted
            }
        else:
            # User ID is missing, report unhealthy with the reason
            detail = 'User ID not found'
            logger.error(f'[Health] Response exception | Detail: {detail}')
            return {
                'ok': False, 
                'user_id': None, 
                'detail': detail, 
                'is_muted': False, 
                'is_exhausted': False
            }
    except Exception as e:
        # Any unexpected error also means unhealthy, log trace only for unknown errors
        detail = str(e)
        if isinstance(e, UnknownError): logger.exception(f'[Health] Unknown exception | Detail: {detail}')
        return {
            'ok': False, 
            'user_id': None, 
            'detail': detail, 
            'is_muted': False, 
            'is_exhausted': False
        }