import http.server, json, os, subprocess, sys, tempfile, threading, unittest, urllib.parse
from datetime import datetime, timedelta, timezone
ROBO = os.path.join(os.path.dirname(__file__), "..", "robo.py")
class Meta(http.server.BaseHTTPRequestHandler):
    chamadas = []; usuario = "feidantas"; falha = None
    def log_message(self, *a): pass
    def r(self, d, c=200):
        self.send_response(c); self.end_headers(); self.wfile.write(json.dumps(d).encode())
    def do_GET(self):
        self.r({"user_id":"1","id":"1","username":Meta.usuario} if "username" in self.path else {"status_code":"FINISHED","status":"FINISHED"})
    def do_POST(self):
        b = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        Meta.chamadas.append((self.path, b))
        if Meta.falha and Meta.falha in self.path: return self.r({"error":"x segredo"}, 500)
        self.r({"id":"99"})
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s = http.server.ThreadingHTTPServer(("127.0.0.1",0), Meta); threading.Thread(target=c.s.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): c.s.shutdown(); c.s.server_close()
    def setUp(self):
        Meta.chamadas.clear(); Meta.usuario="feidantas"; Meta.falha=None
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); os.mkdir(self.t.name+"/posts")
    def post(self, dt, n=85, **k):
        q=(datetime.now(timezone(timedelta(hours=-3)))+dt).isoformat()
        json.dump({"numero":n,"quando":q,"redes":["instagram","threads"],"legenda":"Olá 🧲",**k}, open(f"{self.t.name}/posts/{n:03d}.json","w"))
    def roda(self, acao="publicar", modo="real"):
        b=f"http://127.0.0.1:{self.s.server_port}"
        env={k:v for k,v in os.environ.items() if k!="GITHUB_ACTIONS"}
        return subprocess.run([sys.executable,ROBO,acao],capture_output=True,text=True,env={**env,"PASTA":self.t.name,"MODO":modo,"IG_BASE":b+"/ig","TH_BASE":b+"/th","IG_USER_ID":"1","IG_TOKEN":"segredo","THREADS_TOKEN":"segredo","VIDEO_BASE":"https://v","PAUSA":"0","NO_PROXY":"*"})
    def pub(self): return [c for c in Meta.chamadas if "publish" in c[0]]
    def test_publica_uma_vez(self):
        self.post(timedelta(seconds=2)); r=self.roda(); self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(len(self.pub()),2); self.roda(); self.assertEqual(len(self.pub()),2)
    def test_modo_teste_nao_publica(self):
        self.post(timedelta(0)); r=self.roda(modo="teste"); self.assertIn("[TESTE]",r.stdout); self.assertEqual(Meta.chamadas,[])
    def test_futuro_e_atrasado(self):
        self.post(timedelta(hours=2)); self.post(timedelta(hours=-9),n=84); r=self.roda()
        self.assertEqual(r.returncode,1); self.assertIn("Nº 84",r.stdout); self.assertEqual(Meta.chamadas,[])
    def test_conta_errada(self):
        Meta.usuario="rarestembooks"; self.post(timedelta(0)); r=self.roda(); self.assertEqual(r.returncode,1); self.assertEqual(Meta.chamadas,[])
    def test_falha_incerta_nao_repete(self):
        Meta.falha="media_publish"; self.post(timedelta(0)); r=self.roda(); self.assertNotIn("segredo",r.stdout+r.stderr)
        Meta.falha=None; n=len(self.pub()); r=self.roda(); self.assertEqual(len(self.pub()),n); self.assertIn("confira",r.stdout)
    def test_texto_longo_threads(self):
        self.post(timedelta(0),legenda="a"*600); self.assertIn("limite",self.roda("validar").stdout)
        self.post(timedelta(0),legenda="a"*600,legenda_threads="curta"); self.assertEqual(self.roda("validar").returncode,0)
unittest.main()
