# ADR-0008 — Classificação por motivos e proteção de registros sensíveis

- Data: 13/12/2026
- Estado: aceito (Lote 8D); publicação autorizada em 13/12/2026
- Revê: [ADR-0007](ADR-0007-restriction-groups-and-modelar.md) na
  classificação e na apresentação. A superfície de custo não muda.

## Contexto

A [auditoria da Etapa 1](../research/pilot-es-etapa1-auditoria.md) mostrou que o
rótulo único `RESTRICTED` escondia motivos de natureza diferente, que o raio de
5 km era aplicado sem modal definido e que o portal publicava posições de sítios
arqueológicos e cavernas.

## Decisão

1. **Rótulos:** “Sem conflito identificado nesta triagem”, “Requer avaliação
   específica”, “Incompatível com critério de exclusão” e “Dados insuficientes”.
   Implementados em `geoinfra.screening.assess`; `classify` (8C) permanece.
2. **Motivos por natureza:** exclusão documentada; manifestação ou consulta;
   condicionante ambiental ou territorial; interferência operacional ou técnica.
   Penalização espacial e informação insuficiente são mostradas à parte e não
   classificam.
3. **5 km:** não classifica. Só será avaliado com modal e situação territorial
   previstos na Lei 15.190/2025.
4. **APP:** interseção com o CAR é condicionante, sempre descrita como geometria
   declarada com validação não confirmada.
5. **RPPN:** fica separada da proteção integral; continua evitada no traçado.
6. **Sítios e cavernas:** nenhuma geometria, atributo individual, contagem por
   corredor ou por trecho de duto é publicada. Contagens por trecho curto ou por
   corredor, combinadas, permitiriam estimar posições.

## Consequências

- Os traçados 8D são os mesmos da 8C. Os resultados 8B e 8C ficam preservados,
  com hashes em
  [v8D/manifest.json](../../data/networks/pilot_es_hypothetical/v8D/manifest.json).
- A camada pública 8C com os registros saiu de `site/static/` para
  `data/interim/pilot_es/portal_8C/` (fora do Git), com o mesmo SHA-256. A cópia
  anterior continua no histórico do Git (commit `329917c`).
- Risco residual: o roteamento evita as células com registros. Um desvio não
  identifica a causa, mas não há garantia formal de não inferência.
- Os critérios por corredor não revelam interferência com patrimônio. Hoje
  nenhum traçado intercepta registro; se algum passar a interceptar, a consulta
  ao IPHAN deve ser tratada internamente.

## Nota de revisão (14/12/2026)

A proteção de posições vale também para geometrias derivadas das quais um ponto
possa ser recuperado, como áreas de raio fixo. A situação do histórico está em
avaliação pelo responsável.
