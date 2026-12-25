#!/usr/bin/env bash
# Envia vídeos do servidor do Claude direto para a fila do robô.
#   ./enviar.sh 085_Tema.mp4 086_Tema.mp4              versão das redes
#   ORIGINAL=1 ./enviar.sh 085_Tema.mp4                resolução original (YouTube)
# O nome começa com o número do calendário. Até uns 90 MB por arquivo.
set -euo pipefail
aqui=$(cd "$(dirname "$0")" && pwd); ramo="entrada-$(date +%s)"
pasta=entrada; [ -n "${ORIGINAL:-}" ] && pasta=entrada/originais
[ $# -gt 0 ] || { echo "faltam os arquivos"; exit 1; }
for f in "$@"; do
  [[ "$(basename "$f")" =~ ^[0-9]+_[A-Za-z0-9._-]+\.mp4$ ]] || { echo "nome inválido: $f"; exit 1; }
  [ "$(stat -c %s "$f")" -lt 94000000 ] || { echo "grande demais: $f"; exit 1; }
done
tmp=$(mktemp -d); trap 'git -C "$aqui" worktree remove --force "$tmp/w" 2>/dev/null || true; git -C "$aqui" branch -qD "$ramo" 2>/dev/null || true; rm -rf "$tmp"' EXIT
git -C "$aqui" fetch -q origin main
git -C "$aqui" worktree add -q -b "$ramo" "$tmp/w" origin/main
mkdir -p "$tmp/w/$pasta"; cp "$@" "$tmp/w/$pasta/"
git -C "$tmp/w" add -f "$pasta"; git -C "$tmp/w" commit -qm "Vídeos para a fila"
git -C "$tmp/w" push -q origin "$ramo"
echo "enviado: $ramo"
