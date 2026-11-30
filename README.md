# nerds04-eventos-academicos

Repositório da equipe Nerds04 para o domínio D4 — Eventos acadêmicos.

Tema de aprofundamento: T4 — Docker Compose multi-serviço.

Sistema de inscrição, pagamento e emissão de certificados para eventos acadêmicos. Mais detalhes em
[docs/visao-produto.md](docs/visao-produto.md) e [docs/equipe.md](docs/equipe.md).

## Serviços

- `services/inscricao`: eventos, inscrições e relatórios. Coordena o fluxo com os outros serviços.
- `services/pagamento`: pagamento simulado e estorno.
- `services/certificados`: emissão e validação de certificados.
- `frontend`: React, servido pelo nginx.
- PostgreSQL com um banco para cada serviço.

Fluxo: o participante se inscreve, paga, a coordenação confirma a presença e o certificado é emitido.
Se o pagamento falhar, a inscrição é cancelada e a vaga liberada.

## Rodando

```bash
docker compose up --build
```

- Sistema: http://localhost:8080 (aba Coordenação usa o token `admin`)
- Banco (Adminer): http://localhost:8081, servidor `db`, usuário e senha `eventos`
- Cartões de teste: `4111 1111 1111 1111` aprova, `4000 0000 0000 0002` recusa

Testes:

```bash
docker compose exec inscricao python manage.py test   # idem para pagamento e certificados
python3 scripts/smoke_test.py                         # fluxo completo com o ambiente no ar
```
