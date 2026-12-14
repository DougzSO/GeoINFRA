# ADR-0009 — Fronteira e bases monetárias do TTEA

Data: 13/12/2026. Estado: ACCEPTED para o primeiro módulo TTEA (triagem).

## Contexto

O Lote 9 pede LCOT por modal com fontes rastreáveis. As fontes abertas que
puderam ser lidas têm moedas e anos diferentes, e uma delas não declara o
ano-base.

## Decisão

1. Fronteira: apenas transporte. Captura, armazenamento e injeção ficam fora.
   Compressão para duto não é calculada; a liquefação aparece só onde a fonte a
   separa ou inclui (ZEP).
2. **Regra monetária.** Cada resultado mantém a moeda e o ano-base originais da
   fonte. Comparações entre moedas diferentes ou anos diferentes ficam
   **desabilitadas** até que uma metodologia de harmonização seja implementada e
   validada. Não há conversão cambial nem correção de inflação.
3. O código só calcula ponto de equilíbrio entre curvas de mesma moeda e ano. Ano
   não declarado é registrado como `not_stated`; nesse caso a comparação só é
   aceita dentro da mesma publicação, tratada como uma única base. Os pontos
   publicados também precisam ter uma única fonte, unidade e ano.
4. Volumes e distâncias são uma grade hipotética. Emissões dos emissores do piloto
   não são tratadas como CO₂ capturável.
5. **Uso dos corredores em estimativas exploratórias** (revisto em 14/12/2026
   pelo [ADR-0011](ADR-0011-vmbe.md); substitui a exigência de revisão
   especializada). Um custo só pode ser atribuído a um corredor se houver, ao
   mesmo tempo:
   (a) registro VMBE com o hash vigente dos parâmetros da versão;
   (b) resultados de sensibilidade dessa versão, publicados junto do custo;
   (c) comprimento e vazão dentro do domínio das funções (duto terrestre:
   100–500 km e 1.000–20.000 t/d), sem extrapolação;
   (d) premissas suficientes e rastreáveis, inclusive volume de CO₂;
   (e) aprovação explícita pelo responsável do projeto.
   Corredor sem estabilidade é apresentado como alternativa exploratória, com o
   custo por faixa de alternativas, nunca como localização preferida.
   Situação em 14/12/2026: nenhum custo calculado; falta (d) para todos, e os
   pares de Aracruz (47–73 km) falham em (c).
6. Caminhão e trem usam tarifa linear por t·km, marcada como sem efeito de escala.
   Serve de referência, não de modelo de frota (critério 10 do roadmap).
7. Valor publicado que não esteja `checked` ou `approved` marca o resultado com
   `unverified_parameter` e não pode entrar em ponto de equilíbrio. Hipóteses
   próprias (`PIPE-FL`, `PIPE-FT`) seguem `to_research`: não são valores
   publicados, e resultados de duto que as usam não são conclusões sobre o Brasil.
8. Barcaça: **NÃO IMPLEMENTADA**, por ausência de fonte adequada. Nenhum
   parâmetro é estimado para preenchê-la.

## Consequências

`[DONE]` no Lote 9 significa que o escopo do primeiro módulo foi concluído, não
que todos os modais estão implementados nem que os resultados estão validados
para o Brasil.

Não há comparação entre duto (US$ 2005), navio (EUR 2009) e caminhão/trem (US$
sem ano). Para compará-los é preciso escolher e citar um índice de preços e uma
taxa de câmbio, ou obter fontes em base comum. Antes disso é preciso definir a
metodologia comum, com índices adequados à natureza de cada custo e um ano-base.

## Decisões ainda abertas (não aprovadas)

1. Índice de atualização por natureza de custo, câmbio e ano-base comum.
2. Fronteira de condicionamento: incluir compressão (duto) e liquefação (demais
   modais) ou excluir ambas.
3. Carga e descarga equivalentes para caminhão e ferrovia.
4. Taxa de desconto e vida útil de referência (CRF 0,15 ou 8% e 40 anos).
5. Fatores de localização e de terreno para o Brasil.
