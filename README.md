# Robô dos Shorts

Publica os Shorts de @feidantas no Instagram, no Threads e no Facebook (Reels da Página), no horário do calendário.

- `posts/085.json`: número, data e hora, redes e legenda de cada Short.
- Vídeos: todos no release em rascunho `fila-videos`, com o número no começo do nome (`22_...mp4`).
  **Nunca publique esse release**: isso abriria todos os vídeos. Na hora, o robô copia só o vídeo da vez
  para um release temporário `short-022` e o apaga em seguida.
- Limpeza: depois de publicado em todas as redes do post, o vídeo é apagado da fila, sem volta.
  Se alguma rede falhar, ele fica. Guarde os originais fora do GitHub.
- `estado.json`: o que já saiu. É o que impede post repetido; não apague.
- A variável `MODO` começa em teste. O robô só publica com `MODO` = `real`.
- Chaves (Settings > Secrets and variables > Actions): `IG_TOKEN` e `THREADS_TOKEN`.
  Nunca coloque chaves em arquivos nem em conversas. A do Threads vence em 60 dias.
- Facebook: usa a mesma `IG_TOKEN`, com a permissão `pages_manage_posts`, e acha sozinho a Página ligada ao Instagram.
- YouTube (nº 85 em diante): `youtube` em `redes`, mais `titulo`, `legenda_youtube`, `tags` e `ia` (aviso de conteúdo com IA, ligado por padrão). O vídeo vai já agendado. Chaves: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. Arquivo original, se houver, no release em rascunho `fila-originais`.
- Os nº 22 a 84 foram agendados à mão no YouTube: não ponha `youtube` neles, para não duplicar.
- Nº 2 a 21: a Página do Facebook recebe cópia do que sai no Instagram com `#shorts` até 7/1/2027.
- Variável `IG_USER_ID`: número da conta @feidantas no Instagram.
- Se algo falhar, a execução fica vermelha na aba Actions.

## Livros (só YouTube)

Os vídeos de resolução de livros usam a mesma fila, mas **saem só no YouTube, nunca em outra rede** (o `validar` recusa).

- Número de 7 algarismos: livro, volume, capítulo (2) e problema (3). `1302005` = Nussenzveig, vol. 3, cap. 2, problema 5; `1302000` = vídeo longo do capítulo. Livro 1 = Nussenzveig. Não se mistura com os números dos Shorts.
- Envio só com `ORIGINAL=1 ./enviar.sh 1302005_Tema.mp4` (release `fila-originais`). Acima de 90 MB, o script divide e o GitHub junta.
- `posts/1302005.json` como nos Shorts, com `redes` = `["youtube"]`, e a miniatura em `capas/1302005.jpg` (até 2 MB).
- O robô sobe o vídeo na véspera, privado e agendado para a hora do calendário (aba "Livros por dia"), e o apaga da fila dois dias depois de ir ao ar.

Exemplo de post:

    {"numero": 85, "quando": "2027-01-28T12:00:00-03:00",
     "redes": ["instagram", "threads", "facebook"],
     "legenda": "Texto com créditos", "legenda_threads": "Texto de até 500"}

## Horários

O GitHub atrasa o início das execuções agendadas (em 25/12/2026, mais de 5 horas). Por isso o robô é chamado de hora em hora e, quando há algo a publicar nas próximas 4 horas, fica esperando a hora certa. É normal ver uma execução "em andamento" por horas. As que esperam na fila podem aparecer como canceladas, também sem problema.

Nº 3 a 21: às 7h, 12h e 19h o robô olha o Instagram a cada minuto, por uns 20 minutos, e copia o Reel para a Página assim que ele aparece.
