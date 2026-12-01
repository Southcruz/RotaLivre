from uuid import uuid4
from fastapi import HTTPException
from .matching import compatible


def submit(q, body, owner):
    if not compatible(q, body.trip, owner, body.cargo):
        raise HTTPException(409, "Carga incompatível ou indisponível.")
    existing = q("SELECT id FROM offers WHERE trip=? AND cargo=?",
                 (body.trip, body.cargo)).fetchone()
    if existing:
        current = q("SELECT price FROM offers WHERE id=?", (existing["id"],)).fetchone()
        if q("SELECT 1 FROM transports WHERE offer=?", (existing["id"],)).fetchone():
            raise HTTPException(409, "Este frete já foi contratado.")
        if current["price"] == body.price:
            raise HTTPException(409, "Proposta já enviada com este valor.")
        q("UPDATE offers SET price=? WHERE id=?", (body.price, existing["id"]))
        return {"id": existing["id"]}
    key = uuid4().hex
    q("INSERT INTO offers VALUES (?,?,?,?)", (key, body.trip, body.cargo, body.price))
    return {"id": key}


def accept(q, offer, owner):
    row = q("""SELECT o.cargo,o.trip,c.weight,c.volume,t.owner AS trip_owner
               FROM offers o JOIN cargo c ON c.id=o.cargo
               JOIN trips t ON t.id=o.trip WHERE o.id=? AND c.owner=?""",
            (offer, owner)).fetchone()
    if not row:
        raise HTTPException(404, "Proposta não encontrada.")
    if not compatible(q, row["trip"], row["trip_owner"], row["cargo"]):
        raise HTTPException(409, "A proposta ficou incompatível após uma edição. Solicite uma nova proposta.")
    if not q("UPDATE cargo SET open=0 WHERE id=? AND open=1", (row["cargo"],)).rowcount:
        raise HTTPException(409, "Carga já contratada.")
    w, v = row["weight"], row["volume"]
    if not q("""UPDATE trips SET weight=weight-?,volume=volume-?
                WHERE id=? AND weight>=? AND volume>=?""", (w,v,row["trip"],w,v)).rowcount:
        raise HTTPException(409, "Capacidade da viagem insuficiente.")
    q("INSERT INTO transports VALUES (?,?)", (row["cargo"], offer))
