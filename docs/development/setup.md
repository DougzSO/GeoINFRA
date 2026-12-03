# Ambiente de desenvolvimento

## VerificaÃ§Ã£o inicial (PowerShell)

```powershell
git --version
py --version
hugo version
```

## Ambiente virtual e dependÃªncias

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Para habilitar bibliotecas geoespaciais opcionais:

```powershell
python -m pip install -e ".[dev,geo]"
```

## Comandos de verificaÃ§Ã£o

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

O resultado serÃ¡ gerado em `site/public/`, que Ã© ignorado pelo Git.