# Auditoria estrutural de GeoJSON

O módulo `geoinfra.geojson_qc` oferece uma triagem estrutural independente de GeoPandas/Shapely.

Exemplo para a amostra EPE:

```powershell
python -m geoinfra.geojson_qc data/samples/_local/epe_transmission_pipelines_sample.geojson --report data/samples/_local/epe_transmission_pipelines_sample.audit.json
```

A rotina verifica o tipo FeatureCollection, estrutura de features/propriedades, geometrias LineString/MultiLineString esperadas, coordenadas dentro dos limites de longitude/latitude EPSG:4326, IDs duplicados e atributos essenciais configurados. O relatório é local e deve permanecer em `_local/`.

**Limitações:** não verifica topologia, conectividade de rede, validade geodésica detalhada, integridade de infraestrutura, aptidão para CO2, licença ou semântica de engenharia. Um resultado `passed` significa somente que os controles estruturais definidos passaram.
