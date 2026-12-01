import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
from backend.demo_local import preparar

class OperationTest(unittest.TestCase):
    def test_demo_modes_and_public_feed(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, dict(SQLITE_PATH=tmp+"/demo.db",DATABASE_URL="",APP_ENV="test",RENDER="")):
            preparar()
            preparar()
            with TestClient(app) as client:
                for role,endpoint in (("solicitante","trips"),("transportador","loads")):
                    login=client.post("/login",json={"email":role+"@demo.test","password":"RotaDemo2026"}).json()
                    headers={"Authorization":"Bearer "+login["token"]}
                    listings=client.get("/market/"+endpoint+"/available",headers=headers)
                    self.assertEqual(listings.json()[0]["origin"],"Arapiraca - AL")
                    other="solicitante" if role=="transportador" else "transportador"
                    headers["X-Operation-Mode"]=other
                    own_endpoint="loads" if role=="solicitante" else "trips"
                    self.assertFalse(any(r["id"] in ("viagem-demo","carga-demo") for r in client.get("/market/"+own_endpoint+"/available",headers=headers).json()))
                    data={"origin":"Recife - PE","destination":"Maceió - AL","day":"2099-01-01","weight":10,"volume":15}
                    if other=="solicitante":
                        data["description"]="Livros"
                        path="/market/loads"
                    else:
                        vehicle=client.post("/market/vehicles",headers=headers,json=dict(model="Van",plate="TES1234",max_weight=300,max_volume=600))
                        data["vehicle_id"]=vehicle.json()["id"]
                        path="/market/trips"
                    self.assertEqual(client.post(path,headers=headers,json=data).status_code,201)
