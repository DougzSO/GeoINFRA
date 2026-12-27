# ADR-0041 — Tempo de transporte por rota

**Status:** ACCEPTED (27/12/2026). Aceito pelo responsável em 27/12/2026; a conferência visual será feita ao final.

## Contexto

As cadeias de rotas informam distância e custo, mas não o tempo de transporte. O plano v3 não tem etapa para isso.

## Proposta

- Caminhão, ferrovia e navio: tempo de ida = distância ÷ velocidade média + carga + descarga.
- Duto: tempo de residência = massa contida no duto ÷ vazão mássica (escoamento monofásico permanente). Não é atraso
  de entrega: o duto cheio entrega enquanto é alimentado. A interface deve dizer isso.
- Cadeia: soma dos trechos. Filas, estocagem intermediária, troca de modal, tempo de ciclo da frota e partida do duto
  ficam como "não incluído" (nunca zero).
- Nenhum parâmetro tem valor padrão até ter fonte, unidade, ano e classe no registro de parâmetros.

O cálculo está em `src/geoinfra/transit_time.py`, sem ligação com o motor de custos, o wheel do navegador ou o portal.

## Parâmetros a obter

| Parâmetro | Unidade | Situação |
|---|---|---|
| Velocidade média de caminhão tanque criogênico carregado | km/h | sem fonte |
| Velocidade comercial de trem de carga | km/h | sem fonte |
| Velocidade de serviço de navio de CO₂ | km/h | sem fonte |
| Tempo de carga e de descarga por modal | h | sem fonte |
| Densidade do CO₂ na condição de operação | kg/m³ | depende da especificação do CO₂ (SP2-P-002) |
| Diâmetro interno | m | o motor de duto escolhe diâmetro discreto; conferir nominal × interno |

## Decisões para o responsável

1. Aceitar as definições acima.
2. Aceitar valores de literatura estrangeira rotulados como `LITERATURA` ou `HIPÓTESE`, como nos custos.
3. Mostrar o tempo na tabela de resultados como informação, sem entrar na escolha da rota.

## Exibição no portal (26/12/2026)

A pedido do responsável, o tempo de viagem só de ida aparece no "Resumo das rotas" (visão dinâmica e origem-destino). Parâmetros e fontes: `data/assumptions/transport-time.json` (LITERATURA, estudos europeus; uso no Brasil é HIPÓTESE). Cálculo em `site/static/js/modelar-summary.js`: carga + distância / velocidade + porto + descarga; duto aparece como fluxo contínuo. O tempo não entra na escolha das rotas. Este ADR continua PROPOSTO.
