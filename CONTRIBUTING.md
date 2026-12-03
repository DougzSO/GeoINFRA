# Como contribuir

## Fluxo de trabalho

- Use a branch `main` apenas para versões estáveis e publicáveis.
- Desenvolva alterações em branches curtas, por exemplo `feat/catalog-validation` ou `docs/research-plan`.
- Prefira commits no padrão Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `build:`.
- Abra Pull Requests quando houver colaboração com outros integrantes do projeto.

## Padrões Python

- Compatibilidade mínima: Python 3.11.
- Use type hints em funções públicas.
- Mantenha módulos pequenos, com responsabilidades explícitas.
- Formate e verifique com Ruff.
- Inclua testes para comportamento novo ou alterado.
- Não inclua caminhos absolutos da máquina local no código.

Antes de enviar alterações:

```powershell
python -m ruff check .
python -m pytest
python -m geoinfra.cli --validate-catalog
```

## Dados geoespaciais

- Registre a URL original e a data de consulta.
- Preserve os dados de origem; não sobrescreva arquivos brutos.
- Documente CRS, geometria, campos, unidades, licença e limitações.
- Use `data/samples/` somente para amostras pequenas e redistribuíveis.
- Não publique credenciais, dados restritos ou arquivos sem autorização.

## Portal

- O código Hugo fica em `site/`.
- Teste localmente com `hugo server` dentro de `site/`.
- Não versione `site/public/`; o GitHub Actions gera essa pasta durante a publicação.