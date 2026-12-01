from datetime import date, timedelta
import unittest

import test_api


class MarketTests(unittest.TestCase):
    # Reutiliza a preparação isolada da v2 sem repetir sua suíte.
    setUp = test_api.FreightTest.setUp
    account = test_api.FreightTest.account
    create = test_api.FreightTest.create

    def test_solicitante_can_browse_available_trips_without_load(self):
        day = (date.today() + timedelta(days=1)).isoformat()
        vehicle = self.create("/market/vehicles", {
            "model":"Fiorino","plate":"ABC-1234",
            "max_weight":1000,"max_volume":4000
        }, self.driver)
        self.create("/market/trips", {
            "origin":"Arapiraca - AL","destination":"Maceió - AL",
            "day":day,"vehicle_id":vehicle,"weight":300,"volume":1000
        }, self.driver)
        response = self.api.get("/market/trips/available", headers=self.owner)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["title"], "Fiorino")
        self.assertEqual(self.api.get("/market/trips/available", headers=self.driver).status_code, 403)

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

    def test_edit_load_and_trip_refreshes_matching(self):
        day = (date.today() + timedelta(days=1)).isoformat()
        vehicle = self.create("/market/vehicles", {
            "model":"Fiorino","plate":"ABC-1234",
            "max_weight":1000,"max_volume":4000
        }, self.driver)
        trip = self.create("/market/trips", {
            "origin":"Arapiraca - AL","destination":"Maceió - AL",
            "day":day,"vehicle_id":vehicle,"weight":300,"volume":1000
        }, self.driver)
        cargo = self.create("/market/loads", {
            "origin":"Arapiraca - AL","destination":"Maceio - AL",
            "day":day,"description":"Caixas","weight":100,"volume":200
        }, self.owner)
        self.assertEqual(len(self.api.get("/market/feed/"+trip,headers=self.driver).json()),1)
        changed = self.api.put("/market/loads/"+cargo,headers=self.owner,json={
            "origin":"Recife - PE","destination":"Maceió - AL",
            "day":day,"description":"Caixas alteradas","weight":100,"volume":200
        })
        self.assertEqual(changed.status_code,200,changed.text)
        self.assertEqual(self.api.get("/market/feed/"+trip,headers=self.driver).json(),[])
        changed_trip = self.api.put("/market/trips/"+trip,headers=self.driver,json={
            "origin":"Recife - PE","destination":"Maceió - AL",
            "day":day,"vehicle_id":vehicle,"weight":300,"volume":1000
        })
        self.assertEqual(changed_trip.status_code,200,changed_trip.text)
        self.assertEqual(len(self.api.get("/market/feed/"+cargo,headers=self.owner).json()),1)
        mine = self.api.get("/market/mine",headers=self.driver).json()
        self.assertEqual(mine["trips"][0]["vehicle_id"],vehicle)

    def test_proposals_visible_to_both_sides_and_stale_offer_cannot_be_accepted(self):
        day = (date.today() + timedelta(days=1)).isoformat()
        vehicle = self.create("/market/vehicles", {
            "model":"Fiorino","plate":"ABC-1234",
            "max_weight":1000,"max_volume":4000
        }, self.driver)
        trip = self.create("/market/trips", {
            "origin":"Arapiraca - AL","destination":"Maceió - AL",
            "day":day,"vehicle_id":vehicle,"weight":300,"volume":1000
        }, self.driver)
        cargo = self.create("/market/loads", {
            "origin":"Arapiraca - AL","destination":"Maceió - AL",
            "day":day,"description":"Móveis","weight":100,"volume":200
        }, self.owner)
        offer = self.create("/offers",{"trip":trip,"cargo":cargo,"price":15000},self.driver)
        driver_offers = self.api.get("/market/mine",headers=self.driver).json()["offers"]
        owner_offers = self.api.get("/market/mine",headers=self.owner).json()["offers"]
        self.assertEqual(driver_offers[0]["direction"],"Enviada")
        self.assertEqual(owner_offers[0]["direction"],"Recebida")
        self.assertEqual(owner_offers[0]["counterpart"],"b@teste.invalid")
        edit = self.api.put("/market/loads/"+cargo,headers=self.owner,json={
            "origin":"Recife - PE","destination":"Maceió - AL",
            "day":day,"description":"Móveis","weight":100,"volume":200
        })
        self.assertEqual(edit.status_code,200)
        accepted = self.api.post("/offers/"+offer+"/accept",headers=self.owner)
        self.assertEqual(accepted.status_code,409)
        stale = self.api.get("/market/mine",headers=self.owner).json()["offers"][0]
        self.assertEqual(stale["status"],"Incompatível")
        restored = self.api.put("/market/loads/"+cargo,headers=self.owner,json={
            "origin":"Arapiraca - AL","destination":"Maceió - AL",
            "day":day,"description":"Móveis","weight":100,"volume":200
        })
        self.assertEqual(restored.status_code,200)
        resent = self.api.post("/offers",headers=self.driver,json={
            "trip":trip,"cargo":cargo,"price":18000
        })
        self.assertEqual(resent.status_code,201)
        self.assertEqual(resent.json()["id"],offer)
        updated = self.api.get("/market/mine",headers=self.owner).json()["offers"][0]
        self.assertEqual(updated["price"],18000)
        self.assertEqual(updated["status"],"Pendente")

    def test_locality_matching_ignores_accents_and_case(self):
        day = (date.today() + timedelta(days=1)).isoformat()
        vehicle = self.create("/market/vehicles", {
            "model":"Fiorino","plate":"ABC-1234",
            "max_weight":1000,"max_volume":4000
        }, self.driver)
        trip = self.create("/market/trips", {
            "origin":"ARAPIRACA - AL","destination":"Maceió - AL",
            "day":day,"vehicle_id":vehicle,"weight":300,"volume":1000
        }, self.driver)
        cargo = self.create("/market/loads", {
            "origin":"Arapiraca - AL","destination":"MACEIO - AL",
            "day":day,"description":"Pacotes","weight":100,"volume":200
        }, self.owner)
        matches = self.api.get("/market/feed/"+trip,headers=self.driver).json()
        self.assertEqual([item["id"] for item in matches],[cargo])
        self.assertEqual(matches[0]["destination"],"MACEIO - AL")
        offer = self.create("/offers",{"trip":trip,"cargo":cargo,"price":9000},self.driver)
        mine = self.api.get("/market/mine",headers=self.owner).json()["offers"]
        self.assertEqual(mine[0]["id"],offer)
        self.assertEqual(mine[0]["status"],"Pendente")

