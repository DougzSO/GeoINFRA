# ADR-0025 — Base de oferta como parâmetro e preset "critérios Petrobras"

Data: 15/12/2026. Situação: **ACCEPTED** (decisão do responsável do projeto, 15/12/2026).

## Decisão

1. A **base de oferta** é parâmetro. Padrão: **SP-1c**. Outras bases entram só quando
   confirmadas e rotuladas.
2. Preset **"critérios Petrobras"**: oferta mínima de **200 kt/a** por usina, até **100 km**
   da faixa.
3. **Registro de resultado:** com a base SP-1c a maior usina tem **194,2 kt/a** (cenário
   central); o preset seleciona **zero usinas**. Isso é **resultado a mostrar, não erro**:
   a interface exibe "0 usinas selecionadas" com a explicação.
4. Os valores de oferta por tronco do estudo externo (internos, não versionados) sugerem outra base (emissão bruta,
   etanol anidro e hidratado somados, ou cogeração). A base usada pela Petrobras segue
   **não confirmada**; consulta `NOT_SENT`.

## Consequências

O benchmark (M6) compara km de coleta, km de tronco e oferta por tronco e explica as
diferenças, sem forçar a base para coincidir.
