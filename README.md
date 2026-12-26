# GeoINFRA | GeoLogística CO₂

Plataforma de pesquisa, dados geoespaciais e desenvolvimento de métodos para modelagem logística multimodal de transporte de fluidos. O foco inicial é CO₂ com contaminantes, começando por cenários dutoviários.

## Metodologia

A metodologia vigente e a proveniência dos dados estão em
[docs/METHODOLOGY.md](docs/METHODOLOGY.md) (em inglês).

## Portal

- Site público planejado: <https://dougzso.github.io/GeoINFRA/>
- Código-fonte: <https://github.com/DougzSO/GeoINFRA>
- Gerador: Hugo Extended
- Publicação: GitHub Actions + GitHub Pages

## Estrutura do repositório

- `src/geoinfra/`: pacote Python.
- `tests/`: testes automatizados.
- `data/`: dados locais e amostras pequenas e documentadas.
- `docs/`: arquitetura, métodologia, fontes e decisões.
- `site/`: portal Hugo e catálogo público.
- `site/data/catalog/sources.yaml`: catálogo canônico de fontes geoespaciais.

## Ambiente Python

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
```

Para instalar as dependências geoespaciais opcionais:

```powershell
python -m pip install -e ".[dev,geo]"
```

## Dados brutos

Os dados brutos ficam fora do repositório, em `$env:GEOINFRA_DATA_ROOT\raw`.
Arquivos versionados continuam citando `data/raw/...`: é um nome lógico, resolvido
por `src/geoinfra/paths.py`.

```powershell
[Environment]::SetEnvironmentVariable('GEOINFRA_DATA_ROOT', 'D:\Douglas\GeoINFRA_data', 'User')
```

Abra um novo terminal depois de definir. Sem a variável, os testes que dependem dos
brutos são pulados e os scripts que os leem falham com o nome dela no erro.

## Portal local

```powershell
Set-Location site
hugo server --bind 127.0.0.1 --baseURL http://localhost:1313/
```

Abra <http://localhost:1313/>. Para gerar uma versão de produção local:

```powershell
hugo --gc --minify --baseURL https://dougzso.github.io/GeoINFRA/
```

## Publicação

O GitHub Pages deve estar configurado com **Source: GitHub Actions**. Cada push para `main` que altere `site/**` ou o workflow de publicação aciona o build e a implantação.

## Princípios

- Não modificar dados brutos originais.
- Documentar fonte, data, CRS, atributos, licença e limitações.
- Não confundir descoberta de uma camada com sua validação técnica.
- Não publicar custos, especificações ou rotas sem referências e premissas verificáveis.
- Não colocar grandes bases geográficas no GitHub Pages.

## Scenario drafts and domain foundations

A draft scenario can be created in the portal at `/cenarios/` and exported as JSON. The export is a structured draft only; it does not calculate physical feasibility, routes, CAPEX or OPEX.

Validate the YAML template locally with:

```powershell
python -m geoinfra.scenario_cli data/scenarios/templates/scenario-template.yaml
```

The generic graph utility in `src/geoinfra/network.py` runs Dijkstra over explicitly connected edges with non-negative, homogeneous weights. It is not a GIS topology builder or an engineering route validator. Parameter and cost templates are kept empty until research sources and assumptions are reviewed.

