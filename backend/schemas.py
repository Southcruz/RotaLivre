from typing import Literal, Annotated
from pydantic import BaseModel, Field, StringConstraints, field_validator
import unicodedata

Label = Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=100)]
Amount = Annotated[int,Field(gt=0,le=1000000000)]


def normalize_locality(value: str) -> str:
    value = " ".join((value or "").casefold().split())
    return "".join(ch for ch in unicodedata.normalize("NFKD", value)
                   if not unicodedata.combining(ch))

class Login(BaseModel):
    email: Annotated[str,StringConstraints(strip_whitespace=True,to_lower=True,max_length=160,pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
    password: str = Field(min_length=8,max_length=128)

class Account(Login):
    role: Literal["solicitante","transportador"]

class Cargo(BaseModel):
    origin: Label = Field(examples=["Arapiraca"])
    destination: Label = Field(examples=["Maceió"])
    weight: Amount
    volume: Amount

    @field_validator("origin","destination")
    @classmethod
    def normalize(cls, value):
        # Preserva a grafia digitada para exibição; a comparação usa a função
        # normalize_locality, que ignora acentos, caixa e espaços.
        return " ".join(value.split())

class Trip(Cargo):
    vehicle: Label

class Offer(BaseModel):
    cargo: Label
    trip: Label
    price: Amount = Field(description="Valor em centavos", examples=[9000])


class Result(BaseModel):
    ok: bool


class Created(BaseModel):
    id: str


class Session(BaseModel):
    token: str
    role: Literal["solicitante", "transportador"]


class Health(BaseModel):
    status: Literal["ok"]
    database: Literal["postgresql", "sqlite"]


class SavedCargo(Cargo):
    id: str
    owner: str
    open: Literal[0, 1]


class SavedTrip(Trip):
    id: str
    owner: str
    weight: int = Field(ge=0, description="Peso restante em kg")
    volume: int = Field(ge=0, description="Volume restante em litros")


class SavedOffer(Offer):
    id: str
    origin: str
    destination: str
    vehicle: str
    status: Literal["Pendente", "Aceita", "Encerrada"]


class Dashboard(BaseModel):
    cargo: list[SavedCargo]
    trips: list[SavedTrip]
    offers: list[SavedOffer]


class Error(BaseModel):
    detail: str


def errors(*codes):
    descriptions = {
        401: "Credenciais inválidas ou sessão expirada.",
        403: "Perfil sem permissão para esta operação.",
        404: "Proposta inexistente ou pertencente a outro solicitante.",
        409: "Conflito com o estado atual, disponibilidade ou unicidade.",
        503: "Banco de dados indisponível.",
    }
    return {code: {"model": Error, "description": descriptions[code]} for code in codes}


# Contratos da API do mercado de fretes (/market).
class MarketVehicle(BaseModel):
    id: str
    owner: str
    model: str
    plate: str
    max_weight: int
    max_volume: int
    photo: str


class MarketTrip(BaseModel):
    id: str
    owner: str
    vehicle: str
    origin: str
    destination: str
    weight: int
    volume: int
    departure: str | None = None
    vehicle_id: str | None = None


class MarketLoad(BaseModel):
    id: str
    owner: str
    origin: str
    destination: str
    weight: int
    volume: int
    open: int
    pickup: str | None = None
    description: str | None = None
    photo: str | None = None


class MarketOffer(BaseModel):
    id: str
    price: int
    vehicle: str
    origin: str
    destination: str
    description: str | None = None
    status: Literal["Pendente", "Aceita", "Encerrada", "Incompatível"]
    plate: str | None = None
    direction: Literal["Enviada", "Recebida"]
    cargo_id: str
    trip_id: str
    pickup: str | None = None
    departure: str | None = None
    counterpart: str


class MarketMine(BaseModel):
    vehicles: list[MarketVehicle]
    trips: list[MarketTrip]
    loads: list[MarketLoad]
    offers: list[MarketOffer]


class MarketFeedItem(BaseModel):
    id: str
    origin: str
    destination: str
    weight: int
    volume: int
    title: str | None = None
    day: str | None = None
    photo: str | None = None
