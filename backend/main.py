import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import dashboard, fleet, identity, loads, matching, proposals
from . import schemas as dto
from .repository import database, database_engine, migrate


@asynccontextmanager
async def lifespan(app):
    migrate()
    yield


app = FastAPI(title="Rota Livre", version="2.0", lifespan=lifespan)
origins = os.getenv("FRONTEND_ORIGIN", "http://localhost:8001").split(",")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip().rstrip("/") for o in origins],
                   allow_methods=["GET", "POST", "PUT"], allow_headers=["Authorization", "Content-Type", "X-Operation-Mode"])
User = Annotated[dict, Depends(identity.current)]


@app.get("/health", response_model=dto.Health, responses=dto.errors(503), tags=["Operação"])
def health():
    try:
        with database() as query:
            query("SELECT 1").fetchone()
    except Exception as error:
        raise HTTPException(503, "Banco de dados indisponível.") from error
    return {"status": "ok", "database": database_engine()}


@app.post("/accounts", status_code=201, response_model=dto.Result, responses=dto.errors(409), tags=["Identidade"])
def signup(body: dto.Account):
    with database() as query:
        identity.signup(query, body.email, body.password, body.role)
    return {"ok": True}


@app.post("/login", response_model=dto.Session, responses=dto.errors(401), tags=["Identidade"])
def login(body: dto.Login):
    with database() as query:
        return identity.login(query, body.email, body.password)


@app.post("/cargo", status_code=201, response_model=dto.Created, responses=dto.errors(401, 403), tags=["Cargas"])
def register_load(body: dto.Cargo, user: User):
    identity.role(user, "solicitante")
    return loads.register(body, user["id"])


@app.post("/trips", status_code=201, response_model=dto.Created, responses=dto.errors(401, 403), tags=["Frota"])
def register_trip(body: dto.Trip, user: User):
    identity.role(user, "transportador")
    return fleet.register(body, user["id"])


@app.get("/trips/{key}/matches", response_model=list[dto.SavedCargo], responses=dto.errors(401, 403), tags=["Compatibilidade"])
def matches(key: str, user: User):
    identity.role(user, "transportador")
    return matching.list_matches(key, user["id"])


@app.post("/offers", status_code=201, response_model=dto.Created, responses=dto.errors(401, 403, 409), tags=["Propostas"])
def offer(body: dto.Offer, user: User):
    identity.role(user, "transportador")
    with database() as query:
        return proposals.submit(query, body, user["id"])


@app.post("/offers/{key}/accept", response_model=dto.Result, responses=dto.errors(401, 403, 404, 409), tags=["Propostas"])
def accept(key: str, user: User):
    identity.role(user, "solicitante")
    with database() as query:
        proposals.accept(query, key, user["id"])
    return {"ok": True}


@app.get("/dashboard", response_model=dto.Dashboard, responses=dto.errors(401), tags=["Painel"])
def personal_dashboard(user: User):
    return dashboard.for_user(user["id"])

from .market import router as market_router
app.include_router(market_router)

from .chat import router as chat_router
app.include_router(chat_router)
