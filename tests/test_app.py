import unittest
from http.server import HTTPServer
from threading import Thread
from http.client import HTTPConnection
from urllib.parse import urlencode
import json
from app import Handler, HOST, PORT, SITE

class LocalApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=HTTPServer((HOST,0),Handler)
        cls.thread=Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def request(self,method,path,body=None,**headers):
        c=HTTPConnection(HOST,self.server.server_port,timeout=5)
        try:
            c.request(method,path,body=body,headers={"Host":f"{HOST}:{PORT}",**headers})
            r=c.getresponse();return r.status,r.read()
        finally: c.close()
    def test_home(self):
        status,body=self.request("GET","/")
        self.assertEqual(status,200);self.assertIn(b"Blogger Sitemap Toolkit",body)
        self.assertEqual(self.request("GET","/sitemap.py")[0],404)
    def test_local_inspection(self):
        query=urlencode({"origin":"https://www.example.com","mode":"list"})
        status,body=self.request("POST","/inspect?"+query,b"https://www.example.com/x",
            **{"Origin":SITE,"Content-Type":"application/octet-stream"})
        self.assertEqual(status,200)
        self.assertIn("<loc>https://www.example.com/x</loc>",json.loads(body)["xml"])
    def test_cross_origin(self):
        status,_=self.request("POST","/inspect",b"x",**{"Origin":"https://example.com","Content-Type":"application/octet-stream"})
        self.assertEqual(status,403)
