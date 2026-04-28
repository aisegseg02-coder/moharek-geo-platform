"""
Moharek GEO Platform — Production Entry Point
Hostinger VPS deployment (pure FastAPI, no Gradio)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from server.api import app  # noqa: F401 — expose app for gunicorn/uvicorn

if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(
        "server.api:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        workers=1,
    )
