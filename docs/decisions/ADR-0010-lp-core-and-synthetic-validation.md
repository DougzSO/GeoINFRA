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

## Decisão sobre o 10B (13/12/2026)

- Levantar as evidências antes de rodar o LP
  ([levantamento](../research/pilot-es-lote10b-evidencias.md)).
- Rede candidata (corredores hipotéticos) é aceita no 10B, sempre rotulada como
  tal; nunca é apresentada como infraestrutura existente.
- O 10B continua `[BLOCKED]`.

## Abordagem híbrida para o 10B (13/12/2026)

- O1 e O2 permanecem candidatas, sem oferta, até resolver a divergência.
- Cimenteiras do IPR entram como origens alternativas; só recebem oferta as que
  têm forno (hoje, João Santos). Moagens não recebem a faixa de captura.
- Captura baixa, central (ponto médio calculado) e alta; recebimento hipotético
  de 25, 50 e 100% da oferta; dutos de 8, 12 e 16 pol (PCOR, 2011).
- Sem custo e sem LP enquanto as entradas não forem aprovadas
  ([cenários](../research/pilot-es-lote10b-cenarios.md)).

### Entradas aprovadas e execução do LP (13/12/2026)

- A1–A5 aprovadas com condições ([cenários](../research/pilot-es-lote10b-cenarios.md)).
- LP **não executado** e `[BLOCKED]` para resultado de otimização: com uma fonte,
  um destino e um arco lógico não há decisão de alocação ou de rota.
- Segunda fonte: nenhuma incluída; Samarco Ubu depende de faixa de captura para
  pelotização ([investigação](../research/pilot-es-lote10b-segunda-fonte.md)).

### Encerramento da busca e estado do 10B (13/12/2026)

- 10B-0: `[DONE — EVIDÊNCIAS LEVANTADAS, COM LACUNAS]`.
- Segunda fonte: concluída sem fonte quantitativa adicional qualificada.
- 10B `[BLOCKED]`: não há segunda fonte com oferta capturável fundamentada nem
  decisão de alocação relevante. Reabre só com evidência nova.
- Valores são classificados por tipo (`emitter-emission-classes.csv`); valor de
  camada não é emissão observada.

## Decisões ainda abertas (não aprovadas)

1. Trocar a meta de igualdade por mínimo no 10B.
2. Quando adotar um solver geral (SciPy/HiGHS).
