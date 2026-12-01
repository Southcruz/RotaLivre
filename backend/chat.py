from time import time_ns
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from .identity import current
from .repository import database

router = APIRouter(prefix="/chats", tags=["Conversas"])

class Thread(BaseModel):
    id: str
    title: str

class MessageInput(BaseModel):
    body: str = Field(min_length=1, max_length=1500)

    @field_validator("body")
    @classmethod
    def trim(cls, value):
        if not value.strip():
            raise ValueError("Escreva uma mensagem.")
        return value.strip()

class Message(MessageInput):
    id: str
    mine: bool
    sent: int

def participant(q, key, uid):
    if not q("SELECT 1 FROM chats WHERE id=? AND (guest=? OR owner=?)",(key,uid,uid)).fetchone():
        raise HTTPException(404,"Conversa não encontrada.")

@router.post("/start/{kind}/{key}",response_model=Thread)
def start(kind: Literal["cargo","trip"], key: str, user=Depends(current)):
    table = "cargo" if kind=="cargo" else "trips"
    uid=user["id"]
    with database() as q:
        row=q("SELECT owner,origin,destination FROM "+table+" WHERE id=?",(key,)).fetchone()
        if not row or row["owner"]==uid:
            raise HTTPException(404,"Anúncio de outro usuário não encontrado.")
        title=("Carga" if kind=="cargo" else "Viagem")+" · "+row["origin"]+" → "+row["destination"]
        q("INSERT INTO chats VALUES (?,?,?,?,?,?) ON CONFLICT(kind,listing,guest) DO NOTHING",
          (uuid4().hex,kind,key,uid,row["owner"],title))
        return dict(q("SELECT id,title FROM chats WHERE kind=? AND listing=? AND guest=?",(kind,key,uid)).fetchone())

@router.get("",response_model=list[Thread])
def inbox(user=Depends(current)):
    uid=user["id"]
    with database() as q:
        return [dict(r) for r in q("""SELECT c.id,c.title FROM chats c LEFT JOIN chat_messages m ON m.chat=c.id
            WHERE c.guest=? OR c.owner=? GROUP BY c.id,c.title ORDER BY COALESCE(MAX(m.sent),0) DESC,c.id""",(uid,uid))]

@router.get("/{key}/messages",response_model=list[Message])
def messages(key:str,user=Depends(current)):
    with database() as q:
        participant(q,key,user["id"])
        return [dict(r) for r in q("SELECT id,body,sent,sender=? AS mine FROM chat_messages WHERE chat=? ORDER BY sent,id",(user["id"],key))]

@router.post("/{key}/messages",response_model=Message)
def send(key:str, data:MessageInput,user=Depends(current)):
    with database() as q:
        participant(q,key,user["id"])
        msg=Message(id=uuid4().hex,body=data.body,sent=time_ns()//1000000,mine=True)
        q("INSERT INTO chat_messages VALUES (?,?,?,?,?)",(msg.id,key,user["id"],msg.body,msg.sent))
        return msg
