#!/usr/bin/env python3
"""Publica os Shorts no Instagram, no Threads, no Facebook e no YouTube no horário do calendário.

  python robo.py validar    confere todos os arquivos de posts/ (não usa a internet)
  python robo.py publicar   publica o que está na hora (só publica se MODO=real)
  python robo.py procurar   acha no Instagram o Reel indicado em REPOSTAR, sem publicar
  python robo.py repostar   leva esse Reel ao Facebook
  python robo.py contas     confere as chaves e a conta, sem publicar
"""
import glob, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

PASTA = os.environ.get("PASTA", os.path.dirname(os.path.abspath(__file__)))
ESTADO = os.path.join(PASTA, "estado.json")
REAL = os.environ.get("MODO", "teste") == "real"
CONTA = os.environ.get("CONTA", "feidantas")
ESPERA = timedelta(minutes=25)     # começa a preparar até 25 min antes
ATRASO = timedelta(hours=4)        # depois disso não publica sozinho: avisa
ORIGINAIS = "fila-originais"      # opcional: resolução original, só para o YouTube
# O GitHub atrasa horas para iniciar o robô. Por isso ele começa muito antes e
# fica esperando, dentro da mesma execução, os horários das próximas horas.
VIGIA = timedelta(minutes=float(os.environ.get("VIGIA", "240")))
HORAS_COPIA = (7, 12, 19)            # Brasília: quando saem os Reels agendados à mão
TENTATIVAS_COPIA = int(os.environ.get("TENTATIVAS_COPIA", "20"))
INICIO = datetime.now(timezone.utc)
# Vídeos dos livros: só YouTube, nunca outra rede. O número é livro, volume (1 algarismo),
# capítulo (2) e problema (3; 000 = vídeo longo): 1302005 = Nussenzveig, vol. 3, cap. 2, prob. 5.
LIVROS = 1_000_000                 # daqui para cima é livro; abaixo, Short
ESPERA_LIVRO = timedelta(hours=24)   # sobe na véspera, agendado: dá tempo de processar em HD
GUARDA_LIVRO = timedelta(days=2)     # só apaga da fila dois dias depois de ir ao ar
FILA = "fila-videos"              # release em rascunho com todos os vídeos
# Shorts 2 a 21 são agendados à mão no Instagram; a Página recebe a cópia.
COPIA_DE = datetime.fromisoformat(os.environ.get("COPIA_DE", "2026-12-25T00:00:00-03:00"))
COPIA_ATE = datetime.fromisoformat(os.environ.get("COPIA_ATE", "2027-01-07T11:00:00-03:00"))
YT_CHAVES = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
YT_CANAL = "UCiOFUxaNC9-D2HfvTkQfuEQ"
YT_BASE = os.environ.get("YT_BASE", "https://www.googleapis.com")
YT_TOKEN = os.environ.get("YT_TOKEN", "https://oauth2.googleapis.com/token")
PAUSA = float(os.environ.get("PAUSA", "20"))
REDES = {
    "instagram": {"base": os.environ.get("IG_BASE", "https://graph.facebook.com/v27.0"),
                  "chave": "IG_TOKEN", "id": "id", "criar": "media",
                  "publicar": "media_publish", "status": "status_code",
                  "tipo": "REELS", "texto": "caption", "limite": 2200},
    "threads": {"base": os.environ.get("TH_BASE", "https://graph.threads.net/v1.0"),
                "chave": "THREADS_TOKEN", "id": "id", "criar": "threads",
                "publicar": "threads_publish", "status": "status",
                "tipo": "VIDEO", "texto": "text", "limite": 500},
    # A Página usa a mesma chave do Instagram; não precisa de outra.
    "facebook": {"base": os.environ.get("IG_BASE", "https://graph.facebook.com/v27.0"),
                 "chave": "IG_TOKEN", "limite": 2200},
    "youtube": {"chave": "YT_REFRESH_TOKEN", "limite": 5000},
}


ORDEM = ["youtube", "instagram", "threads", "facebook"]


class Erro(Exception):
    pass


def agora():
    return datetime.now(timezone.utc)


def api(rede, metodo, caminho, _chave=None, _url=None, _corpo=None, **dados):
    cfg = REDES[rede]
    chave = _chave or os.environ.get(cfg["chave"], "")
    if not chave:
        raise Erro(f"{rede}: falta a chave {cfg['chave']}")
    corpo = urllib.parse.urlencode(dados)
    url = f"{cfg['base']}/{caminho}"
    if metodo == "GET" and corpo:
        url, corpo = f"{url}?{corpo}", ""
    cab = {"Authorization": f"Bearer {chave}"}
    corpo = corpo.encode() if metodo == "POST" else None
    if _corpo is not None:         # envio do arquivo de vídeo
        url, corpo = _url, _corpo
        cab = {"Authorization": f"OAuth {chave}", "offset": "0",
               "file_size": str(len(_corpo)), "Content-Type": "application/octet-stream"}
    req = urllib.request.Request(url, corpo, cab, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60 if _corpo is None else 600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        texto = e.read().decode(errors="replace")[:400].replace(chave, "***")
        raise Erro(f"{rede}: a Meta recusou ({e.code}): {texto}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise Erro(f"{rede}: sem resposta válida ({type(e).__name__})") from None


def livro(post):
    return post["numero"] >= LIVROS


def espera(post):
    return ESPERA_LIVRO if livro(post) else ESPERA


def capa(post):
    """Miniatura dos vídeos de livro, em capas/."""
    return os.path.join(PASTA, "capas", f"{post['numero']}.jpg")


def tamanho(rede, texto):
    # No Threads, emoji conta em bytes; contar tudo em bytes é o lado seguro.
    return len(texto.encode()) if rede in ("threads", "youtube") else len(texto)


def texto_de(post, rede):
    return post.get(f"legenda_{rede}") or post["legenda"]


def ler_posts():
    posts, erros, horarios = [], [], {}
    for arq in sorted(glob.glob(os.path.join(PASTA, "posts", "*.json"))):
        nome = os.path.basename(arq)
        try:
            p = json.load(open(arq, encoding="utf-8"))
            p["_quando"] = datetime.fromisoformat(p["quando"])
            if p["_quando"].tzinfo is None:
                raise ValueError("'quando' sem fuso (-03:00)")
            if int(nome[:-5]) != p["numero"]:
                raise ValueError("número diferente do nome do arquivo")
            if not p["legenda"].strip():
                raise ValueError("legenda vazia")
            if livro(p):
                if p["redes"] != ["youtube"]:
                    raise ValueError("vídeo de livro sai só no youtube")
                if not os.path.exists(capa(p)) or os.path.getsize(capa(p)) > 2_000_000:
                    raise ValueError("falta a capa, ou ela passa de 2 MB")
            for rede in p["redes"]:
                if rede not in REDES:
                    raise ValueError(f"rede desconhecida: {rede}")
                n, lim = tamanho(rede, texto_de(p, rede)), REDES[rede]["limite"]
                if n > lim:
                    raise ValueError(f"texto do {rede} tem {n}, o limite é {lim}")
            if "youtube" in p["redes"]:
                if not 0 < len(p["titulo"]) <= 100:
                    raise ValueError("o título do youtube precisa ter de 1 a 100 caracteres")
                if sum(len(t) + 3 for t in p.get("tags", [])) > 500:
                    raise ValueError("as tags passam de 500 caracteres")
                if set("<>") & set(p["titulo"] + texto_de(p, "youtube")):
                    raise ValueError("o youtube não aceita < nem > no texto")
            if p["_quando"] in horarios:
                raise ValueError(f"mesmo horário do {horarios[p['_quando']]}")
            horarios[p["_quando"]] = nome
            posts.append(p)
        except (KeyError, ValueError, TypeError, AttributeError) as e:
            erros.append(f"{nome}: {e if not isinstance(e, KeyError) else 'falta ' + str(e)}")
    return posts, erros


def ler_estado():
    return json.load(open(ESTADO, encoding="utf-8")) if os.path.exists(ESTADO) else {}


def gravar(estado, msg):
    """Salva e envia ao GitHub. Se não conseguir enviar, para antes de publicar."""
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=1, sort_keys=True)
    if os.environ.get("GITHUB_ACTIONS"):
        for cmd in (["add", "estado.json"], ["commit", "-m", msg],
                    ["pull", "--rebase"], ["push"]):
            subprocess.run(["git", *cmd], cwd=PASTA, check=True)


def gh(*args):
    return subprocess.run(["gh", *args, "-R", os.environ["GITHUB_REPOSITORY"]],
                          check=True, capture_output=True, text=True).stdout


def na_fila(numero, fila=FILA):
    """Arquivos deste número na fila: '022_...mp4' ou '22_...mp4'."""
    nomes = json.loads(gh("release", "view", fila, "--json", "assets"))["assets"]
    return [a["name"] for a in nomes
            if re.match(rf"0*{numero}[_.]", a["name"]) and a["name"].endswith(".mp4")]


def tem_originais():
    return any(r["tagName"] == ORIGINAIS for r in
               json.loads(gh("release", "list", "-L", "1000", "--json", "tagName")))


def baixar(numero, original=False):
    """O arquivo do vídeo, direto da fila (o original, se pedido e houver)."""
    if os.environ.get("VIDEO_BASE"):
        return b"video"
    fila = FILA
    if original and tem_originais() and na_fila(numero, ORIGINAIS):
        fila = ORIGINAIS
    nomes = na_fila(numero, fila)
    if len(nomes) != 1:
        raise Erro(f"esperava 1 vídeo na fila e achei {len(nomes)}")
    with tempfile.TemporaryDirectory() as d:
        gh("release", "download", fila, "-p", nomes[0], "-D", d)
        with open(os.path.join(d, nomes[0]), "rb") as f:
            return f.read()


def liberar_video(numero):
    """Copia só este vídeo da fila oculta para um release público temporário."""
    if os.environ.get("VIDEO_BASE"):
        return f"{os.environ['VIDEO_BASE']}/{numero:03d}.mp4"
    nomes = na_fila(numero)
    if len(nomes) != 1:
        raise Erro(f"esperava 1 vídeo na fila e achei {len(nomes)}")
    recolher_video(numero)         # sobra de uma tentativa anterior
    tag, repo = f"short-{numero:03d}", os.environ["GITHUB_REPOSITORY"]
    with tempfile.TemporaryDirectory() as d:
        gh("release", "download", FILA, "-p", nomes[0], "-D", d)
        novo = os.path.join(d, f"{numero:03d}.mp4")
        os.rename(os.path.join(d, nomes[0]), novo)
        gh("release", "create", tag, novo, "-t", tag, "-n", "Temporário", "--latest=false")
    return f"https://github.com/{repo}/releases/download/{tag}/{numero:03d}.mp4"


def recolher_video(numero):
    """Apaga o release temporário. O vídeo continua na fila."""
    if os.environ.get("VIDEO_BASE"):
        return
    tag = f"short-{numero:03d}"
    if any(r["tagName"] == tag for r in
           json.loads(gh("release", "list", "-L", "1000", "--json", "tagName"))):
        gh("release", "delete", tag, "--cleanup-tag", "-y")


def limpar(posts, estado):
    """Apaga da fila, de vez, só os vídeos já publicados em todas as redes do post."""
    falhas = []
    for p in posts:
        n = str(p["numero"])
        feito = estado.get(n, {})
        if feito.get("limpo") or not p["redes"] or any(
                feito.get(r, {}).get("situacao") != "publicado" for r in p["redes"]):
            continue
        if livro(p) and agora() < p["_quando"] + GUARDA_LIVRO:
            continue
        try:
            recolher_video(p["numero"])
            for nome in na_fila(p["numero"]):
                gh("release", "delete-asset", FILA, nome, "-y")
            if tem_originais():
                for nome in na_fila(p["numero"], ORIGINAIS):
                    gh("release", "delete-asset", ORIGINAIS, nome, "-y")
            feito["limpo"] = True
            gravar(estado, f"Nº {n}: vídeo apagado do GitHub")
            print(f"Nº {n}: espaço liberado")
        except subprocess.CalledProcessError:
            falhas.append(f"Nº {n}: publicado, mas não consegui apagar o vídeo do GitHub")
    return falhas


def pagina():
    """A Página ligada ao Instagram do robô, com a chave dela."""
    ig = os.environ.get("IG_USER_ID", "")
    dados = api("facebook", "GET", "me/accounts", limit=100,
                fields="id,name,access_token,tasks,instagram_business_account")["data"]
    for p in dados:
        if ig and p.get("instagram_business_account", {}).get("id") == ig:
            if "CREATE_CONTENT" not in p.get("tasks", ["CREATE_CONTENT"]):
                raise Erro("facebook: a chave não pode publicar nesta Página")
            return p
    raise Erro("facebook: a chave não enxerga a Página ligada ao Instagram")


def conferir_facebook():
    p = pagina()
    dadas = [x["permission"] for x in api("facebook", "GET", "me/permissions")["data"]
             if x.get("status") == "granted"]
    if "pages_manage_posts" not in dadas:
        raise Erro("facebook: falta a permissão pages_manage_posts na chave IG_TOKEN")
    return p["name"]


def preparar_facebook(post, video=None):
    """Envia o arquivo à Página. Ainda não publica."""
    p = pagina()
    video = video or baixar(post["numero"])
    ini = api("facebook", "POST", f"{p['id']}/video_reels", _chave=p["access_token"],
              upload_phase="start")
    destino = ini["upload_url"]
    if not destino.startswith(os.environ.get("RUPLOAD", "https://rupload.facebook.com/")):
        raise Erro("facebook: endereço de envio inesperado")
    ok = api("facebook", "POST", "", _chave=p["access_token"], _url=destino, _corpo=video)
    if not ok.get("success"):
        raise Erro("facebook: o envio do vídeo não terminou")
    return p, ini["video_id"]


def concluir_facebook(p, vid, texto):
    """Publica e só confirma quando o Facebook disser que o Reel está no ar."""
    ok = api("facebook", "POST", f"{p['id']}/video_reels", _chave=p["access_token"],
             video_id=vid, upload_phase="finish", video_state="PUBLISHED", description=texto)
    if not ok.get("success"):
        raise Erro("facebook: a Página não aceitou a publicação")
    for _ in range(45):
        s = api("facebook", "GET", vid, _chave=p["access_token"], fields="status")["status"]
        fases = [s.get(f, {}).get("status") for f in ("processing_phase", "publishing_phase")]
        if s.get("video_status") == "error" or "error" in fases:
            raise Erro("facebook: deu erro ao processar o vídeo")
        if fases[1] == "complete":
            return vid
        time.sleep(PAUSA)
    raise Erro("facebook: enviado, mas sem confirmação")


def google(url, dados=None, chave=None, metodo=None, **cab):
    if chave:
        cab["Authorization"] = f"Bearer {chave}"
    req = urllib.request.Request(url, dados, cab, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return r.headers, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        texto = e.read().decode(errors="replace")[:400]
        for v in (chave, *(os.environ.get(k) for k in YT_CHAVES)):
            texto = texto.replace(v, "***") if v else texto
        raise Erro(f"youtube: o Google recusou ({e.code}): {texto}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise Erro(f"youtube: sem resposta válida ({type(e).__name__})") from None


def chave_renovacao():
    """Aceita só a chave ou a resposta inteira do Google colada no segredo."""
    texto = os.environ["YT_REFRESH_TOKEN"].strip()
    m = re.search(r'"refresh_token"\s*:\s*"([^"]+)"', texto) or re.search(r"1//[\w-]+", texto)
    achada = (m.group(m.lastindex or 0) if m else texto).replace("\\/", "/")
    if achada != texto and os.environ.get("GITHUB_ACTIONS"):
        print(f"::add-mask::{achada}")        # o GitHub esconde a chave no registro
    os.environ["YT_REFRESH_TOKEN"] = achada
    return achada


def canal_youtube():
    """Chave de curta duração e nome do canal; confere se é o canal certo."""
    falta = [k for k in YT_CHAVES if not os.environ.get(k)]
    if falta:
        raise Erro(f"youtube: falta {', '.join(falta)}")
    ident, segredo = (os.environ[k].strip() for k in YT_CHAVES[:2])
    renovar = chave_renovacao()
    _, t = google(YT_TOKEN, urllib.parse.urlencode({
        "client_id": ident, "client_secret": segredo, "refresh_token": renovar,
        "grant_type": "refresh_token"}).encode())
    chave = t["access_token"]
    _, c = google(f"{YT_BASE}/youtube/v3/channels?part=snippet&mine=true", chave=chave)
    canais = c.get("items", [])
    if [x["id"] for x in canais] != [YT_CANAL]:
        raise Erro("youtube: a chave não é do canal Prof. Fernando [Física]")
    return chave, canais[0]["snippet"]["title"]


def enviar_youtube(post, antes):
    """Envia o vídeo já agendado para a hora do post. antes() roda logo antes do envio."""
    chave, _ = canal_youtube()
    video = baixar(post["numero"], original=True)
    status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": post.get("ia", True)}
    if post["_quando"] > agora() + timedelta(minutes=3):
        status.update(privacyStatus="private", publishAt=post["_quando"].isoformat())
    corpo = {"snippet": {"title": post["titulo"], "description": texto_de(post, "youtube"),
                         "tags": post.get("tags", []), "categoryId": "27",
                         "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"},
             "status": status}
    cab, _ = google(f"{YT_BASE}/upload/youtube/v3/videos?uploadType=resumable"
                    "&part=snippet,status", json.dumps(corpo).encode(), chave, "POST",
                    **{"Content-Type": "application/json; charset=UTF-8",
                       "X-Upload-Content-Type": "video/mp4",
                       "X-Upload-Content-Length": str(len(video))})
    destino = cab["Location"] or ""
    if not destino.startswith(YT_BASE + "/"):
        raise Erro("youtube: endereço de envio inesperado")
    antes()
    _, v = google(destino, video, chave, "PUT", **{"Content-Type": "video/mp4"})
    if v["status"].get("uploadStatus") in ("failed", "rejected"):
        raise Erro("youtube: o vídeo foi recusado")
    return v["id"]


def enviar_capa(post, vid):
    chave, _ = canal_youtube()
    with open(capa(post), "rb") as f:
        google(f"{YT_BASE}/upload/youtube/v3/thumbnails/set?videoId={vid}&uploadType=media",
               f.read(), chave, "POST", **{"Content-Type": "image/jpeg"})


def conta(rede):
    quem = "me"
    if rede == "instagram":        # o login unificado da Meta não aceita "me"
        quem = os.environ.get("IG_USER_ID", "")
        if not quem.isdigit():
            raise Erro("instagram: falta a variável IG_USER_ID")
    eu = api(rede, "GET", quem, fields=f"{REDES[rede]['id']},username")
    if eu.get("username") != CONTA:
        raise Erro(f"{rede}: a chave é de @{eu.get('username')}, e não de @{CONTA}")
    return eu[REDES[rede]["id"]]


def preparar(rede, uid, post, url):
    cfg = REDES[rede]
    dados = {"media_type": cfg["tipo"], "video_url": url, cfg["texto"]: texto_de(post, rede)}
    if rede == "instagram":
        dados["share_to_feed"] = "true"
    cid = api(rede, "POST", f"{uid}/{cfg['criar']}", **dados)["id"]
    for _ in range(45):
        s = api(rede, "GET", cid, fields=cfg["status"]).get(cfg["status"])
        if s == "FINISHED":
            return cid
        if s in ("ERROR", "EXPIRED"):
            raise Erro(f"{rede}: a Meta não aceitou o vídeo ({s})")
        time.sleep(PAUSA)
    raise Erro(f"{rede}: o vídeo não terminou de processar")


def publicar():
    posts, falhas = ler_posts()
    estado, t = ler_estado(), agora()
    for p in sorted(posts, key=lambda x: x["_quando"]):
        n, feito = str(p["numero"]), estado.get(str(p["numero"]), {})
        faltam = [r for r in p["redes"] if feito.get(r, {}).get("situacao") != "publicado"]
        if not faltam or p["_quando"] - t > espera(p):
            continue
        travados = [r for r in faltam if feito.get(r, {}).get("situacao") == "enviando"]
        for r in travados:
            falhas.append(f"Nº {n}, {r}: não sei se saiu; confira na rede antes de repetir")
        faltam = [r for r in faltam if r not in travados]
        if not faltam:
            continue
        if t - p["_quando"] > ATRASO:
            falhas.append(f"Nº {n}: passou do horário e não saiu em {', '.join(faltam)}")
            continue
        if not REAL:
            print(f"[TESTE] publicaria o Nº {n} em {', '.join(faltam)} às {p['quando']}")
            continue
        prontos = []
        try:
            # O YouTube recebe o arquivo direto; só as outras redes precisam do link público.
            url = liberar_video(p["numero"]) if faltam != ["youtube"] else None
            for r in sorted(faltam, key=ORDEM.index):
                try:
                    if r == "youtube":        # vai já agendado; não espera a hora
                        def antes():
                            estado.setdefault(n, {})[r] = {"situacao": "enviando"}
                            gravar(estado, f"Nº {n}: enviando ao youtube")
                        mid = enviar_youtube(p, antes)
                        estado[n][r] = {"situacao": "publicado", "id": mid,
                                        "em": agora().isoformat(timespec="seconds")}
                        gravar(estado, f"Nº {n}: enviado ao youtube")
                        print(f"Nº {n} no youtube: https://youtu.be/{mid}")
                        if livro(p):
                            try:
                                enviar_capa(p, mid)
                            except Erro as e:
                                falhas.append(f"Nº {n}: o vídeo subiu, mas sem a capa: {e}")
                        continue
                    if r == "facebook":
                        prontos.append((r, *preparar_facebook(p)))
                        continue
                    uid = conta(r)
                    prontos.append((r, uid, preparar(r, uid, p, url)))
                except (Erro, KeyError) as e:
                    falhas.append(f"Nº {n}: {e}")
            if prontos:
                time.sleep(max(0, (p["_quando"] - agora()).total_seconds()))
            for r, uid, cid in prontos:
                try:
                    estado.setdefault(n, {})[r] = {"situacao": "enviando"}
                    gravar(estado, f"Nº {n}: enviando ao {r}")
                    if r == "facebook":
                        mid = concluir_facebook(uid, cid, texto_de(p, r))
                    else:
                        mid = api(r, "POST", f"{uid}/{REDES[r]['publicar']}",
                                  creation_id=cid)["id"]
                    estado[n][r] = {"situacao": "publicado", "id": mid,
                                    "em": agora().isoformat(timespec="seconds")}
                    gravar(estado, f"Nº {n}: publicado no {r}")
                    print(f"Nº {n} publicado no {r}")
                except (Erro, KeyError) as e:
                    falhas.append(f"Nº {n}: {e} (confira na rede antes de repetir)")
        except Erro as e:
            falhas.append(f"Nº {n}: {e}")
        except subprocess.CalledProcessError as e:
            falhas.append(f"Nº {n}: falhou o comando {' '.join(e.cmd[:3])}")
        finally:
            try:
                recolher_video(p["numero"])
            except subprocess.CalledProcessError:
                falhas.append(f"Nº {n}: o vídeo temporário continua público; apague o release")
    if REAL and not os.environ.get("VIDEO_BASE"):
        falhas += limpar(posts, estado)
    return falhas


def reel_do_instagram(dia, trecho):
    """O único Reel daquele dia (Brasília) cuja legenda tem o trecho."""
    uid = conta("instagram")
    itens = api("instagram", "GET", f"{uid}/media", limit=50,
                fields="id,caption,media_type,media_url,timestamp,permalink")["data"]
    br = timezone(timedelta(hours=-3))
    achados = []
    for m in itens:
        q = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(br)
        if m["media_type"] == "VIDEO" and q.date().isoformat() == dia:
            print(f"no Instagram: {q:%d/%m %H:%M} {m['permalink']} | "
                  f"{m.get('caption', '')[:90]!r}")
            if trecho.lower() in m.get("caption", "").lower():
                achados.append(m)
    if len(achados) != 1:
        raise Erro(f"esperava 1 Reel e achei {len(achados)}")
    if not achados[0].get("media_url"):
        raise Erro("o Instagram não liberou o arquivo deste Reel")
    return achados[0]


def copiar_do_instagram():
    """Shorts 2 a 21: leva à Página o que já saiu no Instagram, um por execução."""
    estado = ler_estado()
    feitas = estado.setdefault("copias", {})
    presas = [i for i, c in feitas.items() if c["situacao"] == "enviando"]
    falhas = [f"cópia {i}: não sei se saiu; confira na Página" for i in presas]
    if not COPIA_DE <= agora():
        return falhas
    itens = api("instagram", "GET", f"{conta('instagram')}/media", limit=50,
                fields="id,caption,media_type,media_url,timestamp")["data"]
    for m in sorted(itens, key=lambda x: x["timestamp"]):
        q = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        if (m["media_type"] != "VIDEO" or m["id"] in feitas or not COPIA_DE <= q < COPIA_ATE
                or "#shorts" not in m.get("caption", "").lower()):
            continue
        titulo = m["caption"].split("\n")[0]
        if not m.get("media_url"):
            falhas.append(f"cópia: o Instagram não liberou o arquivo de {titulo!r}")
            continue
        with urllib.request.urlopen(m["media_url"], timeout=300) as resp:
            video = resp.read()
        p, vid = preparar_facebook(None, video)
        feitas[m["id"]] = {"situacao": "enviando"}
        gravar(estado, "Cópia do Instagram: enviando ao facebook")
        mid = concluir_facebook(p, vid, m["caption"])
        feitas[m["id"]] = {"situacao": "publicado", "id": mid,
                           "em": agora().isoformat(timespec="seconds")}
        gravar(estado, "Cópia do Instagram: publicada no facebook")
        print(f"copiado para o facebook: {titulo}", flush=True)
        break
    return falhas


def tentar_copia():
    """Uma tentativa de cópia. Devolve as falhas e se algum Reel foi copiado."""
    def quantas():
        return sum(c["situacao"] == "publicado"
                   for c in ler_estado().get("copias", {}).values())
    antes = quantas()
    try:
        falhas = copiar_do_instagram()
    except (Erro, KeyError, OSError, subprocess.CalledProcessError) as e:
        falhas = [f"cópia: {e if isinstance(e, Erro) else type(e).__name__}"]
    return falhas, quantas() > antes


def proximo_alvo(t):
    """O próximo horário a esperar nesta execução: (quando acordar, é cópia?)."""
    alvos, estado = [], ler_estado()
    for p in ler_posts()[0]:
        feito = estado.get(str(p["numero"]), {})
        if p["_quando"] - espera(p) > t and any(r not in feito for r in p["redes"]):
            alvos.append((p["_quando"] - espera(p), False))
    br = t.astimezone(timezone(timedelta(hours=-3)))
    for dia in (0, 1):
        for h in HORAS_COPIA:
            q = (br + timedelta(days=dia)).replace(hour=h, minute=0, second=0, microsecond=0)
            if q > t and COPIA_DE <= q < COPIA_ATE:
                alvos.append((q, True))
    alvos = [a for a in alvos if a[0] <= INICIO + VIGIA]
    return min(alvos, default=None)


def vigiar():
    """Publica o que está na hora e espera os próximos horários."""
    falhas = publicar()
    if not REAL:
        return falhas
    if agora() < COPIA_ATE + timedelta(days=2):
        falhas += tentar_copia()[0]
    while alvo := proximo_alvo(agora()):
        quando, copia = alvo
        print(f"esperando até {quando.astimezone(timezone(timedelta(hours=-3))):%d/%m %H:%M}"
              f" ({'cópia do Instagram' if copia else 'post da fila'})", flush=True)
        time.sleep(max(0, (quando - agora()).total_seconds()) + 1)
        if os.environ.get("GITHUB_ACTIONS"):   # pega mudanças feitas durante a espera
            subprocess.run(["git", "pull", "--rebase"], cwd=PASTA, check=True)
        if not copia:
            falhas += publicar()
            continue
        for _ in range(TENTATIVAS_COPIA):      # o Reel pode demorar a aparecer
            novas, copiou = tentar_copia()
            if copiou:
                break
            time.sleep(PAUSA * 3)
        falhas += novas
    return list(dict.fromkeys(falhas))


def repostar(so_ver):
    """Leva ao Facebook um Reel que já saiu no Instagram (REPOSTAR='1|2026-12-24|Nobel')."""
    n, dia, trecho = os.environ["REPOSTAR"].split("|")
    estado = ler_estado()
    if "facebook" in estado.get(n, {}):
        raise Erro(f"Nº {n}: já foi enviado ao Facebook")
    m = reel_do_instagram(dia, trecho)
    if so_ver:
        print("legenda completa:\n" + m["caption"])
        return
    with urllib.request.urlopen(m["media_url"], timeout=300) as r:
        video = r.read()
    p, vid = preparar_facebook({"numero": int(n)}, video)
    estado.setdefault(n, {})["facebook"] = {"situacao": "enviando"}
    gravar(estado, f"Nº {n}: enviando ao facebook")
    mid = concluir_facebook(p, vid, m["caption"])
    estado[n]["facebook"] = {"situacao": "publicado", "id": mid,
                             "em": agora().isoformat(timespec="seconds")}
    gravar(estado, f"Nº {n}: publicado no facebook")
    print(f"Nº {n} publicado no facebook: https://www.facebook.com/reel/{mid}")


def main():
    acao = sys.argv[1] if len(sys.argv) > 1 else "validar"
    if acao == "validar":
        posts, falhas = ler_posts()
        print(f"{len(posts)} posts certos")
    elif acao == "contas":
        falhas = []
        for r in REDES:
            if r == "youtube" and not os.environ.get("YT_REFRESH_TOKEN"):
                print("youtube: ainda sem chave")
                continue
            try:
                if r == "youtube":
                    print(f"youtube: chave certa, canal {canal_youtube()[1]}")
                    continue
                if r == "facebook":
                    print(f"facebook: chave certa, Página {conferir_facebook()}")
                    continue
                conta(r)
                print(f"{r}: chave certa, conta @{CONTA}")
            except (Erro, KeyError) as e:
                falhas.append(str(e))
    elif acao == "publicar":
        falhas = vigiar()
    elif acao in ("procurar", "repostar"):
        falhas = []
        try:
            repostar(acao == "procurar")
        except (Erro, KeyError, OSError) as e:
            falhas.append(str(e) if isinstance(e, Erro) else type(e).__name__)
    else:
        sys.exit(__doc__)
    for f in falhas:
        print("ERRO:", f)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
