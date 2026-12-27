# Resultados da origem-destino livre: três pares de exemplo

> Gerado por `scripts/build_od_examples.py`. Não editar à mão: rode o script de novo.
> Triagem exploratória; não são rotas aprovadas, viabilidade nem engenharia.

Data de geração: 2026-12-27
Commit do código: c404c4d (com alterações locais)

## Entradas comuns

- Vazão: 1.000 kt/ano, **valor ilustrativo deste documento**; a página não tem vazão padrão.
- Moeda e ano-base: USD de 2024; variante de oferta: central.
- Liquefação do caminhão e do trecho não-duto: incluída (ADR-0038).
- Superfície de custo nacional de 1 km, preset W1 (HIPÓTESE); sem cobrança por travessia; o duto desvia de áreas restritas (ADR-0042).
- Caminhão: grafo rodoviário IBGE BC250. Ferrovia: malha IBGE BC250 (a malha ANTT não é roteável). Navio: distância na rede marítima de 5 km, sem calado nem rota real.
- Terminal ou porto "próximo" é filtro em linha reta, não prova de conexão nem de manuseio de CO₂.
- Parâmetros HIPÓTESE editáveis na página: margem da janela, distância máxima a terminal ou porto e acesso máximo (valores abaixo, por par).

Coordenadas em EPSG:4674 (lon, lat), as que a página registrou ao clicar no mapa.

## par-1: dentro de SP

Origem -47,15057; -22,75849 · destino -49,38080; -20,81778 · distância em linha reta 315,6 km · margem 100 km · terminal ou porto a até 100 km · acesso até 50 km.

| Alt. | Combinação | Total (km) | Duto | Caminhão | Ferrovia | Navio | CAPEX anualizado | OPEX | Custo anual | LCOT | Selos | Fora do domínio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OD-1 | Duto | 334,3 | 334,3 | 0,0 | 0,0 | 0,0 | 32.461.159 | 5.410.193 | 37.871.353 | 37,87 | LITERATURA+HIPÓTESE | não |
| OD-2 | Caminhão + ferrovia + caminhão | 418,6 | 0,0 | 12,3 | 406,3 | 0,0 | 0 | 45.313.776 | 45.313.776 | 45,31 | LITERATURA+HIPÓTESE | não |
| OD-3 | Caminhão | 334,6 | 0,0 | 334,6 | 0,0 | 0,0 | 0 | 55.426.886 | 55.426.886 | 55,43 | LITERATURA+HIPÓTESE | não |

Valores anuais em USD de 2024; LCOT em USD/t. Custo parcial: no caminhão e na ferrovia faltam condicionamento, carga e descarga em hub e terminais; no duto faltam compressão e condicionamento; o LCOT não inclui captura.

Combinações que não existem neste par:

- Caminhão + navio + caminhão: nenhum porto marítimo a menos de 100 km da origem
- Caminhão + navio + caminhão: nenhum porto marítimo a menos de 100 km do destino
- Duto + navio + caminhão: nenhum porto marítimo a menos de 100 km da origem

Notas das alternativas:

- terminal a menos da distância máxima em linha reta é filtro, não prova de ligação nem de manuseio de CO₂
- traçado de triagem em grade de 1 km; não é rota de engenharia; sem cobrança por travessia

## par-2: SP-ES

Origem -47,15057; -22,75849 · destino -40,33905; -20,31891 · distância em linha reta 754,8 km · margem 100 km · terminal ou porto a até 100 km · acesso até 50 km.

| Alt. | Combinação | Total (km) | Duto | Caminhão | Ferrovia | Navio | CAPEX anualizado | OPEX | Custo anual | LCOT | Selos | Fora do domínio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OD-1 | Caminhão + ferrovia + caminhão | 1.208,9 | 0,0 | 12,5 | 1.196,4 | 0,0 | 0 | 89.831.683 | 89.831.683 | 89,83 | LITERATURA+HIPÓTESE | não |
| OD-2 | Duto | 826,0 | 826,0 | 0,0 | 0,0 | 0,0 | 90.218.507 | 15.036.418 | 105.254.925 | 105,25 | LITERATURA+HIPÓTESE | não |
| OD-3 | Caminhão | 950,9 | 0,0 | 950,9 | 0,0 | 0,0 | 0 | 142.965.086 | 142.965.086 | 142,97 | LITERATURA+HIPÓTESE | não |

Valores anuais em USD de 2024; LCOT em USD/t. Custo parcial: no caminhão e na ferrovia faltam condicionamento, carga e descarga em hub e terminais; no duto faltam compressão e condicionamento; o LCOT não inclui captura.

Combinações que não existem neste par:

- Caminhão + navio + caminhão: nenhum porto marítimo a menos de 100 km da origem
- Duto + navio + caminhão: nenhum porto marítimo a menos de 100 km da origem

Notas das alternativas:

- terminal a menos da distância máxima em linha reta é filtro, não prova de ligação nem de manuseio de CO₂
- traçado de triagem em grade de 1 km; não é rota de engenharia; sem cobrança por travessia

## par-3: litoral-interior

Origem -46,29913; -23,95869 · destino -47,93060; -15,77908 · distância em linha reta 925,4 km · margem 100 km · terminal ou porto a até 100 km · acesso até 50 km.

| Alt. | Combinação | Total (km) | Duto | Caminhão | Ferrovia | Navio | CAPEX anualizado | OPEX | Custo anual | LCOT | Selos | Fora do domínio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OD-1 | Caminhão + ferrovia + caminhão | 1.242,6 | 0,0 | 7,0 | 1.235,7 | 0,0 | 0 | 91.256.736 | 91.256.736 | 91,26 | LITERATURA+HIPÓTESE | não |
| OD-2 | Duto | 1.002,7 | 1.002,7 | 0,0 | 0,0 | 0,0 | 112.310.804 | 18.718.467 | 131.029.271 | 131,03 | LITERATURA+HIPÓTESE | não |
| OD-3 | Caminhão | 1.069,8 | 0,0 | 1.069,8 | 0,0 | 0,0 | 0 | 159.858.328 | 159.858.328 | 159,86 | LITERATURA+HIPÓTESE | não |

Valores anuais em USD de 2024; LCOT em USD/t. Custo parcial: no caminhão e na ferrovia faltam condicionamento, carga e descarga em hub e terminais; no duto faltam compressão e condicionamento; o LCOT não inclui captura.

Combinações que não existem neste par:

- Caminhão + navio + caminhão: nenhum porto marítimo a menos de 100 km do destino
- Duto + navio + caminhão: nenhum porto marítimo a menos de 100 km do destino com acesso rodoviário

Notas das alternativas:

- terminal a menos da distância máxima em linha reta é filtro, não prova de ligação nem de manuseio de CO₂
- traçado de triagem em grade de 1 km; não é rota de engenharia; sem cobrança por travessia

## Como ler

- Cada linha é a alternativa de menor LCOT da sua combinação; o motor de custos é o mesmo do Python.
- Comparar LCOT entre combinações só vale dentro de um mesmo par e com o mesmo escopo de custo; o escopo difere entre os modais.
- O custo do navio vem de uma tabela europeia (ZEP, 2011), sem calibração para o Brasil.
- Os tempos de cálculo no navegador variam por máquina e não entram neste documento.

<!-- volatile -->
