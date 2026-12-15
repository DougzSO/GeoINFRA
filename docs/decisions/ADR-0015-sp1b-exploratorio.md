# ADR-0015 — Experimentos exploratórios do SP-1b

Atualização: o fator de paralelismo e a precificação da APA na referência foram
revistos pelo [ADR-0016](ADR-0016-rede-compartilhada-restricoes.md).

Data: 14/12/2026. Situação: aceito para experimentos; **não** aprova pesos.

## Decisão

O responsável pelo projeto autorizou os primeiros experimentos de conexão das
fontes à REPLAN, com estas regras:

1. Só entram no custo os critérios exploratórios: APA, áreas urbanas, massas
   d'água, declividade, travessias (drenagem, rodovia, ferrovia), referência
   OSBRA/GASBOL e domínio estadual.
2. Critérios sem decisão (SP01–SP03, SP05, SP07–SP10, SP18–SP20), alertas e
   lacunas ficam **fora do custo** e são relatados como exposição. SP27
   (paralelismo com rodovia e ferrovia) não é usado.
3. Drenagem em duas variantes independentes, IBGE e ANA.
4. Função de custo em km-equivalente, com o multiplicador de paralelismo
   aplicado só à distância (ver a
   [proposta revista](../research/pilot-sp-sp1b-weighting-proposal.md)).
5. Valores são faixas de sensibilidade. Nenhum corredor é preferido.
6. Posições de cavernas e sítios só aparecem como contagem agregada.

## Critérios de aceite não atendidos

Do [documento de aceite](../research/pilot-sp-sp1b-acceptance.md): terras
indígenas e quilombos não estão separados por situação legal (item 2); bloqueios
não são testados contra penalidades altas, pois não há bloqueio autorizado
(item 4); não há revisão jurídica especializada (item 10). Os resultados são,
por isso, **parciais** e não indicam viabilidade legal, ambiental ou de
engenharia.
