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


@app.get("/config.js", include_in_schema=False)
def config():
    return Response("window.API_URL=window.location.origin;",
                    media_type="application/javascript",
                    headers={"Cache-Control": "no-store"})


from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory=frontend), name="arquivos")

if __name__ == "__main__":
    os.chdir(root)
    from backend.demo_local import preparar
    preparar()
    uvicorn.run(app, host="127.0.0.1", port=8000)
