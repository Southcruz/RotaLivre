import os
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse, Response

from backend.main import app

root = Path(__file__).resolve().parent
frontend = root / "frontend"


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(frontend / "index.html")


@app.get("/app.js", include_in_schema=False)
def javascript():
    return FileResponse(frontend / "app.js", media_type="application/javascript")


@app.get("/style.css", include_in_schema=False)
def stylesheet():
    return FileResponse(frontend / "style.css", media_type="text/css")


@app.get("/config.js", include_in_schema=False)
def config():
    return Response("window.API_URL=window.location.origin;",
                    media_type="application/javascript",
                    headers={"Cache-Control": "no-store"})


if __name__ == "__main__":
    os.chdir(root)
    uvicorn.run(app, host="127.0.0.1", port=8000)
