import time, random, asyncio



# SERIALIZED_MIN_INTERVAL = 0.25
SPACED_MIN_INTERVAL = 1.0
JITTER = 0.1



_message_lock = asyncio.Lock()
async def message_serialized():
    async with _message_lock:
        yield



_tts_lock = asyncio.Lock()
async def tts_serialized():
    async with _tts_lock:
        yield



_space_lock = asyncio.Lock()
_last_start = 0.0
async def spaced():
    global _last_start
    async with _space_lock:
        interval = SPACED_MIN_INTERVAL + random.uniform(0, JITTER)
        wait = interval - (time.monotonic() - _last_start)
        if wait > 0: await asyncio.sleep(wait)
        _last_start = time.monotonic()
    yield