# Ambiente de desenvolvimento

## Verificação inicial (PowerShell)

```powershell
git --version
py --version
hugo version
```

## Ambiente virtual e dependências

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

O extra `dev` inclui o SciPy (`scipy>=1.13,<2`), usado apenas na conferência
independente do solver da SP-2.4 (`scripts/sp2_flows_scipy.py`, `tests/test_sp2_flows.py`).
Ele não é dependência de execução: `geoinfra.lp` não o importa.

Para habilitar bibliotecas geoespaciais opcionais:

```powershell
python -m pip install -e ".[dev,geo]"
```

## Comandos de verificação

```powershell
python -m geoinfra.cli --validate-catalog
python -m pytest
python -m ruff check .
```

## Servidor local Hugo

```powershell
Set-Location .\site
hugo server --bind 127.0.0.1 --baseURL http://localhost:1313/
```

## Build local do portal

Dentro de `site/`:

```powershell
hugo --gc --minify
```

O resultado será gerado em `site/public/`, que é ignorado pelo Git.