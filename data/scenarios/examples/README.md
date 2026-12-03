# GeoINFRA — Cenários demonstrativos

Estes três arquivos são rascunhos (`status: draft`) para demonstrar o modelo de dados e os marcadores de origem/destino.

## Importante

- Não são cenários reais ou validados.
- Não definem vazão, composição, fase, pressão, temperatura, capacidade ou custos.
- `components` permanece vazio e `flow_rate.value` permanece `null` intencionalmente.
- Os `candidate_modes` indicam alternativas a investigar, não disponibilidade ou adequação técnica.
- As coordenadas são pontos de referência municipais/regionais aproximados, não instalações emissoras, terminais ou ativos específicos.
- Nenhuma rota foi calculada; as linhas de infraestrutura existentes no mapa não devem ser interpretadas como rotas de CO2.
- Não usar para dimensionamento, CAPEX/OPEX, licenciamento ou decisão de investimento.

## Arquivos

1. `DEMO-001-camacari-aratu.json` — referência regional Camaçari–Porto de Aratu.
2. `DEMO-002-paulinia-santos.json` — referência regional Paulínia–Santos.
3. `DEMO-003-triunfo-rio-grande.json` — referência regional Triunfo–Rio Grande.

## Validar no GeoINFRA

Na raiz do repositório, com o ambiente virtual ativo:

```powershell
python -m geoinfra.scenario_cli data/scenarios/examples/DEMO-001-camacari-aratu.json
python -m geoinfra.scenario_cli data/scenarios/examples/DEMO-002-paulinia-santos.json
python -m geoinfra.scenario_cli data/scenarios/examples/DEMO-003-triunfo-rio-grande.json
```

Esses comandos fazem validação estrutural, não avaliação técnica.

## Coordenadas e referências

As coordenadas municipais de referência foram derivadas de fontes geográficas públicas: Camaçari (ponto central municipal, fonte secundária que referencia GeoNames), Paulínia e Triunfo (mapas municipais do IBGE), Santos (documento municipal) e Rio Grande (mapa municipal do IBGE). O ponto aproximado do Porto de Aratu foi colocado dentro/na proximidade da área portuária descrita pela poligonal oficial; não é um terminal ou instalação individual.

Fontes para conferência:
- Camaçari: https://coordlab.app/pt-br/cidades/camacari/
- Paulínia: https://geoftp.ibge.gov.br/cartas_e_mapas/mapas_municipais/colecao_de_mapas_municipais/2020/SP/paulinia/3536505_MM.pdf
- Santos: https://www.santos.sp.gov.br/static/files_www/files/portal_files/hotsites/VerdeAzul/banco_de_dados_2021_planilha_pmva_-_municipio_de_santos.pdf
- Triunfo: https://geoftp.ibge.gov.br/cartas_e_mapas/mapas_municipais/colecao_de_mapas_municipais/2020/RS/triunfo/4322004_MM.pdf
- Rio Grande: https://geoftp.ibge.gov.br/cartas_e_mapas/mapas_municipais/colecao_de_mapas_municipais/2020/RS/rio_grande/4315602_MM.pdf
- Porto de Aratu: https://www.gov.br/transportes/pt-br/centrais-de-conteudo/decreto-s-n-de-03-06-2015-pdf/@@display-file/file

`origin.coordinates` e `destination.coordinates` são campos adicionais compatíveis com o comportamento do visualizador de cenários que procura `coordinates.latitude` e `coordinates.longitude`. O JSON Schema atual não exige coordenadas; este pacote as inclui para fins de exibição cartográfica.
