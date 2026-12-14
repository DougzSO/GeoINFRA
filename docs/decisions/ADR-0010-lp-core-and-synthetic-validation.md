# ADR-0010 — Núcleo do LP e validação sintética

Data: 13/12/2026. Estado: ACCEPTED para o Lote 10A.

## Decisão

1. Dividir o Lote 10 em 10A (método, rede sintética) e 10B (piloto ES, pendente).
2. Resolver o LP de um produto como fluxo de custo mínimo em Python, sem
   dependência nova.
3. O executor do 10A recusa dados não declarados como `synthetic_test`.
4. Escopo: LP determinístico de uma commodity e um período, em rede fixa com
   fluxos contínuos. Sem decisões inteiras, custos fixos ou aplicação multimodal
   real. A meta de entrega é uma igualdade.
5. A tolerância de custo é relativa ao maior custo unitário (1e-12); a de fluxo é
   absoluta (1e-6). A tolerância absoluta anterior de custo fazia `solve` não
   terminar com custos da ordem de 1e8.

`[DONE]` no Lote 10A não inclui a aplicação do LP ao Espírito Santo (10B,
`[BLOCKED]`).

## Alternativa

SciPy/HiGHS: solver geral, com preços-sombra, e base para o MILP. Não está
instalado. Reavaliar quando o modelo tiver restrições que não sejam de rede.

## Decisões ainda abertas (não aprovadas)

1. Aceitar rede candidata no 10B, ou exigir conexões documentadas.
2. Trocar a meta de igualdade por mínimo no 10B.
3. Quando adotar um solver geral (SciPy/HiGHS).
