# ADR-0033 — Camadas de contexto na visão dinâmica

Data: 15/12/2026. Situação: **ACCEPTED** (pedido do responsável do projeto, 15/12/2026).

## Decisão

1. Chave opcional `portal.context_layers` no contrato do piloto (`schemas/pilot.schema.json`,
   `data/pilots/<id>/pilot.yaml`). Cada camada declara `id` (prefixo `ctx_`), `type`, `file`,
   `style`, `label`, `legend`, `visible`, `popup_fields`, `draw_order` e `attribution`. Os
   arquivos são relativos a `site/static/data/modelar/`. O motor não lê a chave.
2. O SP declara as camadas que a visão `inventory` desenhava (commit 7ce2da0): limite do estado,
   usinas (raio 3 + √oferta/3, como no inventário), ligações esquemáticas, OSBRA e GASBOL, anéis
   de 100, 200 e 300 km da REPLAN, refinarias e terminais, UCs do CNUC (desligada), marcador da
   REPLAN e rótulos dos troncos. O inventário não destaca municípios; nenhuma camada municipal
   foi criada. O ES não declara a chave e fica como estava.
3. `site/static/js/modelar-context.js` desenha as camadas só a partir do contrato (sem nome de
   piloto). Ficam abaixo das alternativas (painel próprio, z-index 420, renderizador SVG, para que
   a camada de baixo continue clicável), com controle liga/desliga e uma legenda única.
4. Usina fora dos critérios de seleção, sem estimativa (classe D) ou excluída pelo cálculo
   (`decision: excluded` em toda alternativa mostrada que traz o nó) fica **esmaecida**, nunca
   some. A ligação usina→nó vem de `plant-nodes.json`, gerado por `scripts/build_plant_nodes.py`
   a partir de `nodes.csv` (junção de identificadores; sem geometria nem conectividade).
5. Ligações e rótulos permanentes seguem as 25 maiores usinas não esmaecidas do cenário de oferta
   escolhido (critério de exibição, não de seleção). Com o preset Petrobras (zero usinas no
   cenário central, ADR-0032) não há ligações nem rótulos: é o resultado, não um erro.

## Limites

Linhas retas continuam esquemáticas: não são traçado, ramal nem conexão. OSBRA e GASBOL são
referência geográfica; não se presume faixa disponível nem reuso para CO₂ (ADR-0024). Oferta por
usina é cenário classe C, não medição nem fluxo. Nenhum resultado do motor foi alterado.
