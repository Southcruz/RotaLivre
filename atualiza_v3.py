from pathlib import Path
from textwrap import dedent
import os
import shutil
import sqlite3
import sys

origem = Path(__file__).resolve().parent
destino = origem.parent / "RotaLivre_v3"

if not (origem / "backend" / "matching.py").is_file():
    sys.exit("Coloque atualizar_v3.py dentro da pasta RotaLivre_v2.")
if destino.exists():
    sys.exit(f"A pasta {destino} já existe. Escolha outro destino antes de continuar.")

shutil.copytree(
    origem,
    destino,
    ignore=shutil.ignore_patterns(
        ".git", ".venv", "__pycache__", "dist", "*.db", "*.db-*",
        ".env", "atualizar_v3.py"
    )
)

# Faz uma cópia consistente do banco local, inclusive se estiver em modo WAL.
if (origem / "rota.db").is_file():
    with sqlite3.connect(origem / "rota.db") as antigo:
        with sqlite3.connect(destino / "rota.db") as novo:
            antigo.backup(novo)


def gravar(nome, texto):
    caminho = destino / nome
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(dedent(texto).strip() + "\n", encoding="utf-8")


def acrescentar(nome, texto):
    with (destino / nome).open("a", encoding="utf-8") as arquivo:
        arquivo.write("\n" + dedent(texto).strip() + "\n")


acrescentar("backend/001_initial.sql", """
CREATE TABLE IF NOT EXISTS vehicles (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES users(id),
    model TEXT NOT NULL,
    plate TEXT NOT NULL,
    max_weight INTEGER NOT NULL CHECK (max_weight > 0),
    max_volume INTEGER NOT NULL CHECK (max_volume > 0),
    photo TEXT NOT NULL DEFAULT '',
    UNIQUE(owner, plate)
);
CREATE TABLE IF NOT EXISTS trip_details (
    trip TEXT PRIMARY KEY REFERENCES trips(id),
    vehicle_id TEXT NOT NULL REFERENCES vehicles(id),
    departure TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cargo_details (
    cargo TEXT PRIMARY KEY REFERENCES cargo(id),
    description TEXT NOT NULL,
    pickup TEXT NOT NULL,
    photo TEXT NOT NULL DEFAULT ''
);
""")

gravar("backend/market.py", r'''
import base64
import binascii
import re
from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from .identity import current, role
from .repository import database
from .schemas import Amount, Cargo, Label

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


def rows(cursor):
    return [dict(row) for row in cursor]


@router.post("/vehicles", status_code=201)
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


@router.post("/trips", status_code=201)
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


@router.post("/loads", status_code=201)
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


@router.get("/mine")
def mine(user=Depends(current)):
    owner = user["id"]
    with database() as q:
        return {
            "vehicles": rows(q("SELECT * FROM vehicles WHERE owner=? ORDER BY model", (owner,))),
            "trips": rows(q("""
                SELECT t.*,d.departure FROM trips t
                LEFT JOIN trip_details d ON d.trip=t.id WHERE t.owner=?
                ORDER BY d.departure,t.id
            """, (owner,))),
            "loads": rows(q("""
                SELECT c.*,d.pickup,d.description FROM cargo c
                LEFT JOIN cargo_details d ON d.cargo=c.id WHERE c.owner=?
                ORDER BY d.pickup,c.id
            """, (owner,))),
            "offers": rows(q("""
                SELECT o.id,o.price,t.vehicle,c.origin,c.destination,
                       d.description,
                       CASE WHEN x.offer=o.id THEN 'Aceita'
                            WHEN c.open=0 THEN 'Encerrada' ELSE 'Pendente' END AS status,
                       CASE WHEN x.offer=o.id THEN v.plate ELSE NULL END AS plate
                FROM offers o JOIN trips t ON t.id=o.trip JOIN cargo c ON c.id=o.cargo
                LEFT JOIN transports x ON x.cargo=c.id
                LEFT JOIN trip_details td ON td.trip=t.id
                LEFT JOIN vehicles v ON v.id=td.vehicle_id
                LEFT JOIN cargo_details d ON d.cargo=c.id
                WHERE c.owner=? OR t.owner=? ORDER BY o.id
            """, (owner, owner))),
        }


@router.get("/feed/{key}")
def feed(key: str, user=Depends(current)):
    # Um registro antigo pode não ter data. Nesse caso, preservamos a busca da v2.
    base = """
        FROM cargo c JOIN trips t
          ON c.origin=t.origin AND c.destination=t.destination
         AND c.weight<=t.weight AND c.volume<=t.volume
        LEFT JOIN cargo_details cd ON cd.cargo=c.id
        LEFT JOIN trip_details td ON td.trip=t.id
        LEFT JOIN vehicles v ON v.id=td.vehicle_id
        WHERE c.open=1
          AND (cd.pickup IS NULL OR td.departure IS NULL OR cd.pickup=td.departure)
          AND (cd.pickup IS NULL OR cd.pickup>=?)
          AND (td.departure IS NULL OR td.departure>=?)
    """
    today = date.today().isoformat()
    with database() as q:
        if user["role"] == "transportador":
            sql = """SELECT c.id,c.origin,c.destination,c.weight,c.volume,
                            cd.description AS title,cd.pickup AS day,cd.photo """ + base
            return rows(q(sql + " AND t.id=? AND t.owner=? ORDER BY cd.pickup,c.id",
                          (today, today, key, user["id"])))
        sql = """SELECT t.id,t.origin,t.destination,t.weight,t.volume,
                        t.vehicle AS title,td.departure AS day,v.photo """ + base
        return rows(q(sql + " AND c.id=? AND c.owner=? ORDER BY td.departure,t.id",
                      (today, today, key, user["id"])))
''')

# A validação de data precisa existir também na API de propostas.
# Assim, chamar a rota diretamente respeita a mesma regra do feed.
matching = destino / "backend/matching.py"
texto = matching.read_text()
marco = "WHERE c.open = 1 AND t.id = ? AND t.owner = ?"
if texto.count(marco) != 1:
    sys.exit("A versão de matching.py diverge da v2 esperada. A pasta original foi preservada.")
texto = texto.replace(marco, """
    LEFT JOIN cargo_details cd ON cd.cargo=c.id
    LEFT JOIN trip_details td ON td.trip=t.id
    WHERE c.open = 1 AND t.id = ? AND t.owner = ?
      AND (cd.pickup IS NULL OR td.departure IS NULL OR cd.pickup=td.departure)
      AND (cd.pickup IS NULL OR cd.pickup>=CAST(CURRENT_DATE AS TEXT))
      AND (td.departure IS NULL OR td.departure>=CAST(CURRENT_DATE AS TEXT))
""")
matching.write_text(texto)

acrescentar("backend/main.py", """
from .market import router as market_router
app.include_router(market_router)
""")

gravar("frontend/index.html", '''
<!doctype html>
<html lang="pt-BR"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rota Livre · Fretes</title><link rel="stylesheet" href="style.css">
</head><body>
<header><b>↗ Rota Livre</b><button id="exit" hidden>Sair</button></header>
<main>
<section id="access"><h1>Central de fretes</h1>
<p>Encontre espaço para sua carga ou um frete para sua próxima viagem.</p>
<form id="auth">
<label>E-mail<input name="email" type="email" required></label>
<label>Senha<input name="password" type="password" minlength="8" required></label>
<label>Perfil para nova conta<select name="role"><option>solicitante</option><option>transportador</option></select></label>
<div><button>Entrar</button> <button value="new">Criar conta</button></div></form></section>

<section id="panel" hidden><h1 id="title"></h1>
<nav><button id="publish"></button> <button id="garageBtn">Minha garagem</button>
<button id="refresh">Atualizar</button></nav>
<section id="garage" hidden><h2>Minha garagem</h2><div id="vehicles"></div>
<form id="vehicleForm">
<label>Modelo<input name="model" required placeholder="Ex.: Fiat Fiorino"></label>
<label>Placa<input name="plate" maxlength="8" required placeholder="ABC1D23"></label>
<label>Capacidade máxima (kg)<input name="max_weight" type="number" min="1" required></label>
<label>Volume máximo (litros)<input name="max_volume" type="number" min="1" required></label>
<label>Foto do veículo<input name="photo" type="file" accept="image/jpeg,image/png"></label>
<button>Salvar veículo</button></form></section>

<section id="editor" hidden><h2 id="formTitle"></h2><form id="route">
<label id="vehicleField">Veículo<select name="vehicle_id"></select></label>
<label id="descField">Descrição da carga<input name="description" maxlength="160" placeholder="Ex.: 4 caixas de livros"></label>
<label>Município de origem<input name="origin" required placeholder="Arapiraca - AL"></label>
<label>Município de destino<input name="destination" required placeholder="Maceió - AL"></label>
<label id="dateField">Data<input type="date" name="day" required></label>
<label><span id="weightLabel"></span><input type="number" name="weight" min="1" required></label>
<label><span id="volumeLabel"></span><input type="number" name="volume" min="1" required></label>
<label id="photoField">Foto da carga<input type="file" name="photo" accept="image/jpeg,image/png"></label>
<div><button type="button" id="mapBtn">Conferir no mapa</button> <button>Publicar</button></div>
</form><div id="map"></div></section>

<h2 id="feedTitle"></h2><label id="selectorLabel">Selecione o cadastro
<select id="selector"></select></label><div id="feed"></div>
<h2>Minhas propostas</h2><div id="offers"></div>
</section><p id="notice" role="status" aria-live="polite"></p>
</main><script src="config.js"></script><script src="app.js"></script></body></html>
''')

gravar("frontend/app.js", r'''
const el = id => document.getElementById(id);
let session;
try { session = JSON.parse(sessionStorage.getItem('session')); }
catch { session = null; }
let mine = {};
let working = false;
const driver = () => session?.role === 'transportador';

function clearSession() {
  session = null;
  sessionStorage.removeItem('session');
  el('access').hidden = false;
  el('panel').hidden = el('exit').hidden = true;
  for (const id of ['feed','offers','map','vehicles','selector'])
    el(id).replaceChildren();
  el('editor').hidden = el('garage').hidden = true;
  el('route').reset();
  el('vehicleForm').reset();
}

async function api(path, body) {
  const headers = {};
  if (session) headers.Authorization = 'Bearer ' + session.token;
  if (body) headers['Content-Type'] = 'application/json';
  let response;
  try {
    response = await fetch(window.API_URL + path, {
      headers, method: body ? 'POST' : 'GET',
      ...(body ? {body: JSON.stringify(body)} : {})
    });
  } catch {
    throw Error('Não foi possível alcançar a API. Confira o terminal do servidor.');
  }
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && session) clearSession();
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map(x => x.msg).join(' · ') : data.detail;
    throw Error(detail || 'Não foi possível concluir a operação.');
  }
  return data;
}

async function run(task) {
  if (working) return;
  working = true;
  el('notice').textContent = 'Carregando…';
  try { el('notice').textContent = await task() || ''; }
  catch (error) { el('notice').textContent = error.message; }
  finally { working = false; }
}

function card(parent, title, detail, photo) {
  const item = document.createElement('article');
  if (photo) {
    const image = document.createElement('img');
    image.src = photo;
    image.alt = title;
    image.loading = 'lazy';
    image.className = 'freight-photo';
    item.append(image);
  }
  const heading = document.createElement('h3');
  heading.textContent = title;
  const p = document.createElement('p');
  p.textContent = detail;
  item.append(heading,p);
  el(parent).append(item);
  return item;
}

function action(parent, label, task) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = label;
  button.onclick = () => run(task);
  parent.append(button);
}

async function readPhoto(file) {
  if (!file?.size) return '';
  if (!['image/jpeg','image/png'].includes(file.type) || file.size > 512000)
    throw Error('Escolha uma foto JPG ou PNG de até 500 KB.');
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(Error('Não foi possível ler a foto.'));
    reader.readAsDataURL(file);
  });
}

function options(select, entries, label) {
  const previous = select.value;
  select.replaceChildren(...entries.map(item => new Option(label(item),item.id)));
  if (entries.some(item => item.id === previous)) select.value = previous;
}

const routeName = row => `${row.origin} → ${row.destination}`;
const capacity = row => `${row.weight} kg · ${row.volume} L`;
const money = cents => (cents/100).toLocaleString('pt-BR',{
  style:'currency',currency:'BRL'
});

async function feed() {
  const key = el('selector').value;
  el('feed').replaceChildren();
  if (!key) {
    el('feed').textContent = driver()
      ? 'Publique uma viagem para procurar cargas.'
      : 'Publique uma carga para encontrar viagens.';
    return;
  }
  const entries = await api('/market/feed/' + key);
  if (!entries.length)
    el('feed').textContent = 'Nenhum resultado com esta rota, data e capacidade.';
  for (const row of entries) {
    const item = card('feed',row.title || 'Carga',
      `${routeName(row)} · ${row.day || 'Data a combinar'} · ${capacity(row)}`,row.photo);
    if (driver()) {
      const label = document.createElement('label');
      label.textContent = 'Preço do frete (R$)';
      const input = document.createElement('input');
      Object.assign(input,{type:'number',min:'0.01',step:'0.01',required:true});
      label.append(input);
      item.append(label);
      action(item,'Enviar proposta',async () => {
        if (!input.reportValidity()) return;
        await api('/offers',{trip:key,cargo:row.id,price:Math.round(input.valueAsNumber*100)});
        await refresh();
        return 'Proposta enviada ao solicitante.';
      });
    }
  }
}

async function refresh() {
  mine = await api('/market/mine');
  const entries = driver() ? mine.trips : mine.loads.filter(c => c.open);
  options(el('selector'),entries,r =>
    `${r.description || r.vehicle || 'Carga'} · ${routeName(r)} · ${capacity(r)}`
  );
  options(el('route').elements.vehicle_id,mine.vehicles,v => `${v.model} · ${v.plate}`);
  el('vehicles').replaceChildren();
  for (const v of mine.vehicles)
    card('vehicles',v.model,`${v.plate} · ${v.max_weight} kg · ${v.max_volume} L`,v.photo);
  el('offers').textContent = mine.offers.length ? '' : 'Nenhuma proposta recebida ou enviada.';
  for (const o of mine.offers) {
    const item = card('offers',o.description || 'Frete',
      `${routeName(o)} · ${o.vehicle} · ${money(o.price)} · ${o.status}` +
      (o.plate ? ` · Placa ${o.plate}` : ''));
    if (!driver() && o.status === 'Pendente')
      action(item,'Aceitar proposta',async () => {
        await api('/offers/'+o.id+'/accept',{});
        await refresh();
        return 'Frete contratado.';
      });
  }
  await feed();
}

async function show() {
  if (!session) { clearSession(); return; }
  el('access').hidden = true;
  el('panel').hidden = el('exit').hidden = false;
  el('title').textContent = driver() ? 'Painel do transportador' : 'Painel do solicitante';
  el('publish').textContent = el('formTitle').textContent =
    driver() ? 'Publicar viagem' : 'Publicar carga';
  el('feedTitle').textContent = driver() ? 'Cargas compatíveis' : 'Viagens compatíveis';
  el('weightLabel').textContent = driver() ? 'Peso livre na viagem (kg)' : 'Peso da carga (kg)';
  el('volumeLabel').textContent = driver() ? 'Volume livre na viagem (litros)' : 'Volume da carga (litros)';
  el('garageBtn').hidden = el('vehicleField').hidden = !driver();
  el('descField').hidden = el('photoField').hidden = driver();
  el('route').elements.vehicle_id.required = driver();
  el('route').elements.description.required = !driver();
  await refresh();
}

el('auth').onsubmit = e => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.target));
  const create = e.submitter?.value === 'new';
  run(async () => {
    if (create) await api('/accounts',data);
    session = await api('/login',{email:data.email,password:data.password});
    sessionStorage.setItem('session',JSON.stringify(session));
    e.target.reset();
    await show();
  });
};

el('vehicleForm').onsubmit = e => {
  e.preventDefault();
  const form = e.target;
  run(async () => {
    const data = Object.fromEntries(new FormData(form));
    data.photo = await readPhoto(data.photo);
    await api('/market/vehicles',data);
    form.reset();
    await refresh();
    return 'Veículo salvo na garagem.';
  });
};

el('route').onsubmit = e => {
  e.preventDefault();
  const form = e.target;
  run(async () => {
    const data = Object.fromEntries(new FormData(form));
    if (driver()) {
      delete data.photo; delete data.description;
    } else {
      delete data.vehicle_id;
      data.photo = await readPhoto(data.photo);
    }
    const result = await api(driver()?'/market/trips':'/market/loads',data);
    form.reset();
    el('map').replaceChildren();
    el('editor').hidden = true;
    await refresh();
    el('selector').value = result.id;
    await feed();
    return driver() ? 'Viagem publicada.' : 'Carga publicada.';
  });
};

el('mapBtn').onclick = () => {
  const form = el('route').elements;
  const start = form.origin.value.trim();
  const end = form.destination.value.trim();
  if (!start || !end) {
    el('notice').textContent = 'Preencha a origem e o destino para conferir o mapa.';
    return;
  }
  const directions = new URL('https://www.google.com/maps/dir/');
  directions.search = new URLSearchParams({
    api:'1',origin:start+', Brasil',destination:end+', Brasil',travelmode:'driving'
  });
  const link = document.createElement('a');
  link.href = directions;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  link.textContent = 'Abrir rota completa no Google Maps';
  const iframe = document.createElement('iframe');
  iframe.title = `Mapa de ${start} até ${end}`;
  iframe.referrerPolicy = 'no-referrer-when-downgrade';
  iframe.src = 'https://maps.google.com/maps?' + new URLSearchParams({
    saddr:start+', Brasil',daddr:end+', Brasil',output:'embed'
  });
  el('map').replaceChildren(link,iframe);
};
for (const name of ['origin','destination'])
  el('route').elements[name].oninput = () => el('map').replaceChildren();

el('publish').onclick = () => {
  if (driver() && !mine.vehicles?.length) {
    el('garage').hidden = false;
    el('notice').textContent = 'Cadastre seu primeiro veículo para publicar a viagem.';
    return;
  }
  el('garage').hidden = true;
  el('editor').hidden = !el('editor').hidden;
};
el('garageBtn').onclick = () => {
  el('editor').hidden = true;
  el('garage').hidden = !el('garage').hidden;
};
el('refresh').onclick = () => run(refresh);
el('selector').onchange = () => run(feed);
el('exit').onclick = () => run(clearSession);
run(show);
''')

acrescentar("frontend/style.css", """
nav {display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0}
.freight-photo {width:100%;max-width:340px;height:155px;object-fit:cover;border-radius:8px}
#map iframe {width:100%;height:320px;border:1px solid #afc5b7;border-radius:10px;margin-top:.7rem}
#map a {display:inline-block;color:#13583e;font-weight:700}
#feed article,#offers article {border-left:4px solid #247653}
h3 {margin:.35rem 0}
""")

gravar("rodar_v3.py", """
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
""")

gravar("test_market.py", """
from datetime import date, timedelta
import unittest

import test_api


class MarketTests(unittest.TestCase):
    # Reutiliza a preparação isolada da v2 sem repetir sua suíte.
    setUp = test_api.FreightTest.setUp
    account = test_api.FreightTest.account
    create = test_api.FreightTest.create

    def test_garage_feeds_and_acceptance(self):
        day = (date.today() + timedelta(days=1)).isoformat()
        vehicle = self.create("/market/vehicles", {
            "model":"Fiorino","plate":"ABC-1234",
            "max_weight":1000,"max_volume":4000
        }, self.driver)
        route = {"origin":"Arapiraca - AL","destination":"Maceió - AL","day":day}
        trip = self.create("/market/trips", dict(route, vehicle_id=vehicle,
                           weight=300,volume=1000), self.driver)
        cargo = self.create("/market/loads", dict(route,description="Livros",
                            weight=100,volume=200), self.owner)
        other_day = dict(route,day=(date.today()+timedelta(days=2)).isoformat())
        later = self.create("/market/loads",dict(other_day,description="Mesas",
                            weight=100,volume=200),self.owner)
        loads = self.api.get("/market/feed/"+trip,headers=self.driver).json()
        self.assertEqual([r["id"] for r in loads],[cargo])
        trips = self.api.get("/market/feed/"+cargo,headers=self.owner).json()
        self.assertEqual([r["id"] for r in trips],[trip])
        mismatch = self.api.post("/offers",headers=self.driver,
                                 json={"cargo":later,"trip":trip,"price":9000})
        self.assertEqual(mismatch.status_code,409)
        offer = self.create("/offers",{"cargo":cargo,"trip":trip,"price":9000},self.driver)
        self.api.post("/offers/"+offer+"/accept",headers=self.owner).raise_for_status()
        state = self.api.get("/market/mine",headers=self.driver).json()
        self.assertEqual(state["trips"][0]["weight"],200)
        self.assertEqual(state["trips"][0]["volume"],800)
        self.assertEqual(state["offers"][0]["plate"],"ABC1234")
""")

# Atualiza o contrato exportado usando o ambiente Python da v2.
python = origem / ".venv/bin/python"
if not python.is_file():
    python = Path(sys.executable)

import subprocess

exportar = (
    "import json; from pathlib import Path; from backend.main import app; "
    "Path('docs/openapi.json').write_text("
    "json.dumps(app.openapi(), ensure_ascii=False, indent=2)+'\\n', encoding='utf-8')"
)
print("Atualizando contrato da API…", flush=True)
subprocess.run([str(python), "-c", exportar], cwd=destino, check=True)
print("Executando testes da API…", flush=True)
ambiente = dict(os.environ, TEST_DATABASE_URL="")
subprocess.run([str(python), "-m", "unittest", "-v"],
               cwd=destino, env=ambiente, check=True)

print("\nAtualização instalada e testes concluídos.")
print(f'cd "{destino}"')
print(f'"{python}" rodar_v3.py')
print("Abra http://127.0.0.1:8000")