"""Dados fictícios criados apenas em um banco SQLite local vazio."""
from datetime import date, timedelta
from .repository import migrate, database, database_engine
from .identity import signup

def preparar():
    if database_engine() != "sqlite":
        return
    migrate()
    with database() as q:
        if q("SELECT 1 FROM users LIMIT 1").fetchone():
            return
        ids = {}
        for perfil in ("solicitante","transportador"):
            email = perfil+"@demo.test"
            signup(q,email,"RotaDemo2026",perfil)
            ids[perfil] = q("SELECT id FROM users WHERE email=?",(email,)).fetchone()["id"]
        partida, chegada = "Arapiraca - AL", "Maceió - AL"
        dia = (date.today()+timedelta(days=7)).isoformat()
        q("INSERT INTO vehicles VALUES (?,?,?,?,?,?,?)",("veic-demo",ids["transportador"],"Fiat Ducato","DEM1A23",800,2000,""))
        q("INSERT INTO trips VALUES (?,?,?,?,?,?,?)",("viagem-demo",ids["transportador"],"Fiat Ducato",partida,chegada,300,600))
        q("INSERT INTO trip_details VALUES (?,?,?)",("viagem-demo","veic-demo",dia))
        q("INSERT INTO cargo VALUES (?,?,?,?,?,?,1)",("carga-demo",ids["solicitante"],partida,chegada,100,50))
        q("INSERT INTO cargo_details VALUES (?,?,?,?)",("carga-demo","Caixas de livros",dia,""))
