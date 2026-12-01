import base64
import binascii
import re
from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .identity import current, role
from .repository import database
from .schemas import (
    Amount, Cargo, Created, Label, MarketFeedItem, MarketMine, normalize_locality,
)

router = APIRouter(prefix="/market", tags=["Mercado de fretes"])


class Photo(BaseModel):
    photo: str = Field(default="", max_length=700_000)

    @field_validator("photo")
    @classmethod
    def validate_photo(cls, value):
        if not value:
            return value
        prefix, separator, encoded = value.partition(",")
        signatures = {
            "data:image/png;base64": b"\x89PNG\r\n\x1a\n",
            "data:image/jpeg;base64": b"\xff\xd8\xff",
        }
        if not separator or prefix not in signatures:
            raise ValueError("Escolha uma imagem JPEG ou PNG.")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as error:
            raise ValueError("Imagem inválida.") from error
        if len(raw) > 512_000 or not raw.startswith(signatures[prefix]):
            raise ValueError("Imagem inválida ou maior que 500 KB.")
        return value


class Vehicle(Photo):
    model: Label
    plate: str
    max_weight: Amount
    max_volume: Amount

    @field_validator("plate")
    @classmethod
    def normalize_plate(cls, value):
        plate = value.upper().strip().replace("-", "")
        if not re.fullmatch(r"[A-Z]{3}[0-9][A-Z0-9][0-9]{2}", plate):
            raise ValueError("Use ABC1234 ou ABC1D23.")
        return plate


class DatedRoute(Cargo):
    day: date

    @field_validator("day")
    @classmethod
    def validate_day(cls, value):
        if value < date.today():
            raise ValueError("Escolha hoje ou uma data futura.")
        return value


class Load(DatedRoute, Photo):
    description: str = Field(min_length=2, max_length=160)


class Journey(DatedRoute):
    vehicle_id: Label


class UpdateLoad(Load):
    pass


class UpdateJourney(Journey):
    pass


def rows(cursor):
    return [dict(row) for row in cursor]


@router.post("/vehicles", status_code=201, response_model=Created)
def add_vehicle(body: Vehicle, user=Depends(current)):
    role(user, "transportador")
    key = uuid4().hex
    with database() as q:
        result = q("""
            INSERT INTO vehicles VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(owner,plate) DO NOTHING
        """, (key, user["id"], body.model, body.plate, body.max_weight,
              body.max_volume, body.photo))
        if not result.rowcount:
            raise HTTPException(409, "Essa placa já está na sua garagem.")
    return {"id": key}


@router.post("/trips", status_code=201, response_model=Created)
def publish_trip(body: Journey, user=Depends(current)):
    role(user, "transportador")
    key = uuid4().hex
    with database() as q:
        vehicle = q("SELECT * FROM vehicles WHERE id=? AND owner=?",
                    (body.vehicle_id, user["id"])).fetchone()
        if not vehicle:
            raise HTTPException(404, "Veículo não encontrado na sua garagem.")
        if body.weight > vehicle["max_weight"] or body.volume > vehicle["max_volume"]:
            raise HTTPException(422, "O espaço livre excede a capacidade do veículo.")
        q("""INSERT INTO trips(id,owner,vehicle,origin,destination,weight,volume)
             VALUES (?,?,?,?,?,?,?)""",
          (key, user["id"], vehicle["model"], body.origin, body.destination,
           body.weight, body.volume))
        q("INSERT INTO trip_details VALUES (?,?,?)",
          (key, body.vehicle_id, body.day.isoformat()))
    return {"id": key}


@router.post("/loads", status_code=201, response_model=Created)
def publish_load(body: Load, user=Depends(current)):
    role(user, "solicitante")
    key = uuid4().hex
    with database() as q:
        q("""INSERT INTO cargo(id,owner,origin,destination,weight,volume)
             VALUES (?,?,?,?,?,?)""",
          (key, user["id"], body.origin, body.destination, body.weight, body.volume))
        q("INSERT INTO cargo_details VALUES (?,?,?,?)",
          (key, body.description, body.day.isoformat(), body.photo))
    return {"id": key}


@router.get("/mine", response_model=MarketMine)
def mine(user=Depends(current)):
    owner = user["id"]
    with database() as q:
        result = {
            "vehicles": rows(q("SELECT * FROM vehicles WHERE owner=? ORDER BY model", (owner,))),
            "trips": rows(q("""
                SELECT t.*,d.departure,d.vehicle_id FROM trips t
                LEFT JOIN trip_details d ON d.trip=t.id WHERE t.owner=?
                ORDER BY d.departure,t.id
            """, (owner,))),
            "loads": rows(q("""
                SELECT c.*,d.pickup,d.description,d.photo FROM cargo c
                LEFT JOIN cargo_details d ON d.cargo=c.id WHERE c.owner=?
                ORDER BY d.pickup,c.id
            """, (owner,))),
            "offers": rows(q("""
                SELECT o.id,o.price,t.vehicle,c.origin,c.destination,
                       d.description,
                       CASE WHEN x.offer=o.id THEN 'Aceita'
                            WHEN c.open=0 THEN 'Encerrada' ELSE 'Pendente' END AS status,
                       CASE WHEN x.offer=o.id THEN v.plate ELSE NULL END AS plate,
                       CASE WHEN t.owner=? THEN 'Enviada' ELSE 'Recebida' END AS direction,
                       c.id AS cargo_id,t.id AS trip_id,d.pickup,td.departure,
                       c.weight AS cargo_weight,c.volume AS cargo_volume,
                       t.origin AS trip_origin,t.destination AS trip_destination,
                       t.weight AS trip_weight,t.volume AS trip_volume,
                       CASE WHEN t.owner=? THEN requester.email ELSE transporter.email END AS counterpart
                FROM offers o JOIN trips t ON t.id=o.trip JOIN cargo c ON c.id=o.cargo
                JOIN users requester ON requester.id=c.owner
                JOIN users transporter ON transporter.id=t.owner
                LEFT JOIN transports x ON x.cargo=c.id
                LEFT JOIN trip_details td ON td.trip=t.id
                LEFT JOIN vehicles v ON v.id=td.vehicle_id
                LEFT JOIN cargo_details d ON d.cargo=c.id
                WHERE c.owner=? OR t.owner=? ORDER BY o.id DESC
            """, (owner, owner, owner, owner))),
        }
        today = date.today().isoformat()
        for offer in result["offers"]:
            if offer["status"] == "Pendente" and (
                normalize_locality(offer["origin"]) != normalize_locality(offer["trip_origin"])
                or normalize_locality(offer["destination"]) != normalize_locality(offer["trip_destination"])
                or offer["cargo_weight"] > offer["trip_weight"]
                or offer["cargo_volume"] > offer["trip_volume"]
            ):
                offer["status"] = "Incompatível"
            if offer["status"] == "Pendente" and (
                (offer["pickup"] and offer["pickup"] < today)
                or (offer["departure"] and offer["departure"] < today)
                or (offer["pickup"] and offer["departure"] and offer["pickup"] != offer["departure"])
            ):
                offer["status"] = "Incompatível"
            for key in ("trip_origin", "trip_destination", "trip_weight", "trip_volume", "cargo_weight", "cargo_volume"):
                offer.pop(key, None)
        return result


@router.put("/loads/{key}", response_model=Created)
def update_load(key: str, body: UpdateLoad, user=Depends(current)):
    role(user, "solicitante")
    with database() as q:
        row = q("SELECT open FROM cargo WHERE id=? AND owner=?", (key, user["id"])).fetchone()
        if not row:
            raise HTTPException(404, "Pedido não encontrado na sua conta.")
        if not row["open"]:
            raise HTTPException(409, "Este pedido já foi contratado e não pode ser editado.")
        q("UPDATE cargo SET origin=?,destination=?,weight=?,volume=? WHERE id=? AND owner=?",
          (body.origin, body.destination, body.weight, body.volume, key, user["id"]))
        q("""INSERT INTO cargo_details(cargo,description,pickup,photo) VALUES (?,?,?,?)
             ON CONFLICT(cargo) DO UPDATE SET description=excluded.description,
             pickup=excluded.pickup,photo=CASE WHEN excluded.photo='' THEN cargo_details.photo ELSE excluded.photo END""",
          (key, body.description, body.day.isoformat(), body.photo))
    return {"id": key}


@router.put("/trips/{key}", response_model=Created)
def update_trip(key: str, body: UpdateJourney, user=Depends(current)):
    role(user, "transportador")
    with database() as q:
        trip = q("SELECT * FROM trips WHERE id=? AND owner=?", (key, user["id"])).fetchone()
        if not trip:
            raise HTTPException(404, "Viagem não encontrada na sua conta.")
        if q("SELECT 1 FROM transports x JOIN offers o ON o.id=x.offer WHERE o.trip=?", (key,)).fetchone():
            raise HTTPException(409, "Esta viagem já possui frete contratado e não pode ser editada.")
        vehicle = q("SELECT * FROM vehicles WHERE id=? AND owner=?", (body.vehicle_id, user["id"])).fetchone()
        if not vehicle:
            raise HTTPException(404, "Veículo não encontrado na sua garagem.")
        if body.weight > vehicle["max_weight"] or body.volume > vehicle["max_volume"]:
            raise HTTPException(422, "O espaço livre excede a capacidade do veículo.")
        q("UPDATE trips SET vehicle=?,origin=?,destination=?,weight=?,volume=? WHERE id=? AND owner=?",
          (vehicle["model"], body.origin, body.destination, body.weight, body.volume, key, user["id"]))
        q("""INSERT INTO trip_details(trip,vehicle_id,departure) VALUES (?,?,?)
             ON CONFLICT(trip) DO UPDATE SET vehicle_id=excluded.vehicle_id,departure=excluded.departure""",
          (key, body.vehicle_id, body.day.isoformat()))
    return {"id": key}


@router.get("/trips/available", response_model=list[MarketFeedItem])
def available_trips(user=Depends(current)):
    """Lista viagens de outros transportadores com capacidade e data disponíveis.

    Essa vitrine permite que solicitantes descubram viagens antes mesmo de
    cadastrarem uma carga. O envio de proposta continua condicionado ao matching.
    """
    if user["role"] != "solicitante":
        raise HTTPException(403, "Esta vitrine está disponível para solicitantes.")
    today = date.today().isoformat()
    with database() as q:
        return rows(q("""SELECT t.id,t.origin,t.destination,t.weight,t.volume,
                              t.vehicle AS title,td.departure AS day,v.photo
                       FROM trips t
                       LEFT JOIN trip_details td ON td.trip=t.id
                       LEFT JOIN vehicles v ON v.id=td.vehicle_id
                       WHERE t.owner<>? AND t.weight>0 AND t.volume>0
                         AND (td.departure IS NULL OR td.departure>=?)
                       ORDER BY td.departure,t.id""", (user["id"], today)))


@router.get("/feed/{key}", response_model=list[MarketFeedItem])
def feed(key: str, user=Depends(current)):
    # As localidades são comparadas sem acentos/caixa, mas a grafia original
    # continua preservada para exibição ao usuário.
    today = date.today().isoformat()
    base = """
        FROM cargo c JOIN trips t
          ON c.weight<=t.weight AND c.volume<=t.volume
        LEFT JOIN cargo_details cd ON cd.cargo=c.id
        LEFT JOIN trip_details td ON td.trip=t.id
        LEFT JOIN vehicles v ON v.id=td.vehicle_id
        WHERE c.owner<>t.owner AND c.open=1
          AND (cd.pickup IS NULL OR td.departure IS NULL OR cd.pickup=td.departure)
          AND (cd.pickup IS NULL OR cd.pickup>=?)
          AND (td.departure IS NULL OR td.departure>=?)
    """
    with database() as q:
        if user["role"] == "transportador":
            sql = """SELECT c.id,c.origin,c.destination,c.weight,c.volume,
                            cd.description AS title,cd.pickup AS day,cd.photo,
                            t.origin AS trip_origin,t.destination AS trip_destination """ + base
            found = rows(q(sql + " AND t.id=? AND t.owner=? ORDER BY cd.pickup,c.id",
                           (today, today, key, user["id"])))
            return [{k:v for k,v in row.items() if k not in ("trip_origin","trip_destination")}
                    for row in found
                    if normalize_locality(row["origin"]) == normalize_locality(row["trip_origin"])
                    and normalize_locality(row["destination"]) == normalize_locality(row["trip_destination"])]
        sql = """SELECT t.id,t.origin,t.destination,t.weight,t.volume,
                        t.vehicle AS title,td.departure AS day,v.photo,
                        c.origin AS cargo_origin,c.destination AS cargo_destination """ + base
        found = rows(q(sql + " AND c.id=? AND c.owner=? ORDER BY td.departure,t.id",
                       (today, today, key, user["id"])))
        return [{k:v for k,v in row.items() if k not in ("cargo_origin","cargo_destination")}
                for row in found
                if normalize_locality(row["origin"]) == normalize_locality(row["cargo_origin"])
                and normalize_locality(row["destination"]) == normalize_locality(row["cargo_destination"])]


@router.get("/loads/available", response_model=list[MarketFeedItem])
def available_loads(user=Depends(current)):
    role(user, "transportador")
    with database() as q:
        return rows(q("""SELECT c.id,c.origin,c.destination,c.weight,c.volume,
                        d.description AS title,d.pickup AS day,d.photo
                        FROM cargo c LEFT JOIN cargo_details d ON d.cargo=c.id
                        WHERE c.owner<>? AND c.open=1 AND (d.pickup IS NULL OR d.pickup>=?)
                        ORDER BY d.pickup,c.id""",(user["id"],date.today().isoformat())))
