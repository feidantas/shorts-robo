#!/usr/bin/env python3
"""Publica os Shorts no Instagram e no Threads no horário do calendário.

  python robo.py validar    confere todos os arquivos de posts/ (não usa a internet)
  python robo.py publicar   publica o que está na hora (só publica se MODO=real)
  python robo.py contas     confere as chaves e a conta, sem publicar
"""
import glob, json, os, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

PASTA = os.environ.get("PASTA", os.path.dirname(os.path.abspath(__file__)))
ESTADO = os.path.join(PASTA, "estado.json")
REAL = os.environ.get("MODO", "teste") == "real"
CONTA = os.environ.get("CONTA", "feidantas")
ESPERA = timedelta(minutes=25)     # começa a preparar até 25 min antes
ATRASO = timedelta(hours=4)        # depois disso não publica sozinho: avisa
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
}


class Erro(Exception):
    pass


def agora():
    return datetime.now(timezone.utc)


def api(rede, metodo, caminho, **dados):
    cfg = REDES[rede]
    chave = os.environ.get(cfg["chave"], "")
    if not chave:
        raise Erro(f"{rede}: falta a chave {cfg['chave']}")
    corpo = urllib.parse.urlencode(dados)
    url = f"{cfg['base']}/{caminho}"
    if metodo == "GET" and corpo:
        url, corpo = f"{url}?{corpo}", ""
    req = urllib.request.Request(url, corpo.encode() if metodo == "POST" else None,
                                 {"Authorization": f"Bearer {chave}"}, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        texto = e.read().decode(errors="replace")[:400].replace(chave, "***")
        raise Erro(f"{rede}: a Meta recusou ({e.code}): {texto}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise Erro(f"{rede}: sem resposta válida ({type(e).__name__})") from None


def tamanho(rede, texto):
    # No Threads, emoji conta em bytes; contar tudo em bytes é o lado seguro.
    return len(texto.encode()) if rede == "threads" else len(texto)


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
            for rede in p["redes"]:
                if rede not in REDES:
                    raise ValueError(f"rede desconhecida: {rede}")
                n, lim = tamanho(rede, texto_de(p, rede)), REDES[rede]["limite"]
                if n > lim:
                    raise ValueError(f"texto do {rede} tem {n}, o limite é {lim}")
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


def liberar_video(numero, publico):
    """O vídeo fica num release em rascunho (oculto) e só abre na hora de publicar."""
    if os.environ.get("VIDEO_BASE"):
        return f"{os.environ['VIDEO_BASE']}/{numero:03d}.mp4"
    tag, repo = f"short-{numero:03d}", os.environ["GITHUB_REPOSITORY"]
    subprocess.run(["gh", "release", "edit", tag, "-R", repo,
                    f"--draft={'false' if publico else 'true'}"], check=True)
    return f"https://github.com/{repo}/releases/download/{tag}/{numero:03d}.mp4"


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
        if not faltam or p["_quando"] - t > ESPERA:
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
            url = liberar_video(p["numero"], True)
            for r in faltam:
                try:
                    uid = conta(r)
                    prontos.append((r, uid, preparar(r, uid, p, url)))
                except (Erro, KeyError) as e:
                    falhas.append(f"Nº {n}: {e}")
            time.sleep(max(0, (p["_quando"] - agora()).total_seconds()))
            for r, uid, cid in prontos:
                try:
                    estado.setdefault(n, {})[r] = {"situacao": "enviando"}
                    gravar(estado, f"Nº {n}: enviando ao {r}")
                    mid = api(r, "POST", f"{uid}/{REDES[r]['publicar']}", creation_id=cid)["id"]
                    estado[n][r] = {"situacao": "publicado", "id": mid,
                                    "em": agora().isoformat(timespec="seconds")}
                    gravar(estado, f"Nº {n}: publicado no {r}")
                    print(f"Nº {n} publicado no {r}")
                except (Erro, KeyError) as e:
                    falhas.append(f"Nº {n}: {e} (confira na rede antes de repetir)")
        except subprocess.CalledProcessError as e:
            falhas.append(f"Nº {n}: falhou o comando {e.cmd[0]} {e.cmd[1]}")
        finally:
            try:
                liberar_video(p["numero"], False)
            except subprocess.CalledProcessError:
                falhas.append(f"Nº {n}: o vídeo não voltou a ficar oculto")
    return falhas


def main():
    acao = sys.argv[1] if len(sys.argv) > 1 else "validar"
    if acao == "validar":
        posts, falhas = ler_posts()
        print(f"{len(posts)} posts certos")
    elif acao == "contas":
        falhas = []
        for r in REDES:
            try:
                conta(r)
                print(f"{r}: chave certa, conta @{CONTA}")
            except (Erro, KeyError) as e:
                falhas.append(str(e))
    elif acao == "publicar":
        falhas = publicar()
    else:
        sys.exit(__doc__)
    for f in falhas:
        print("ERRO:", f)
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
