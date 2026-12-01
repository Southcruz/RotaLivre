from uuid import uuid4
from .repository import database


def register(body, owner):
    key = uuid4().hex
    with database() as q:
        q("INSERT INTO trips VALUES (?,?,?,?,?,?,?)",(key,owner,body.vehicle,body.origin,body.destination,body.weight,body.volume))
    return {"id":key}
