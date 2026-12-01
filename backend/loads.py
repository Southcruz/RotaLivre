from uuid import uuid4
from .repository import database


def register(body, owner):
    key = uuid4().hex
    with database() as q:
        q("INSERT INTO cargo(id,owner,origin,destination,weight,volume) VALUES (?,?,?,?,?,?)",
          (key,owner,body.origin,body.destination,body.weight,body.volume))
    return {"id":key}
