# LP de transporte (Lote 10A)

Estado: `[DONE]` — núcleo implementado e validado em redes sintéticas (Lote 10A).

Núcleo matemático validado **somente em rede sintética**. Os dados de
`data/lp/synthetic/` são hipóteses de teste (`to_research`), sem relação com o
Espírito Santo, com ativos reais ou com qualquer modal.

## Formulação

```
min   Σ c_a x_a
s.a.  saída(n) − entrada(n) = s_n − d_n     em cada nó n
      0 ≤ x_a ≤ u_a                          capacidade do arco
      0 ≤ s_n ≤ oferta_n                     fontes
      0 ≤ d_n ≤ recebimento_n                sumidouros
      Σ d_n = meta                           meta de entrega
```

`x` e a meta usam `flow_unit`; `c` usa `cost_unit`; o custo total é o produto das
duas. Na rede de teste: t/a, UM/t (moeda sintética) e UM/a.

## Solver

`src/geoinfra/lp.py`, sem dependência nova. Com um único produto, o LP é um fluxo
de custo mínimo, resolvido de forma exata por caminhos mínimos sucessivos. Não lê
arquivos nem conhece a interface.

- `solve`: solução ótima ou inviável com o motivo (`insufficient_supply`,
  `insufficient_receiving`, `insufficient_network_capacity`), o máximo entregável
  e o corte mínimo que limita a entrega. Inviável não tem custo nem fluxos.
- `violations`: confere balanços, limites, meta e custo pelas equações.
- `is_cost_optimal`: exige solução viável (`violations` vazio) e ausência de ciclo
  de custo negativo na rede residual.
- `capacity_value`: economia por unidade extra de capacidade, resolvendo de novo.

Garantia: com custos não negativos, caminhos mínimos sucessivos dão o custo
mínimo para a quantidade entregue, dentro das tolerâncias: 1e-6 absoluto no fluxo
e 1e-12 relativo ao maior custo unitário nos caminhos.

Validação: exemplo calculado à mão e 150 redes aleatórias pequenas (uma fonte e um
sumidouro; 68 ótimas e 82 inviáveis) comparadas com busca exaustiva, mais 150
redes com duas fontes e dois sumidouros. A suíte cobre também custos nulos e
ciclos de custo zero, ótimos múltiplos, limites de fluxo e custos grandes (até
7e8), que antes faziam `solve` não terminar.

Quando há mais de uma causa de inviabilidade, `reason` segue a precedência oferta,
recebimento, rede. O limite efetivo está em `max_deliverable` e `binding`.

## Resultados sintéticos

| Caso | Situação | Meta (t/a) | Máximo (t/a) | Custo (UM/a) |
|---|---|---:|---:|---:|
| `base` | ótimo | 1.200.000 | 1.600.000 | 6.900.000 |
| `network_shortfall` | capacidade da rede insuficiente | 1.500.000 | 1.200.000 | — |
| `supply_shortfall` | oferta insuficiente | 1.700.000 | 1.600.000 | — |
| `receiving_shortfall` | recebimento insuficiente | 1.500.000 | 1.300.000 | — |
| `disconnected` | sem caminho | 1.200.000 | 0 | — |

No caso sem caminho o corte mínimo é vazio (`binding = []`): nenhum limite
impede a entrega, simplesmente não há arco até os sumidouros.

```powershell
.\.venv\Scripts\python.exe scripts\run_lp_synthetic.py
```

## Limitações

- Um só produto, um período, rede e capacidades fixas; sem perdas, custos fixos,
  decisões inteiras, modal, pressão ou composição (MILP e física são outros lotes).
- Restrições que não sejam de rede (orçamento, emissões) exigirão um solver LP
  geral; a dependência será avaliada então.
- Havendo ótimos múltiplos, devolve um deles, sempre o mesmo para a mesma entrada.
- O valor de capacidade depende do incremento usado e pode ser zero quando outro
  limite ativo impede o ganho; não é o preço-sombra de um solver LP.
- Tolerância numérica de 1e-6 na unidade de fluxo, adequada a fluxos até a ordem
  de 1e9; escalas muito maiores exigem revisão.

## Condições para o Lote 10B (piloto ES)

Pendente até existirem, com fonte: conexões documentadas (ou rede candidata
aprovada por decisão registrada), oferta de CO₂ capturável com ano-base,
capacidades de arcos e de recebimento, e custos em base monetária comum. Os
corredores 8B/8C/8D não são infraestrutura existente nem têm modal.
