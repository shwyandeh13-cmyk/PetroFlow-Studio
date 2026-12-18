"""API integration checks with in-process local HTTP server."""
import json
import threading
import unittest
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from petroflow.server import Handler
from petroflow.study import default_study


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        except OSError as exc:
            raise unittest.SkipTest(f"Local socket unavailable: {exc}")
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def get(self,path):
        with urlopen(self.base+path,timeout=10) as r: return r.read()
    def post(self,path,data):
        req=Request(self.base+path,json.dumps(data).encode(),headers={"Content-Type":"application/json"})
        with urlopen(req,timeout=15) as r: return json.load(r)
    def test_assets_and_defaults(self):
        self.assertIn(b"PetroFlow Studio",self.get("/"))
        self.assertIn(b"function render",self.get("/app.js"))
        self.assertIn(b"--teal",self.get("/style.css"))
        self.assertEqual(json.loads(self.get("/api/defaults"))["case"]["flow"],.02)
    def test_run_and_change_inputs(self):
        data=default_study()
        first=self.post("/api/run",data)
        data["case"]["flow"]=.01
        second=self.post("/api/run",data)
        self.assertGreater(second["hydraulics"]["outlet_pa"],first["hydraulics"]["outlet_pa"])
    def test_invalid_input_status(self):
        data=default_study();data["case"]["segments"][0]["diameter"]=0
        with self.assertRaises(HTTPError) as err:self.post("/api/run",data)
        self.assertEqual(err.exception.code,400)
    def test_compare_and_validation(self):
        data=default_study()
        result=self.post("/api/compare",{"case":data["case"],"reference_outlet_bar":10})
        self.assertAlmostEqual(result["absolute_error_bar"],3.1764534984,places=7)
        self.assertTrue(all(row["pass"] for row in json.loads(self.get("/api/validation"))))


if __name__=="__main__":unittest.main()
