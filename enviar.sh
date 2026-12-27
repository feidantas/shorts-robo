#!/usr/bin/env bash
# Envia vídeos do servidor do Claude direto para a fila do robô.
#   ./enviar.sh 085_Tema.mp4 086_Tema.mp4              versão das redes
#   ORIGINAL=1 ./enviar.sh 085_Tema.mp4                resolução original (YouTube)
# O nome começa com o número do calendário. Acima de 90 MB, vai em partes,
# e o GitHub junta de novo. Livros (nº 1000000 em diante) vão só com ORIGINAL=1.
# Mande um lote por vez e espere a execução "Receber vídeos" terminar.
set -euo pipefail
aqui=$(cd "$(dirname "$0")" && pwd); ramo="entrada-$(date +%s)"
pasta=entrada; [ -n "${ORIGINAL:-}" ] && pasta=entrada/originais
[ $# -gt 0 ] || { echo "faltam os arquivos"; exit 1; }
for f in "$@"; do
  [[ "$(basename "$f")" =~ ^[0-9]+_[A-Za-z0-9._-]+\.mp4$ ]] || { echo "nome inválido: $f"; exit 1; }
  n=$(basename "$f"); n=$((10#${n%%_*}))
  [ "$n" -lt 1000000 ] || [ -n "${ORIGINAL:-}" ] || { echo "livro só com ORIGINAL=1: $f"; exit 1; }
done
tmp=$(mktemp -d); trap 'git -C "$aqui" worktree remove --force "$tmp/w" 2>/dev/null || true; git -C "$aqui" branch -qD "$ramo" 2>/dev/null || true; rm -rf "$tmp"' EXIT
git -C "$aqui" fetch -q origin main
git -C "$aqui" worktree add -q -b "$ramo" "$tmp/w" origin/main
mkdir -p "$tmp/w/$pasta"
for f in "$@"; do
  if [ "$(stat -Lc %s "$f")" -lt 90000000 ]; then cp "$f" "$tmp/w/$pasta/"
  else split -b 90000000 -d "$f" "$tmp/w/$pasta/$(basename "$f").parte"; fi
done
git -C "$tmp/w" add -f "$pasta"; git -C "$tmp/w" commit -qm "Vídeos para a fila"
git -C "$tmp/w" push -q origin "$ramo"
echo "enviado: $ramo"
