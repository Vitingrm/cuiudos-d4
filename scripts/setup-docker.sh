#!/usr/bin/env bash
# Configura o Docker (instalação via snap) para rodar sem sudo e prepara o projeto.
# Uso: sudo bash scripts/setup-docker.sh
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "Execute com sudo: sudo bash $0" >&2
    exit 1
fi

USUARIO="${SUDO_USER:-}"
if [ -z "$USUARIO" ] || [ "$USUARIO" = "root" ]; then
    echo "Execute a partir do seu usuário normal com sudo (não como root direto)." >&2
    exit 1
fi

echo "==> Criando grupo docker (se necessário)"
getent group docker >/dev/null || groupadd --system docker

echo "==> Adicionando $USUARIO ao grupo docker"
usermod -aG docker "$USUARIO"

echo "==> Reiniciando o Docker para aplicar o grupo ao socket"
if snap list docker >/dev/null 2>&1; then
    snap disable docker
    snap enable docker
else
    systemctl enable --now docker
    systemctl restart docker
fi

for _ in $(seq 1 30); do
    [ -S /var/run/docker.sock ] && break
    sleep 1
done
ls -l /var/run/docker.sock

echo
echo "Pronto. Agora, no seu terminal (sem sudo):"
echo "  newgrp docker        # ou faça logout/login"
echo "  cd $(cd "$(dirname "$0")/.." && pwd) && docker compose up --build"
