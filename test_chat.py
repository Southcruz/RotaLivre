from unittest import TestCase
import test_api

class ChatTest(TestCase):
    setUp=test_api.FreightTest.setUp
    account=test_api.FreightTest.account
    create=test_api.FreightTest.create

    def test_participants_and_messages(self):
        listing=self.create("/cargo",self.load,self.owner)
        path="/chats/start/cargo/"+listing
        thread=self.api.post(path,headers=self.driver).json()["id"]
        self.assertEqual(self.api.post(path,headers=self.driver).json()["id"],thread)
        stranger=self.account("fora","solicitante")
        self.assertEqual(self.api.get("/chats",headers=stranger).json(),[])
        messages="/chats/"+thread+"/messages"
        self.assertEqual(self.api.post(messages,headers=self.driver,json={"body":"Olá!"}).status_code,200)
        self.assertEqual(self.api.post(messages,headers=self.owner,json={"body":"Disponível."}).status_code,200)
        self.assertEqual([x["mine"] for x in self.api.get(messages,headers=self.owner).json()],[False,True])
        self.assertEqual(self.api.get(messages,headers=stranger).status_code,404)
        self.assertEqual(self.api.post(messages,headers=stranger,json={"body":"texto"}).status_code,404)
        self.assertEqual(self.api.post(messages,headers=self.owner,json={"body":"  "}).status_code,422)
