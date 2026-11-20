from fastapi import APIRouter, Depends, Path, status

from src.services import settings
from .schemas import EnabledSchema
from src.routers.deps import get_ds_session

router = APIRouter(prefix='/api/features')



@router.get('/search/enabled', tags=['Search'])
async def get_search() -> EnabledSchema:
    '''
    Returns whether the DeepSeek search feature is enabled.
    
    Search allows DeepSeek to retrieve real-time information from the internet.
    
    Returns:
    - enabled (bool): True if search is enabled, False otherwise
    
    Raises:
    - 422: validation errors (invalid input, wrong format)
    '''
    
    return EnabledSchema(
        enabled=settings.DEEPSEEK_SEARCH_ENABLED
    )



@router.put('/search/enabled', tags=['Search'])
async def set_search(payload: EnabledSchema) -> EnabledSchema:
    '''
    Sets the DeepSeek search feature state.
    
    Search allows DeepSeek to retrieve real-time information from the internet.
    
    Args:
    - enabled (bool): True if search is enabled, False otherwise
    
    Returns:
    - enabled (bool): True if search is enabled, False otherwise
    
    Raises:
    - 422: validation errors (invalid input, wrong format)
    '''
    
    settings.DEEPSEEK_SEARCH_ENABLED = payload.enabled
    
    return EnabledSchema(
        enabled=settings.DEEPSEEK_SEARCH_ENABLED
    )



@router.get('/thinking/enabled', tags=['Thinking'])
async def get_thinking() -> EnabledSchema:
    '''
    Returns whether the DeepSeek thinking feature is enabled.
    
    Thinking enables DeepSeek to perform chain-of-thought reasoning before generating a response, improving accuracy on complex tasks.
    
    Returns:
    - enabled (bool): True if thinking is enabled, False otherwise
    
    Raises:
    - 422: validation errors (invalid input, wrong format)
    '''
    
    return EnabledSchema(
        enabled=settings.DEEPSEEK_THINKING_ENABLED
    )



@router.put('/thinking/enabled', tags=['Thinking'])
async def set_thinking(payload: EnabledSchema) -> EnabledSchema:
    '''
    Sets the DeepSeek thinking feature state.
    
    Thinking enables DeepSeek to perform chain-of-thought reasoning before generating a response, improving accuracy on complex tasks.
    
    Args:
    - enabled (bool): True if thinking is enabled, False otherwise
    
    Returns:
    - enabled (bool): True if thinking is enabled, False otherwise
    
    Raises:
    - 422: validation errors (invalid input, wrong format)
    '''
    
    settings.DEEPSEEK_THINKING_ENABLED = payload.enabled
    
    return EnabledSchema(
        enabled=settings.DEEPSEEK_THINKING_ENABLED
    )