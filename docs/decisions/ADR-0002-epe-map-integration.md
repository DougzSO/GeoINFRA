# ADR-0002 — Integração cartográfica inicial da camada EPE

- **Status:** Aceita para protótipo exploratório
- **Data:** 2026-12-03
- **Contexto:** o GeoINFRA precisa exibir infraestrutura geográfica e permitir inspeção visual sem copiar automaticamente bases de terceiros para o repositório.

## Decisão

Utilizar Leaflet no navegador e consultar a camada ArcGIS REST da EPE (WEBMAP, camada 55) para a primeira demonstração de gasodutos. Quando disponível, consumir GeoJSON para estilos por categoria e pop-ups; manter alternativa de renderização do próprio MapServer para cenários em que a política CORS impeça leitura direta da resposta no navegador.

## Consequências

- A aplicação pode mostrar geometrias e atributos sem hospedar uma cópia pública da camada.
- O funcionamento depende da disponibilidade e política do serviço da EPE.
- Atributos exibidos são dados publicados pelo serviço; não equivalem a dados de engenharia suficientes para dimensionamento ou requalificação para CO₂.
- A amostra de 25 feições coletada localmente permanece fora do Git até que licença e termos de redistribuição sejam avaliados.
- A ficha técnica deve registrar endpoint, camada, CRS, data da consulta, campos, limites e limitações.

## Alternativas não escolhidas nesta etapa

- Hospedar um espelho completo da base da EPE: adiado até verificar licença, atualização, armazenamento e responsabilidade pela sincronização.
- Construir backend proxy: adiado; só considerar se CORS, autenticação, limites ou estabilidade justificarem.
- Ingerir diretamente em PostGIS: adiado até definir o escopo de análise e atualização.

## Condições para reavaliar

Reavaliar se houver falhas persistentes de disponibilidade, limites incompatíveis com o uso, necessidade de histórico/versionamento, processamento geográfico no servidor ou restrições de acesso no navegador.
