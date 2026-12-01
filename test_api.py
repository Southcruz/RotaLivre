import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4
from pathlib import Path
import json
from backend.repository import database, database_engine
from fastapi.testclient import TestClient
from backend.main import app
from backend.seed import seed


class FreightTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        settings = {"DATABASE_URL": "", "APP_ENV": "test", "RENDER": "", "SQLITE_PATH": tmp.name+"/test.db"}
        test_url = os.getenv("TEST_DATABASE_URL")
        if test_url:
            import psycopg
            from psycopg.conninfo import make_conninfo
            from psycopg import sql
            admin = psycopg.connect(test_url, autocommit=True)
            self.addCleanup(admin.close)
            schema_name = "test_" + uuid4().hex
            schema = sql.Identifier(schema_name)
            admin.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
            self.addCleanup(admin.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(schema))
            settings["DATABASE_URL"] = make_conninfo(test_url, options="-c search_path=" + schema_name)
        env = patch.dict(os.environ, settings)
        env.start()
        self.addCleanup(env.stop)
        self.api = self.enterContext(TestClient(app))
        self.owner = self.account("a","solicitante")
        self.driver = self.account("b","transportador")
        self.load = dict(origin="Arapiraca",destination="Maceió",weight=100,volume=50)

    def account(self,name,role):
        data = dict(email=name+"@teste.invalid",password="Teste-local-123",role=role)
        self.api.post("/accounts",json=data).raise_for_status()
        token = self.api.post("/login",json=data).json()["token"]
        return {"Authorization":"Bearer "+token}

    def create(self,path,data,headers):
        response = self.api.post(path,json=data,headers=headers)
        response.raise_for_status()
        return response.json()["id"]

    def trip(self):
        return self.create("/trips",dict(self.load,vehicle="Furgão"),self.driver)

    def test_permissions(self):
        self.assertEqual(self.api.get("/dashboard").status_code,401)
        self.assertEqual(self.api.post("/cargo",headers=self.driver,json=self.load).status_code,403)

    def test_matching(self):
        key=self.create("/cargo",self.load,self.owner)
        for changes in [dict(weight=101),dict(volume=51),dict(destination="Recife")]:
            self.create("/cargo",dict(self.load,**changes),self.owner)
        rows=self.api.get("/trips/"+self.trip()+"/matches",headers=self.driver).json()
        self.assertEqual([r["id"] for r in rows],[key])

    def test_concurrent_accept(self):
        key=self.create("/cargo",self.load,self.owner)
        offers=[self.create("/offers",dict(cargo=key,trip=self.trip(),price=999),self.driver) for _ in range(2)]
        with ThreadPoolExecutor(2) as pool:
            codes=list(pool.map(lambda o:self.api.post("/offers/"+o+"/accept",headers=self.owner).status_code,offers))
        self.assertEqual(sorted(codes),[200,409])

    def test_capacity_rollback(self):
        trip=self.trip()
        keys=[self.create("/cargo",self.load,self.owner) for _ in range(2)]
        offers=[self.create("/offers",dict(cargo=k,trip=trip,price=999),self.driver) for k in keys]
        for key,code in zip(offers,[200,409]):
            self.assertEqual(self.api.post("/offers/"+key+"/accept",headers=self.owner).status_code,code)
        rows=self.api.get("/dashboard",headers=self.owner).json()["cargo"]
        self.assertEqual(sum(r["open"] for r in rows),1)

    def test_seed(self):
        seed()
        seed()
        self.assertEqual(self.api.get("/health").json(), {"status":"ok","database":database_engine()})
        with database() as query:
            self.assertEqual(query("SELECT COUNT(*) AS n FROM cargo WHERE id=?", ("demo-carga",)).fetchone()["n"], 1)

    def test_contract(self):
        contract = json.loads(Path("docs/openapi.json").read_text())
        self.assertEqual(contract, app.openapi())
        codes = contract["paths"]["/offers/{key}/accept"]["post"]["responses"]
        self.assertEqual(set(codes), {"200","401","403","404","409","422"})
        for operations in contract["paths"].values():
            for operation in operations.values():
                success = next(v for k,v in operation["responses"].items() if k.startswith("2"))
                self.assertTrue(success["content"]["application/json"]["schema"])

    def test_complete_contracting(self):
        trip = self.trip()
        cargo = self.create("/cargo", self.load, self.owner)
        payload = {"trip":trip,"cargo":cargo,"price":9000}
        offer = self.create("/offers",payload,self.driver)
        duplicate = self.api.post("/offers",json=payload,headers=self.driver)
        self.assertEqual(duplicate.status_code,409)
        path = "/offers/"+offer+"/accept"
        outsider = self.account("terceiro","solicitante")
        self.assertEqual(self.api.post(path,headers=outsider).status_code,404)
        self.assertEqual(self.api.post(path,headers=self.owner).status_code,200)
        panel = self.api.get("/dashboard",headers=self.driver).json()
        self.assertEqual(panel["offers"][0]["status"],"Aceita")
        self.assertEqual(panel["trips"][0]["weight"],0)
        self.assertEqual(panel["trips"][0]["volume"],0)
        self.assertEqual(self.api.get("/trips/"+trip+"/matches",headers=self.driver).json(),[])

    def test_isolated_dashboard(self):
        self.create("/cargo",self.load,self.owner)
        stranger = self.account("outra","solicitante")
        self.assertEqual(self.api.get("/dashboard",headers=stranger).json()["cargo"],[])

    def test_expired_session(self):
        with database() as q:
            q("UPDATE sessions SET expires=0")
        self.assertEqual(self.api.get("/dashboard",headers=self.owner).status_code,401)

    def test_invalid_values(self):
        response=self.api.post("/cargo",json=dict(self.load,weight=0),headers=self.owner)
        self.assertEqual(response.status_code,422)

    def test_production_requires_database(self):
        with patch.dict(os.environ,{"APP_ENV":"production","DATABASE_URL":""}):
            with self.assertRaisesRegex(RuntimeError,"DATABASE_URL"):
                database_engine()
