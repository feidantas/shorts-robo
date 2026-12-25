# Robô dos Shorts

Publica os Shorts de @feidantas no Instagram e no Threads, no horário do calendário.

- `posts/085.json`: número, data e hora, redes e legenda de cada Short.
- Vídeo: release em rascunho com a tag `short-085`, arquivo `085.mp4`. Fica oculto até a hora.
- `estado.json`: o que já saiu. É o que impede post repetido; não apague.
- A variável `MODO` começa em teste. O robô só publica com `MODO` = `real`.
- Chaves (Settings > Secrets and variables > Actions): `IG_TOKEN` e `THREADS_TOKEN`.
  Nunca coloque chaves em arquivos nem em conversas. A do Threads vence em 60 dias.
- Variável `IG_USER_ID`: número da conta @feidantas no Instagram.
- Se algo falhar, a execução fica vermelha na aba Actions.

Exemplo de post:

    {"numero": 85, "quando": "2027-01-28T12:00:00-03:00",
     "redes": ["instagram", "threads"],
     "legenda": "Texto com créditos", "legenda_threads": "Texto de até 500"}
