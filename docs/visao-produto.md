# Visão do Produto

- Domínio: D4 — Eventos acadêmicos
- Tema de aprofundamento: T4 — Docker Compose multi-serviço

## Problema
Organizar inscrições, pagamentos e emissão de certificados para eventos acadêmicos é manual, sujeito a erros e falta rastreabilidade entre subsistemas.

## Público-alvo
- Coordenadores de eventos
- Participantes (estudantes, convidados)
- Equipe administrativa e financeira

## Transação que atravessa contextos
Transação principal: "Inscrição do participante"
1. Pedido de inscrição (formulário, validação de dados)
2. Pagamento (gateway, confirmação)
3. Emissão de certificado (após presença/validação)

Essa transação atravessa os contextos de inscrição, pagamento e certificação — requisito central que guia a arquitetura (SAGA ou orquestração/compensação).

## Escopo desta entrega
- Documentação da visão e ADR inicial.
- Pipeline de CI simples para demonstrar integração contínua.
