from loguru import logger
from functools import wraps
from typing import Callable, Any
from json import JSONDecodeError

from curl_cffi.requests import Response

from .exceptions import APIError, DeepSeekError, DeepSeekResponseError, UnknownError



def extract_from_response(log_tag: str, response: Response) -> dict:
    ''' Validates the response from DeepSeek and extracts the JSON body '''
    try:
        if response.status_code == 200:
            # Parse JSON on HTTP 200, raise on decode failure
            try: response = response.json()
            except JSONDecodeError:
                detail = f'Invalid JSON response: {response.text[:150]}'
                logger.error(f'[{log_tag}] Response error | Detail: {detail}')
                raise DeepSeekResponseError(detail)
            
            # "code" is the transport-level status, "biz_code" is the DeepSeek-level status
            if response.get('code') == 0:
                # Transport-level OK, check "biz_code"
                if response.get('data'):
                    if response['data'].get('biz_code') != 0:
                        # Business-level failure (e.g. invalid voice id), surface "biz_msg" when present
                        if response['data'].get('biz_msg'):
                            detail = response['data'].get('biz_msg')
                            logger.error(f'[{log_tag}] DeepSeek error | Detail: {detail}')
                            raise DeepSeekError(detail)
                        else:
                             detail = 'Unknown response format'
                             logger.error(f'[{log_tag}] Response error | Detail: {detail}')
                             raise DeepSeekResponseError(detail)
                else:
                    detail = 'Unknown response format'
                    logger.error(f'[{log_tag}] Response error | Detail: {detail}')
                    raise DeepSeekResponseError(detail)
            else:
                # Transport-level failure (e.g. missing token), surface "msg" when present
                if response.get('msg'):
                    detail = response['msg']
                    logger.error(f'[{log_tag}] DeepSeek error | Detail: {detail}')
                    raise DeepSeekError(detail)
                else:
                    detail = 'Unknown response format'
                    logger.error(f'[{log_tag}] Response error | Detail: {detail}')
                    raise DeepSeekResponseError(detail)
        else:
            # Non-200 status: raise with part of the raw body as the detail
            detail = response.text[:150]
            logger.error(f'[{log_tag}] Response error | Detail: {detail}')
            raise DeepSeekResponseError(detail)
        
        return response
    except (APIError, FileNotFoundError): raise
    except Exception as e:
        detail = str(e)
        logger.exception(f'[{log_tag}] Unknown error | Detail: {detail}')
        raise UnknownError(detail)



def handle_exceptions(log_tag: str = 'API') -> Callable:
    ''' Wraps a coroutine to handle exceptions '''
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                result = await func(*args, **kwargs)
            except APIError: raise
            except Exception as e:
                detail = str(e)
                logger.exception(f'[{log_tag}] Unknown error | Detail: {detail}')
                raise UnknownError(detail)
            return result
        return wrapper
    return decorator