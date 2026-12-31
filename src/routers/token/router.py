from fastapi import APIRouter, Depends, status

from curl_cffi.requests import AsyncSession

from .schemas import ValueSchema
from src.routers.locks import spaced
from src.routers.deps import get_ds_session
from src.services import credentials, settings

router = APIRouter(prefix='/api/token', tags=['Token'])



@router.get('')
async def get_token() -> ValueSchema:
    '''
    Returns the user's DeepSeek API token.
    
    Returns:
    - value (str): current DeepSeek API token
    
    Raises:
    - 422: validation errors (invalid input, wrong format)
    '''
    
    return ValueSchema(
        value=settings.DEEPSEEK_TOKEN
    )



@router.put('', dependencies=[Depends(spaced)])
async def set_token(payload: ValueSchema, ds_session: AsyncSession = Depends(get_ds_session)) -> ValueSchema:
    '''
    Sets the user's DeepSeek API token.
    
    Args:
    - value (str): new DeepSeek API token
    
    Returns:
    - value (str): updated DeepSeek API token
    
    Raises:
    - 422: validation errors (invalid input, wrong format)
    - 500: unexpected errors
    - 502: DeepSeek errors (invalid token or unexpected response format)
    '''
    
    await credentials.update_token(ds_session, payload.value)
    
    return ValueSchema(
        value=settings.DEEPSEEK_TOKEN
    )