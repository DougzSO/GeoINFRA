# ADR-0024 — Faixas OSBRA e GASBOL como corredores alternativos

Data: 15/12/2026. Situação: **ACCEPTED** (decisão do responsável do projeto, 15/12/2026).

## Contexto

A Petrobras trata a faixa existente como vantagem; o contrato pede um método de sinergia.
O fator de paralelismo foi retirado no SP-1b por ser arbitrário.

## Decisão

1. Corredores ao longo das faixas **OSBRA** e **GASBOL** entram no grafo como **corredores
   alternativos explícitos**.
2. Parâmetro **"redução de custo por faixa compartilhada"**: padrão **0%**, origem
   **HIPÓTESE**, editável.
3. Alerta obrigatório junto a qualquer resultado que use o parâmetro: **"exige acordo com
   o operador; não é direito de passagem"**.
4. Corredor hipotético não é infraestrutura confirmada; proximidade geométrica não prova
   conexão.

## Consequências

Com o padrão 0%, o corredor de faixa compete em igualdade de custo; qualquer redução é
escolha do usuário e fica rotulada `USUÁRIO` (ADR-0023).
