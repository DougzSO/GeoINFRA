# Como contribuir

## Fluxo de trabalho

- Use a branch `main` apenas para versÃµes estÃ¡veis e publicÃ¡veis.
- Desenvolva alteraÃ§Ãµes em branches curtas, por exemplo `feat/catalog-validation` ou `docs/research-plan`.
- Prefira commits no padrÃ£o Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `build:`.
- Abra Pull Requests quando houver colaboraÃ§Ã£o com outros integrantes do projeto.

## PadrÃµes Python

- Compatibilidade mÃ­nima: Python 3.11.
- Use type hints em funÃ§Ãµes pÃºblicas.
- Mantenha mÃ³dulos pequenos, com responsabilidades explÃ­citas.
- Formate e verifique com Ruff.
- Inclua testes para comportamento novo ou alterado.
- NÃ£o inclua caminhos absolutos da mÃ¡quina local no cÃ³digo.

Antes de enviar alteraÃ§Ãµes:

```powershell
python -m ruff check .
python -m pytest
python -m geoinfra.cli --validate-catalog
```

## Dados geoespaciais

- Registre a URL original e a data de consulta.
- Preserve os dados de origem; nÃ£o sobrescreva arquivos brutos.
- Documente CRS, geometria, campos, unidades, licenÃ§a e limitaÃ§Ãµes.
- Use `data/samples/` somente para amostras pequenas e redistribuÃ­veis.
- NÃ£o publique credenciais, dados restritos ou arquivos sem autorizaÃ§Ã£o.

## Portal

- O cÃ³digo Hugo fica em `site/`.
- Teste localmente com `hugo server` dentro de `site/`.
- NÃ£o versione `site/public/`; o GitHub Actions gera essa pasta durante a publicaÃ§Ã£o.