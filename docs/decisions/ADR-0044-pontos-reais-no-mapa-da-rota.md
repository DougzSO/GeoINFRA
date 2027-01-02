# ADR-0044 — Pontos reais no mapa da rota entre dois pontos

**Status:** ACCEPTED (02/01/2027), aceito pelo responsável.

## Contexto

Na aba "Rota entre dois pontos", o mapa mostra só o traçado de cada alternativa. O responsável pediu que, após o
Calcular, apareçam perto da origem, do destino e (se fizer sentido) ao longo do traçado os principais pontos reais
conhecidos, por exemplo uma unidade emissora de CO₂.

## Decisão proposta

- **Dados** (`scripts/build_od_context.py` → `site/static/data/od/context.json`, 300 KB, 3.076 pontos; manifesto em
  `data/od/context_manifest.json`): 1.521 unidades emissoras das camadas 2 a 6 do IPR/PUCRS (cópia local de 13/12/2026,
  nenhum download novo) e 1.556 terminais que o motor já usa (ANTAQ, terminais ferroviários do IPR, terminais de
  contêiner da Infra S.A.). O IPR permite uso não comercial com citação e o responsável autorizou o portal em
  13/12/2026.
- **Seleção** (`site/static/js/modelar-od-context.js`, função pura): pontos a até **10 km em linha reta** da origem ou do
  destino, ou a até **2 km do traçado** mostrado. Os dois valores são HIPÓTESE, editáveis na própria caixa, e não entram
  no cálculo de custo nem no `fingerprint` da execução.
- **Interface:** após o Calcular, círculos por grupo (indústria, biocombustíveis, energia, portos, terminais
  ferroviários), legenda com contagens, interruptores por grupo, popup com nome, tipo, município, distância em linha
  reta, fonte e avisos. Ao mover, apagar ou digitar uma ponta, os pontos somem até o próximo cálculo (pertencem ao
  cálculo anterior, e um popup engoliria o clique que posiciona a ponta seguinte).

## Regras que o desenho cumpre

- **Emissão bruta não é oferta capturável.** O popup e a caixa dizem isso. Nenhum valor de emissão é publicado: o IPR
  não declara ano-base nem método e muitos valores de CO₂ são zero (IPR-EMIS-001).
- **Proximidade não é conexão.** Vale só a distância em linha reta; a caixa e o popup avisam que estar perto não
  significa estar ligado à rota.
- **Sem derivados CPLA/DataGEO.** As 131 fontes de SP ficam fora, por licença.
- **Sem valor inventado:** o ponto mostra o que a fonte diz.

## Limites

- 66 instalações da ANTAQ têm coordenada fora do Brasil e não são desenhadas (contadas no manifesto).
- Cerca de 50 textos vêm da fonte com caractere de substituição (acentos perdidos no IPR e na ANTAQ); não foram
  corrigidos, para não adivinhar.
- Os pontos do IPR são de 2024 (publicação) e a data de referência de cada um não é declarada.
- As camadas 1375 (campos de petróleo) e de infraestrutura existente (gasodutos da EPE) não entraram nesta versão.

## Testes

`tests/js/od-context.test.cjs`, `tests/test_od_context.py` e `tests/smoke/test_od_smoke.py` (caixa, avisos,
interruptores, contagem e esconder ao mover).
