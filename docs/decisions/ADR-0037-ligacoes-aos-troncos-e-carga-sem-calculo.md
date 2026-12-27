# ADR-0037 — Ligações aos troncos pela seleção "Troncos" e carga sem cálculo

Data: 16/12/2026. Situação: **ACCEPTED** (pedido do responsável em 16/12/2026; a verificação visual
no navegador é do responsável). Ajusta o [ADR-0033](ADR-0033-camadas-de-contexto-na-visao-dinamica.md)
(camadas de contexto) e o [ADR-0036](ADR-0036-es-na-visao-dinamica.md) (a página abria com b, c, d e e
já calculadas).

Aceito pelo responsável em 27/12/2026; a conferência visual será feita ao final.

## Decisão

1. **A camada "Ligações esquemáticas em reta até o duto" (`ctx_ties`) sai do contrato e da lista de
   camadas.** Os traçados de OSBRA e GASBOL continuam como camada de contexto própria
   (`ctx_corridors`), independente da seleção.
2. **As ligações vêm só da seleção "Troncos" dos critérios** (bloco `portal.trunk_links`, esquema
   `trunkLinks`): nenhum tronco marcado, nenhuma ligação; um tronco, as usinas desenhadas cheias
   (com estimativa, dentro dos critérios, não excluídas pelo cálculo mostrado) ligam-se a ele; os
   dois, cada usina liga-se uma vez ao tronco marcado mais próximo em linha reta, de modo que os dois
   aparecem. Sai o teto de 25 ligações (`highlight_top` continua só para os rótulos) e sai o recurso
   "sem tronco marcado, usar todos". A ligação é um segmento reto até o ponto mapeado mais próximo
   do tronco (SP-1b): não é traçado, ramal nem conexão, e nenhuma conectividade é inferida dela.
3. **Carga sem cálculo, em todos os pilotos.** As configurações a a e começam desmarcadas;
   a página mostra "Marque uma ou mais configurações e clique em Calcular."; Calcular fica
   desabilitado sem configuração marcada; "Restaurar padrão" volta a esse estado sem calcular. O
   motor só é chamado por clique em Calcular.

## Consequências

- Os testes que dependiam do resultado da carga marcam as configurações e clicam em Calcular.
- `ties.json` continua como arquivo de pontos finais (planta -> tronco -> [lon, lat]); só mudou quem
  o lê.
- "Ou aos dois se o critério pedir" (pedido original) não foi implementado: não há critério que o
  peça hoje. Fica registrado como extensão possível, sem inventar regra.
