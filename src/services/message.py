import json
from loguru import logger
from json import JSONDecodeError

from curl_cffi.requests import AsyncSession

from . import settings
from .utils import handle_exceptions
from .pow_challenge.pow_challenge import PoWChallenge
from .exceptions import DeepSeekResponseError, DeepSeekSSEError, ValidationError, UnknownError



class Message:
    _logs_tag = 'Message'
    
    _event_files_type = 'FILES'
    _event_session_type = 'SESSION'
    _event_message_data_type = 'MESSAGE_DATA'
    
    # _content_think_type = 'THINK'
    _content_response_type = 'RESPONSE'
    
    _max_files_per_message = 20
    
    
    @classmethod
    async def _solve_pow_challenge(cls, ds_session: AsyncSession) -> str:
        ''' Returns the solved PoW challenge result '''
        x_ds_pow_response = await PoWChallenge.solve(ds_session, f'{settings.API}/chat/completion')
        return x_ds_pow_response['result']
    
    
    @classmethod
    async def _get_headers(cls, ds_session: AsyncSession) -> dict:
        ''' Returns headers with the PoW challenge solution attached '''
        x_ds_pow_response_result = await cls._solve_pow_challenge(ds_session)
        
        headers = settings.HEADERS.copy()
        headers['x-ds-pow-response'] = x_ds_pow_response_result
        
        return headers
    
    
    @classmethod
    async def _get_request_data_completion(cls, ds_session: AsyncSession, chat_id: str, parent_message_id: int | None, prompt: str, file_ids: list[str] | None = None, search_enabled: bool = False, thinking_enabled: bool = False) -> tuple[dict, dict]:
        ''' Builds headers and body for the completion request '''
        headers = await cls._get_headers(ds_session)
        ref_file_ids = file_ids or []
        
        request_json = {
            'chat_session_id': chat_id, 
            'parent_message_id': parent_message_id, 
            'preempt': False, 
            'prompt': prompt, 
            'ref_file_ids': ref_file_ids, 
            'search_enabled': search_enabled, 
            'thinking_enabled': thinking_enabled
        }
        
        return headers, request_json
    
    
    @classmethod
    async def _get_request_data_regenerate(cls, ds_session: AsyncSession, chat_id: str, message_id: int, search_enabled: bool = False, thinking_enabled: bool = False) -> tuple[dict, dict]:
        ''' Builds headers and body for the regenerate request '''
        headers = await cls._get_headers(ds_session)
        
        request_json = {
            'chat_session_id': chat_id, 
            'child_message_id': message_id, 
            'search_enabled': search_enabled, 
            'thinking_enabled': thinking_enabled
        }
        
        return headers, request_json
    
    
    @classmethod
    def _check_sse_response_status(cls, status: str) -> None:
        ''' Validates the first SSE chunk '''
        if status.strip() != 'event: ready':
            try:
                status = json.loads(status)
                if status.get('code') == 40303: detail = 'Captcha required'
                else: detail = status.get('data', {}).get('biz_msg', 'Unknown start event message')
            except JSONDecodeError:
                detail = status
            logger.error(f'[{cls._logs_tag}] SSE exception | Detail: {detail}')
            raise DeepSeekSSEError(detail)
    
    
    @classmethod
    def _parse_sse_message(cls, sse_message_event_type: str, sse_message_content_type: str, sse_message: str) -> tuple[str, str, dict]:
        ''' Parses a single SSE chunk '''
        data = json.loads(sse_message[6:])
        
        sse_message_content = ''
        sse_message_data = {}
        if sse_message_event_type == cls._event_files_type:
            file_id = data.get('id')
            file_name = data.get('file_name')
            file_size = data.get('file_size')
            if file_id is None or file_name is None or file_size is None: raise DeepSeekSSEError()
            sse_message_content = {
                'file_id': file_id, 
                'name': file_name, 
                'size': file_size
            }
            return sse_message_content_type, sse_message_content, sse_message_data
        
        if not data.get('p') is None:
            if data.get('p') == 'response' and data.get('v'):
                if data['v'][0].get('v') is None: raise DeepSeekSSEError()
                if data['v'][0]['v'] and isinstance(data['v'][0]['v'], list):
                    sse_message_content_type = data['v'][0]['v'][-1].get('type')
                    if sse_message_content_type in ('THINK', 'RESPONSE'):
                        sse_message_content = data['v'][0]['v'][-1].get('content')
                        if sse_message_content_type is None or sse_message_content is None: raise DeepSeekSSEError()
            elif data.get('p') == 'response/fragments' and data.get('v'):
                for i in range(len(data['v'])):
                    sse_message_content_type = data['v'][i].get('type')
                    if sse_message_content_type != 'RESPONSE': continue
                    sse_message_content = data['v'][-1].get('content')
                    if sse_message_content_type is None or sse_message_content is None: raise DeepSeekSSEError()
            elif data.get('p') == 'response/fragments/-1' and data.get('v') and not data['v'][0].get('p') in ('status', 'result'):
                # Includes only search result references (e.g. [reference:7]) in the response content
                # sse_message_content = data['v'][0].get('v')
                # if sse_message_content is None: raise DeepSeekSSEError()
                ...
            elif data.get('p') == 'response/fragments/-1/content' and data.get('v') and data.get('o') == 'APPEND': sse_message_content = data['v']
        elif not data.get('v') is None:
            if isinstance(data['v'], str): sse_message_content = data['v']
            elif isinstance(data['v'], list) and not data['v'][0].get('p') in ('status', 'result'):
                sse_message_content = data['v'][0].get('v')
                if sse_message_content is None: raise DeepSeekSSEError()
            elif isinstance(data['v'], dict):
                message_data = data['v'].get('response')
                if message_data is None: raise DeepSeekSSEError()
                
                message_id = message_data.get('message_id')
                parent_message_id = message_data.get('parent_id', 'None')
                message_role = message_data.get('role')
                if message_id is None or parent_message_id == 'None' or message_role is None: raise DeepSeekSSEError()
                
                sse_message_data = {
                    'message_id': message_id, 
                    'parent_message_id': parent_message_id, 
                    'role': message_role
                }
                
                fragments = message_data.get('fragments')
                if not fragments: raise DeepSeekSSEError()
                sse_message_content_type = fragments[0].get('type')
                sse_message_content = fragments[0].get('content')
                if sse_message_content_type is None: raise DeepSeekSSEError()
        
        return sse_message_content_type, sse_message_content, sse_message_data
    
    
    @classmethod
    async def _read_event_stream(cls, ds_session: AsyncSession, request_data: tuple, operation: str):
        ''' Reads the SSE stream chunk by chunk '''
        response = await ds_session.post(
            f'{settings.DEEPSEEK_URL}/chat/{operation}', 
            headers=request_data[0], 
            json=request_data[1], 
            stream=True
        )
        
        try:
            lines = response.aiter_lines()
            try: status = await anext(lines)
            except StopAsyncIteration: raise DeepSeekSSEError('Empty stream')
            cls._check_sse_response_status(status.decode('utf-8'))
            
            event_type, content_type = '', ''
            async for line in lines:
                if not line: continue
                line = line.decode('utf-8')
                
                if line.startswith('event: '):
                    if line == 'event: update_file':
                        event_type = cls._event_files_type
                    elif line == 'event: update_session':
                        event_type = cls._event_session_type
                    elif line == 'event: close': break
                elif line.startswith('data: '):
                    new_content_type, fragment, new_message_data = cls._parse_sse_message(event_type, content_type, line)
                    content_type = new_content_type
                    
                    if new_message_data:
                        if new_message_data.get('message_id') is None: raise DeepSeekResponseError('Message ID not found')
                        
                        yield {
                            'event_type': cls._event_message_data_type, 
                            'content': new_message_data
                        }
                    
                    if fragment:
                        yield {
                            'event_type': event_type, 
                            'content_type': content_type, 
                            'content': fragment
                        }
        finally: await response.aclose()
    
    
    @classmethod
    @handle_exceptions(log_tag='Message')
    async def _collect_json(cls, ds_session: AsyncSession, request_data: dict, operation: str) -> tuple[dict, list, list, list]:
        ''' Collects the parsed chunks into a JSON response '''
        message_data, files, think_text, response_text = {}, [], [], []
        
        async for chunk in cls._read_event_stream(ds_session, request_data, operation):
            if chunk['event_type'] == cls._event_files_type:
                files.append(chunk['content'])
            elif chunk['event_type'] == cls._event_message_data_type:
                message_data = {
                    'message_id': chunk['content']['message_id'], 
                    'parent_message_id': chunk['content']['parent_message_id'], 
                    'role': chunk['content']['role']
                }
            elif chunk['event_type'] == cls._event_session_type:
                if chunk['content_type'] == cls._content_response_type:
                    response_text.append(chunk['content'])
                else:
                    think_text.append(chunk['content'])
        if message_data.get('message_id') is None: raise DeepSeekResponseError('Message data not found in stream (server busy, empty response, or unknown format)')
        
        if not think_text: think_text = None
        else: think_text = ''.join(think_text)
        
        if not response_text: raise DeepSeekResponseError('Empty response')
        else: response_text = ''.join(response_text)
        
        return message_data, files, think_text, response_text
    
    
    @classmethod
    async def _collect_stream(cls, ds_session: AsyncSession, request_data: dict, operation: str, parent_message_id: int | None):
        ''' Collects the parsed chunks into an SSE stream '''
        try:
            logger.info(f'[{cls._logs_tag}] Stream started')
            yield ('event_ready', 'ready\n\n')
            
            current_type = None
            async for chunk in cls._read_event_stream(ds_session, request_data, operation):
                if chunk['event_type'] == cls._event_files_type:
                    if current_type != chunk['event_type']:
                        yield ('event_files', 'update_files\n')
                        current_type = chunk['event_type']
                    
                    yield ('data_file', {
                        'type': 'file', 
                        **chunk['content']
                    })
                elif chunk['event_type'] == cls._event_message_data_type:
                    if current_type != chunk['event_type']:
                        yield ('event_message_data', 'update_message_data\n')
                        current_type = chunk['event_type']
                    
                    if parent_message_id != -1:
                        user_message = {
                            'type': 'message_data', 
                            'message_id': chunk['content']['parent_message_id'], 
                            'parent_message_id': parent_message_id, 
                            'role': 'USER'
                        }
                        yield ('data_message', user_message)
                    assistant_message = {
                        'type': 'message_data', 
                        'message_id': chunk['content']['message_id'], 
                        'parent_message_id': chunk['content']['parent_message_id'], 
                        'role': 'ASSISTANT'
                    }
                    yield ('data_message', assistant_message)
                elif chunk['event_type'] == cls._event_session_type:
                    if current_type != chunk['event_type']:
                        yield ('event_session', 'update_session\n')
                        current_type = chunk['event_type']
                    
                    content_type = 'response' if chunk['content_type'] == cls._content_response_type else 'think'
                    yield ('data_response', {
                        'type': content_type, 
                        'content': chunk['content']
                    })
            
            yield ('event_close', 'close\n\n')
            logger.info(f'[{cls._logs_tag}] Stream finished')
        except Exception as e:
            detail = str(e)
            if isinstance(e, UnknownError): logger.exception(f'[{cls._logs_tag}] Unknown exception | Detail: {detail}')
            yield ('event_error', 'error\n')
            yield ('data_error', {'type': 'error', 'error': detail})
            yield ('event_close', 'close\n\n')
    
    
    @classmethod
    def _to_sse_format(cls, content_type: str, content: str | dict) -> str:
        ''' Converts a Python object to an SSE string '''
        if content_type.startswith('event'): return f'event: {content}'
        elif content_type.startswith('data'): return f'data: {json.dumps(content, ensure_ascii=False)}\n\n'
    
    
    @classmethod
    async def completion(cls, ds_session: AsyncSession, chat_id: str, parent_message_id: int | None, prompt: str, file_ids: list[str] | None = None, search_enabled: bool = False, thinking_enabled: bool = False) -> dict:
        ''' Requests message generation and returns it as JSON '''
        if not file_ids is None and len(file_ids) > cls._max_files_per_message: raise ValidationError(f'The number of attached files exceeds the limit of {cls._max_files_per_message} files per message')
        
        request_data = await cls._get_request_data_completion(ds_session, chat_id, parent_message_id, prompt, file_ids=file_ids, search_enabled=search_enabled, thinking_enabled=thinking_enabled)
        
        message_data, files, think_text, response_text = await cls._collect_json(ds_session, request_data, 'completion')
        
        logger.info(f'[{cls._logs_tag}] Generated | Output: {response_text[:30]}...')
        
        return {
            'user': {
                'message_id': message_data['parent_message_id'], 
                'parent_message_id': parent_message_id, 
                'role': 'USER', 
                'content': prompt, 
                'files': files
            }, 
            'assistant': {
                'message_id': message_data['message_id'], 
                'parent_message_id': message_data['parent_message_id'], 
                'role': 'ASSISTANT', 
                'think': think_text, 
                'content': response_text, 
            }
        }
    
    
    @classmethod
    async def completion_stream(cls, ds_session: AsyncSession, chat_id: str, parent_message_id: int | None, prompt: str, file_ids: list[str] | None = None, search_enabled: bool = False, thinking_enabled: bool = False):
        ''' Requests message generation and streams the result as SSE '''
        if not file_ids is None and len(file_ids) > cls._max_files_per_message: raise ValidationError(f'The number of attached files exceeds the limit of {cls._max_files_per_message} files per message')
        
        request_data = await cls._get_request_data_completion(ds_session, chat_id, parent_message_id, prompt, file_ids=file_ids, search_enabled=search_enabled, thinking_enabled=thinking_enabled)
        
        async for fragment_type, fragment_content in cls._collect_stream(ds_session, request_data, 'completion', parent_message_id):
            fragment_content = cls._to_sse_format(fragment_type, fragment_content)
            yield fragment_content
    
    
    @classmethod
    async def regenerate(cls, ds_session: AsyncSession, chat_id: str, message_id: int, search_enabled: bool = False, thinking_enabled: bool = False) -> dict:
        ''' Requests message regeneration and returns it as JSON '''
        request_data = await cls._get_request_data_regenerate(ds_session, chat_id, message_id, search_enabled=search_enabled, thinking_enabled=thinking_enabled)
        
        message_data, _, think_text, response_text = await cls._collect_json(ds_session, request_data, 'regenerate')
        
        logger.info(f'[{cls._logs_tag}] Regenerated | Output: {response_text[:30]}...')
        
        return {
            'message_id': message_data['message_id'], 
            'parent_message_id': message_data['parent_message_id'], 
            'role': 'ASSISTANT', 
            'think': think_text, 
            'content': response_text
        }
    
    
    @classmethod
    async def regenerate_stream(cls, ds_session: AsyncSession, chat_id: str, message_id: int, search_enabled: bool = False, thinking_enabled: bool = False):
        ''' Requests message regeneration and streams the result as SSE '''
        request_data = await cls._get_request_data_regenerate(ds_session, chat_id, message_id, search_enabled=search_enabled, thinking_enabled=thinking_enabled)
        
        async for fragment_type, fragment_content in cls._collect_stream(ds_session, request_data, 'regenerate', parent_message_id=-1):
            fragment_content = cls._to_sse_format(fragment_type, fragment_content)
            yield fragment_content