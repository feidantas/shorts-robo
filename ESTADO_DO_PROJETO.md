# Estado do projeto (25/12/2026)

O robô está ligado (`MODO` = `real`). Como ele funciona está no `README.md`.

| Rede | Agendados à mão | Robô |
|---|---|---|
| Instagram | 2 a 4, 6 a 43, 50 e 51 | 5, 44 a 49 e 52 a 84 |
| Threads | 2 a 24, 37 e 40 | 25 a 36, 38, 39 e 41 a 84 |
| Facebook (Página Prof. Fernando Física) | nenhum | 2 a 21 copiados do Instagram; 22 a 84 pela fila |
| YouTube | até o 84 | do 85 em diante |

O nº 1 já saiu nas quatro redes.

## Testado de verdade
- Chaves das quatro redes e um Reel no Facebook (nº 1).

## Ainda só simulado
- Tirar o vídeo da fila e publicar (primeiro: nº 22, 7/1/2027, 12h, só no Facebook).
- Threads (primeiro: nº 25, 8/1, 12h) e Instagram (primeiro: nº 5, 28/12, 19h; só no Instagram, a Página recebe a cópia).
- Envio ao YouTube (primeiro: nº 85, 28/1, 12h).

## Shorts novos
Há mais Shorts em produção, e todos entram no robô (85 em diante, nas quatro redes). O calendário de Shorts manda: número, data e horário vêm sempre dele.
1. O Claude envia direto do servidor onde o vídeo foi produzido, sem o Fernando baixar nada: `./enviar.sh 085_Tema.mp4` (versão das redes) e `ORIGINAL=1 ./enviar.sh 085_Tema.mp4` (original, para o YouTube). O vídeo vai para o release em rascunho `fila-videos` ou `fila-originais`. Nunca publicar esses releases.
   Conferir na execução "Receber vídeos" se cada um foi guardado e só então apagar a cópia do servidor.
2. Criar `posts/NNN.json` com a data e a hora do calendário, `titulo`, legendas com os créditos e `tags`.
3. Rodar `python3 robo.py validar` e mostrar as legendas ao Fernando antes de enviar.

## Livros (27/12/2026)
Pedido do Fernando: mesma dinâmica dos Shorts, mas única e exclusivamente no YouTube. Regras no `README.md`.
Janeiro: 60 problemas e 4 vídeos longos do Nussenzveig, de 4 a 31/1. Vídeos na fila (`fila-originais`), posts e capas no repositório desde 27/12, com o ok dele nos textos.
Mudança de 29/12 (pedido do Fernando, um vídeo longo de cada volume por mês): o 1407000 passou para 17/1, 8h, e o 1303000 para 7/2, 16h. No dia 24/1, 8h, entra o 1102000 (V1, cap. 2), ainda não produzido.
O primeiro (nº 1302001, 4/1, 8h) sobe em 3/1 e será também o primeiro envio real do robô ao YouTube.

## A fazer
- Até 28/1: pôr na fila do 85 em diante, com `youtube` nas redes, `titulo`, `legenda_youtube` e `tags`. Datas e temas vêm do calendário de Shorts.
- Por volta de 23/2/2027: renovar a chave do Threads (`THREADS_TOKEN`), que dura 60 dias.
- Antes de pôr uma rede em um post, conferir se ele já não está agendado à mão nela.
- Foto e capa da Página do Facebook.

## Horários (25/12/2026, à noite)

O nº 2 só foi ao Facebook com execução manual, porque o GitHub atrasa as execuções agendadas (mais de 5 h nesse dia). Agora o robô é chamado de hora em hora e espera, por até 4 horas, o horário certo. Falta confirmar com um caso real: nº 3, em 26/12, às 19h.
