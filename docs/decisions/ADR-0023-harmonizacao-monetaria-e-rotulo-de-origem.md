# ADR-0023 — Harmonização monetária e rótulo de origem dos parâmetros

Data: 15/12/2026. Situação: **ACCEPTED** (decisão do responsável do projeto, 15/12/2026; regra do selo corrigida no mesmo dia).
**Revisa a regra de comparação do [ADR-0009](ADR-0009-ttea-basis-and-boundary.md)**, que
não permitia comparar moedas ou anos diferentes. As demais partes do ADR-0009 continuam.

## Decisão

1. **Comparação entre bases monetárias** é permitida após conversão por **deflator** (índice
   e série com fonte) e **câmbio** declarados, ambos **editáveis**. O valor na **base
   original** fica sempre visível ao lado do valor convertido.
2. **Fator de localização Brasil = 1,0**, origem **HIPÓTESE**, editável. Não é custo
   brasileiro validado.
3. **Origem de cada parâmetro**: `LITERATURA`, `HIPÓTESE`, `USUÁRIO` ou `OBSERVADO`.
   - Quando o usuário altera um valor e clica em Calcular, aquele parâmetro passa a `USUÁRIO`.
   - O resultado lista as origens dos parâmetros que entraram nele.
   - **Regra do selo** (corrigida em 15/12/2026): o selo `[LITERATURA]` aparece se pelo
     menos um parâmetro de LITERATURA entrou no resultado; o selo `[HIPÓTESE]` aparece se
     pelo menos uma HIPÓTESE entrou. Os dois selos podem coexistir. Os selos só saem quando
     todos os parâmetros usados são `USUÁRIO` ou `OBSERVADO`.
4. Parâmetro ausente aparece como "não incluído", nunca como zero.

## Consequências

- Passa a existir coluna de custo comparável, sempre com a base original ao lado.
- A série de deflator e o câmbio (média anual) precisam de fonte registrada antes do M2.

## Referências

ADR-0009 deste repositório. Plano metodológico v3, seção 6.1.
