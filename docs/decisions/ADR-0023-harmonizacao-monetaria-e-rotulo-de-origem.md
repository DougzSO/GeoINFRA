# ADR-0023 — Harmonização monetária e rótulo de origem dos parâmetros

Data: 15/12/2026. Situação: **ACCEPTED** (decisão do responsável do projeto, 15/12/2026).
**Revisa a regra de comparação do [ADR-0009](ADR-0009-ttea-basis-and-boundary.md)**, que
não permitia comparar moedas ou anos diferentes. As demais partes do ADR-0009 continuam.

## Decisão

1. **Comparação entre bases monetárias** é permitida após conversão por **deflator** (índice
   e série com fonte) e **câmbio** declarados, ambos **editáveis**. O valor na **base
   original** fica sempre visível ao lado do valor convertido.
2. **Fator de localização Brasil = 1,0**, origem **HIPÓTESE**, editável. Não é custo
   brasileiro validado.
3. **Origem de cada parâmetro**: `LITERATURA`, `HIPÓTESE` ou `USUÁRIO`.
   - Quando o usuário altera um valor e clica em Calcular, aquele parâmetro passa a `USUÁRIO`.
   - O rótulo de cada resultado lista as origens que entraram nele.
   - O selo `[LITERATURA]` sai do resultado quando algum parâmetro de hipótese ou de
     usuário entrou no cálculo. (Texto de decisão: "sai quando nenhum parâmetro de
     literatura ou hipótese entrou"; ver nota abaixo.)
4. Parâmetro ausente aparece como "não incluído", nunca como zero.

## Nota para revisão do responsável

O item 3 da orientação diz que o selo `[LITERATURA]` sai "quando nenhum parâmetro de
literatura ou hipótese entrou". Lida literalmente, a frase tira o selo de um resultado que
não tem literatura nem hipótese, isto é, só valores do usuário, o que é coerente; mas não
diz o que ocorre com resultados mistos. Adotei a regra conservadora acima (selo só quando
**todos** os parâmetros são de literatura) até confirmação.

## Consequências

- Passa a existir coluna de custo comparável, sempre com a base original ao lado.
- A série de deflator e o câmbio (média anual) precisam de fonte registrada antes do M2.

## Referências

ADR-0009 deste repositório. Plano metodológico v3, seção 6.1.
