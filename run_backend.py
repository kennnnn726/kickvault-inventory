import asyncio
import sys

import types

# Bypass Windows Smart App Control DLL block when Reflex logger inspects granian
_stub = types.ModuleType("granian")
_stub.__file__ = "C:\\__granian_stub__\\__init__.py"
sys.modules["granian"] = _stub

import uvicorn
from reflex.utils.prerequisites import get_and_validate_app

app, _ = get_and_validate_app(reload=False)
asgi_app = app() if callable(app) else app

config = uvicorn.Config(asgi_app, host="0.0.0.0", port=8000, ws="wsproto", lifespan="on")
server = uvicorn.Server(config)
with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
    runner.run(server.serve())
