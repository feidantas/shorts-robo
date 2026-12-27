import http.server, json, os, subprocess, sys, tempfile, threading, unittest, urllib.parse
from datetime import datetime, timedelta, timezone
ROBO = os.path.join(os.path.dirname(__file__), "..", "robo.py")
class Meta(http.server.BaseHTTPRequestHandler):
    chamadas = []; usuario = "feidantas"; falha = None; ig = "1"; perm = "pages_manage_posts"; fase = "complete"; midia = []; canal = "UCiOFUxaNC9-D2HfvTkQfuEQ"
    def log_message(self, *a): pass
    def r(self, d, c=200):
        self.send_response(c); self.end_headers(); self.wfile.write(json.dumps(d).encode())
    def do_GET(self):
        if "/media?" in self.path: return self.r({"data":Meta.midia})
        if "/channels" in self.path: return self.r({"items":[{"id":Meta.canal,"snippet":{"title":"Canal"}}]})
        if self.path=="/arq": return self.r("video")
        if "me/accounts" in self.path: return self.r({"data":[{"id":"8","name":"Outra","access_token":"x"},{"id":"7","name":"Pag","access_token":"chavepag","tasks":["CREATE_CONTENT"],"instagram_business_account":{"id":Meta.ig}}]})
        if "me/permissions" in self.path: return self.r({"data":[{"permission":Meta.perm,"status":"granted"}]})
        if "/v5" in self.path: return self.r({"status":{"video_status":"ready","publishing_phase":{"status":Meta.fase}}})
        self.r({"user_id":"1","id":"1","username":Meta.usuario} if "username" in self.path else {"status_code":"FINISHED","status":"FINISHED"})
    def do_PUT(self):
        n=int(self.headers["Content-Length"]); self.rfile.read(n); Meta.chamadas.append((self.path,{"n":n})); self.r({"id":"yt1","status":{"uploadStatus":"uploaded"}})
    def do_POST(self):
        if "/thumbnails/set" in self.path:
            Meta.chamadas.append((self.path,{"n":len(self.rfile.read(int(self.headers["Content-Length"])))})); return self.r({"error":"x"},403) if Meta.falha=="thumb" else self.r({})
        if "/upload/youtube" in self.path:
            Meta.chamadas.append((self.path,json.loads(self.rfile.read(int(self.headers["Content-Length"]))))); self.send_response(200)
            self.send_header("Location",f"http://127.0.0.1:{self.server.server_port}/yt/sobe"); self.end_headers(); return
        if "/token" in self.path: self.rfile.read(int(self.headers["Content-Length"])); return self.r({"access_token":"chaveyt"})
        b = urllib.parse.parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        if "/up/" in self.path: b = {k:self.headers[k] for k in ("Authorization","offset","file_size")}
        Meta.chamadas.append((self.path, b))
        if Meta.falha and Meta.falha in self.path: return self.r({"error":"x segredo"}, 500)
        if "/up/" in self.path or b.get("upload_phase")==["finish"]: return self.r({"success":True})
        if "video_reels" in self.path: return self.r({"video_id":"v5","upload_url":f"http://127.0.0.1:{self.server.server_port}/up/v5"})
        self.r({"id":"99"})
class T(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s = http.server.ThreadingHTTPServer(("127.0.0.1",0), Meta); threading.Thread(target=c.s.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): c.s.shutdown(); c.s.server_close()
    def setUp(self):
        Meta.chamadas.clear(); Meta.usuario="feidantas"; Meta.falha=None; Meta.ig="1"; Meta.perm="pages_manage_posts"; Meta.fase="complete"; Meta.midia=[]; Meta.canal="UCiOFUxaNC9-D2HfvTkQfuEQ"
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); os.mkdir(self.t.name+"/posts")
    def post(self, dt, n=85, **k):
        q=(datetime.now(timezone(timedelta(hours=-3)))+dt).isoformat()
        json.dump({"numero":n,"quando":q,"redes":["instagram","threads"],"legenda":"Olá 🧲",**k}, open(f"{self.t.name}/posts/{n:03d}.json","w"))
    def roda(self, acao="publicar", modo="real", video="https://v"):
        b=f"http://127.0.0.1:{self.s.server_port}"
        env={k:v for k,v in os.environ.items() if k!="GITHUB_ACTIONS"}
        return subprocess.run([sys.executable,ROBO,acao],capture_output=True,text=True,env={**env,"PASTA":self.t.name,"MODO":modo,"IG_BASE":b+"/ig","YT_BASE":b+"/yt","YT_TOKEN":b+"/token","YT_CLIENT_ID":"ci","YT_CLIENT_SECRET":"segredo","YT_REFRESH_TOKEN":"segredo","RUPLOAD":b+"/up/","TH_BASE":b+"/th","IG_USER_ID":"1","IG_TOKEN":"segredo","THREADS_TOKEN":"segredo","VIDEO_BASE":video,"PAUSA":"0","VIGIA":"0","TENTATIVAS_COPIA":"3","COPIA_DE":"2020-01-02T00:00:00-03:00","COPIA_ATE":"2099-01-01T00:00:00-03:00","NO_PROXY":"*"})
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
    def com_gh(self, n=85):
        """gh de mentira: guarda a fila e os releases em pastas."""
        d=self.t.name; os.makedirs(d+"/bin"); os.makedirs(d+"/fila")
        for x in (f"{n}_A_NARRADO.mp4","8_B.mp4","185_C.mp4"): open(f"{d}/fila/{x}","w").write("v")
        open(d+"/bin/gh","w").write(f"""#!{sys.executable}
import sys,os,json,shutil
a=sys.argv[1:]; d={d!r}; open(d+"/log","a").write(" ".join(a[:3])+"\\n"); f=d+"/fila/"; s=d+"/temp"
c=a[1]
if c=="view": print(json.dumps({{"assets":[{{"name":x}} for x in os.listdir(f)]}}))
elif c=="list": print(json.dumps([{{"tagName":x}} for x in (os.listdir(s) if os.path.isdir(s) else [])]))
elif c=="download": shutil.copy(f+a[a.index("-p")+1],a[a.index("-D")+1])
elif c=="create": assert os.path.exists(a[3]); os.makedirs(s+"/"+a[2])
elif c=="delete": os.rmdir(s+"/"+a[2])
elif c=="delete-asset": os.remove(f+a[3])
"""); os.chmod(d+"/bin/gh",0o755)
        os.environ.update(GITHUB_REPOSITORY="a/b"); self.addCleanup(os.environ.pop,"GITHUB_REPOSITORY",None)
        velho=os.environ["PATH"]; os.environ["PATH"]=d+"/bin:"+velho; self.addCleanup(os.environ.__setitem__,"PATH",velho)
    def fila(self): return sorted(os.listdir(self.t.name+"/fila"))
    def temp(self): return os.listdir(self.t.name+"/temp") if os.path.isdir(self.t.name+"/temp") else []
    def test_limpa_so_o_publicado(self):
        self.com_gh(); self.post(timedelta(0)); self.post(timedelta(hours=5),n=8)
        r=self.roda(video=""); self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(self.fila(),["185_C.mp4","8_B.mp4"]); self.assertEqual(self.temp(),[])
        self.assertIn("/short-085/085.mp4",str(Meta.chamadas))
    def test_nao_limpa_se_uma_rede_falha(self):
        self.com_gh(); Meta.falha="threads_publish"; self.post(timedelta(0)); r=self.roda(video="")
        self.assertEqual(r.returncode,1); self.assertEqual(len(self.fila()),3); self.assertEqual(self.temp(),[])
    def test_teste_nao_limpa(self):
        self.com_gh(); self.post(timedelta(0)); self.roda(modo="teste",video="")
        self.assertEqual(len(self.fila()),3); self.assertFalse(os.path.exists(self.t.name+"/log"))
    def test_sem_video_na_fila(self):
        self.com_gh(); self.post(timedelta(0),n=70); r=self.roda(video="")
        self.assertEqual(r.returncode,1); self.assertIn("achei 0",r.stdout); self.assertEqual(self.pub(),[])
    TRES=["instagram","threads","facebook"]
    def test_facebook_publica_e_limpa(self):
        self.com_gh(); self.post(timedelta(0),redes=self.TRES); r=self.roda(video="")
        self.assertEqual(r.returncode,0,r.stdout+r.stderr); self.assertNotIn("chavepag",r.stdout+r.stderr)
        fb=[c for c in Meta.chamadas if "video_reels" in c[0] or "/up/" in c[0]]
        self.assertEqual([c[0] for c in fb],["/ig/7/video_reels","/up/v5","/ig/7/video_reels"])
        self.assertEqual(fb[1][1],{"Authorization":"OAuth chavepag","offset":"0","file_size":"1"})
        self.assertEqual(fb[2][1]["description"],["Olá 🧲"]); self.assertNotIn("85_A_NARRADO.mp4",self.fila())
        n=len(Meta.chamadas); self.roda(video=""); self.assertEqual(len(Meta.chamadas),n)
    def test_facebook_falha_guarda_video(self):
        for k,v in (("ig","2"),("fase","error")):
            with self.subTest(k):
                self.setUp(); setattr(Meta,k,v); self.com_gh(); self.post(timedelta(0),redes=self.TRES); r=self.roda(video="")
                self.assertEqual(r.returncode,1); self.assertEqual(len(self.pub()),2); self.assertEqual(len(self.fila()),3)
    def test_contas(self):
        r=self.roda("contas"); self.assertEqual(r.returncode,0,r.stdout); self.assertIn("Página Pag",r.stdout)
        Meta.perm="outra"; self.assertIn("pages_manage_posts",self.roda("contas").stdout)
    def test_copia_do_instagram(self):
        u=f"http://127.0.0.1:{self.s.server_port}/arq"
        def m(i,c,d="2020-02-0%sT22:00:00+0000",tipo="VIDEO"): return {"id":i,"caption":c,"media_type":tipo,"media_url":u,"timestamp":d.replace("%s",i[-1])}
        Meta.midia=[m("i3","C #shorts"),m("i2","B #Shorts"),m("i4","foto #shorts",tipo="IMAGE"),m("i5","paisagem"),m("i6","velho #shorts","2019-01-01T00:00:00+0000")]
        fins=lambda:[c[1]["description"][0] for c in Meta.chamadas if c[1].get("upload_phase")==["finish"]]
        self.roda(modo="teste"); self.assertEqual(fins(),[])
        r=self.roda(); self.assertEqual(r.returncode,0,r.stdout+r.stderr); self.assertEqual(fins(),["B #Shorts"])
        self.roda(); self.roda(); self.assertEqual(fins(),["B #Shorts","C #shorts"])
    def test_copia_incerta_nao_repete(self):
        Meta.fase="error"; Meta.midia=[{"id":"i2","caption":"B #shorts","media_type":"VIDEO","media_url":f"http://127.0.0.1:{self.s.server_port}/arq","timestamp":"2020-02-02T22:00:00+0000"}]
        self.assertEqual(self.roda().returncode,1); n=len(Meta.chamadas); r=self.roda()
        self.assertEqual(len(Meta.chamadas),n); self.assertIn("confira na P",r.stdout)
    def test_youtube_agendado(self):
        import importlib.util, unittest.mock as um
        sp=importlib.util.spec_from_file_location("robo",ROBO); m=importlib.util.module_from_spec(sp)
        b=f"http://127.0.0.1:{self.s.server_port}"
        with um.patch.dict(os.environ,{"YT_BASE":b+"/yt","YT_TOKEN":b+"/token","YT_CLIENT_ID":"c","YT_CLIENT_SECRET":"s","YT_REFRESH_TOKEN":"r","VIDEO_BASE":"x","NO_PROXY":"*"}):
            sp.loader.exec_module(m); ordem=[]
            q=datetime.now(timezone.utc)+timedelta(minutes=20)
            self.assertEqual(m.enviar_youtube({"numero":85,"titulo":"T","legenda":"L","_quando":q},lambda:ordem.append(len(Meta.chamadas))),"yt1")
        c=Meta.chamadas[0][1]; self.assertEqual(c["status"]["privacyStatus"],"private"); self.assertEqual(c["status"]["publishAt"],q.isoformat())
        self.assertTrue(c["status"]["containsSyntheticMedia"]); self.assertEqual(ordem,[1]); self.assertEqual(Meta.chamadas[1][1]["n"],5)
    def test_youtube_quatro_redes_e_limpa(self):
        self.com_gh(); self.post(timedelta(0),redes=["youtube",*self.TRES],titulo="T"); r=self.roda(video="")
        self.assertEqual(r.returncode,0,r.stdout+r.stderr); self.assertNotIn("chaveyt",r.stdout+r.stderr); self.assertEqual(len(self.fila()),2)
        self.assertEqual([c[1]["status"]["privacyStatus"] for c in Meta.chamadas if "/upload/youtube" in c[0]],["public"])
    def test_youtube_canal_errado(self):
        Meta.canal="outro"; self.post(timedelta(0),redes=["youtube"],titulo="T"); r=self.roda()
        self.assertEqual(r.returncode,1); self.assertFalse([c for c in Meta.chamadas if "/yt" in c[0]])
    def test_youtube_sem_titulo(self):
        self.post(timedelta(0),redes=["youtube"]); self.assertIn("titulo",self.roda("validar").stdout)
    def test_refresh_colado_inteiro(self):
        import importlib.util, unittest.mock as um
        sp=importlib.util.spec_from_file_location("robo2",ROBO); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        for v in ("1//0abc-D_e",' 1//0abc-D_e\n','{\n  "access_token": "ya29.x",\n  "refresh_token": "1//0abc-D_e",\n "scope": "https://www"}',"{'refresh_token': '1//0abc-D_e'}"):
            with um.patch.dict(os.environ,{"YT_REFRESH_TOKEN":v}): self.assertEqual(m.chave_renovacao(),"1//0abc-D_e")
    def modulo(self, **env):
        import importlib.util, unittest.mock as um
        b=f"http://127.0.0.1:{self.s.server_port}"
        e={"PASTA":self.t.name,"MODO":"real","IG_BASE":b+"/ig","TH_BASE":b+"/th","RUPLOAD":b+"/up/","IG_USER_ID":"1","IG_TOKEN":"segredo","THREADS_TOKEN":"segredo","VIDEO_BASE":"https://v","PAUSA":"0","NO_PROXY":"*","TENTATIVAS_COPIA":"3",**env}
        p=um.patch.dict(os.environ,e); p.start(); self.addCleanup(p.stop); os.environ.pop("GITHUB_ACTIONS",None)
        sp=importlib.util.spec_from_file_location("robo3",ROBO); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        rel=[datetime(2026,12,26,19,0,tzinfo=timezone.utc)]; m.INICIO=rel[0]     # 16h em Brasília
        m.agora=lambda: rel[0]
        class Tempo:
            @staticmethod
            def sleep(s): rel[0]+=timedelta(seconds=s)
        m.time=Tempo; return m, rel
    def test_espera_o_horario_da_copia(self):
        m,rel=self.modulo(); u=f"http://127.0.0.1:{self.s.server_port}/arq"; quando=[]
        real=m.copiar_do_instagram
        def copiar():
            quando.append(rel[0])
            if len(quando)==3: Meta.midia=[{"id":"i3","caption":"C #shorts","media_type":"VIDEO","media_url":u,"timestamp":"2026-12-26T22:00:05+0000"}]
            return real()
        m.copiar_do_instagram=copiar; self.assertEqual(m.vigiar(),[])
        self.assertEqual(quando[1],datetime(2026,12,26,22,0,1,tzinfo=timezone.utc)); self.assertEqual(len(quando),3)
        self.assertEqual(json.load(open(self.t.name+"/estado.json"))["copias"]["i3"]["situacao"],"publicado")
    def test_espera_post_da_fila(self):
        m,rel=self.modulo(COPIA_DE="2020-01-01T00:00:00-03:00",COPIA_ATE="2020-01-02T00:00:00-03:00")
        self.post(timedelta(0),n=22,redes=["threads","facebook"],quando="2026-12-26T19:00:00-03:00")
        self.post(timedelta(0),n=23,redes=["facebook"],quando="2026-12-27T07:00:00-03:00")
        self.assertEqual(m.vigiar(),[]); self.assertGreaterEqual(rel[0],datetime(2026,12,26,22,0,tzinfo=timezone.utc))
        self.assertLess(rel[0],datetime(2026,12,26,22,2,tzinfo=timezone.utc)); e=json.load(open(self.t.name+"/estado.json"))
        self.assertEqual(set(e),{"22"}); self.assertEqual(set(e["22"]),{"threads","facebook"})
    def livro(self, dt, n=1302001, capa=True, **k):
        os.makedirs(self.t.name+"/capas",exist_ok=True)
        if capa: open(f"{self.t.name}/capas/{n}.jpg","wb").write(b"jpg")
        self.post(dt,n=n,**{"redes":["youtube"],"titulo":"T",**k})
    def test_livro_so_youtube(self):
        for k in ({"redes":["youtube","instagram"]},{"redes":["instagram"]},{"capa":False}):
            with self.subTest(k):
                self.setUp(); self.livro(timedelta(0),**k); r=self.roda(); self.assertEqual(r.returncode,1); self.assertEqual(Meta.chamadas,[])
    def test_livro_sobe_na_vespera(self):
        self.com_gh(n=1302001); self.livro(timedelta(hours=23)); self.livro(timedelta(hours=26),n=1302002)
        r=self.roda(video=""); self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual([c[0].split("?")[0] for c in Meta.chamadas],["/yt/upload/youtube/v3/videos","/yt/sobe","/yt/upload/youtube/v3/thumbnails/set"])
        self.assertEqual(Meta.chamadas[0][1]["status"]["privacyStatus"],"private"); self.assertIn("publishAt",Meta.chamadas[0][1]["status"])
        self.assertNotIn("release create",open(self.t.name+"/log").read()); self.assertEqual(len(self.fila()),3)
        self.roda(video=""); self.assertEqual(len(Meta.chamadas),3)
        self.livro(timedelta(days=-3)); self.roda(video=""); self.assertEqual(len(self.fila()),2)
    def test_livro_sem_capa_nao_repete(self):
        Meta.falha="thumb"; self.livro(timedelta(hours=3)); r=self.roda(); self.assertEqual(r.returncode,1); self.assertIn("sem a capa",r.stdout)
        n=len(Meta.chamadas); self.assertEqual(self.roda().returncode,0); self.assertEqual(len(Meta.chamadas),n)
    def test_sem_nada_perto_termina(self):
        m,rel=self.modulo(); rel[0]=m.INICIO=datetime(2026,12,27,0,0,tzinfo=timezone.utc); ini=rel[0]
        self.assertEqual(m.vigiar(),[]); self.assertEqual(rel[0],ini)
unittest.main()
