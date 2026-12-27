# ADR-0042: áreas restritas na superfície de custo do cálculo entre dois pontos

Status: ACEITO (27/12/2026)

## Contexto

A superfície nacional (ADR-0039) só encarecia APA, área urbanizada, água e declividade. O traçado de duto podia
atravessar terras indígenas, territórios quilombolas e outras unidades de conservação sem custo adicional.

## Decisões para o responsável

O responsável pediu em 27/12/2026 que o duto desvie dessas áreas, mantendo o método atual, e que o traçado possa
aproveitar duto, ferrovia ou rodovia já existentes que as atravessem.

1. Áreas: terras indígenas e territórios quilombolas (IBGE, Censo 2022) e unidades do CNUC de todas as categorias
   exceto APA, que continua com o peso atual.
2. Penalidade `w_restricted` = 30, **HIPÓTESE**: é o valor já testado para terra indígena e quilombo nos pilotos.
   Penalidade, não bloqueio, para que origem ou destino dentro de uma área continue tendo resultado.
3. A célula de 1 km conta como restrita quando metade ou mais está dentro das áreas.
4. Sem penalidade onde a célula já é cruzada por duto, ferrovia ou rodovia da BC250.

## Consequências e limites

- Vale só para o traçado de duto entre dois pontos. Caminhão, trem e navio usam a rede existente, como antes.
- Áreas menores que meia célula não são vistas.
- O desvio não é análise legal: estar fora das áreas não torna o traçado autorizado.
- Os pilotos de SP e ES não mudam.
