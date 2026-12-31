from fastapi import APIRouter, Depends, status

from curl_cffi.requests import AsyncSession

from src.routers.locks import spaced
from .schemas import HealthSchema
from src.routers.deps import get_ds_session
from src.services.health import check_health

router = APIRouter(tags=['Health'], dependencies=[Depends(spaced)])



@router.get('/api/health')
async def health(ds_session: AsyncSession = Depends(get_ds_session)) -> HealthSchema:
    '''
    Checks the health status of the API and DeepSeek token validity.
    
    Returns:
    - ok (bool): True if everything works, False if any error occurs
    - user_id (str | None): user ID from DeepSeek (if token is valid)
    - detail (str | None): error message (if any)
    - is_muted (bool): True if the account is muted by DeepSeek
    - is_exhausted (bool): True if the limit or quota is exhausted
    - service (str): service name ("free-deepseek-api")
    
    Raises:
    - 500: unexpected errors
    '''
    
    health_status = await check_health(ds_session)
    
    return HealthSchema(
        ok=health_status['ok'], 
        user_id=health_status['user_id'], 
        detail=health_status['detail'], 
        is_muted=health_status['is_muted'], 
        is_exhausted=health_status['is_exhausted']
    )