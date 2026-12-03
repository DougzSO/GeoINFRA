from __future__ import annotations
import json
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

phase5 = runpy.run_path('/mnt/data/advance_geoinfra_phase5_v4.py')
phase2 = runpy.run_path('/mnt/data/finalize_geoinfra_phase2.py')
root = Path(tempfile.mkdtemp(prefix='geoinfra-phase5-v3-fixture-'))

def put(rel: str, content: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')

# This models the user's partial v2 execution: builder files and the baseof
# update are already present, while map.js and later tasks remain untouched.
baseof = '''<!doctype html>
<html lang="pt-BR">
<head>
  {{ if or .Params.mapPage .Params.scenarioPage }}
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
  {{ end }}
</head>
<body>
  {{ partial "header.html" . }}
  {{ block "main" . }}{{ end }}
  {{ partial "footer.html" . }}
  <script src="{{ "js/catalog.js" | relURL }}" defer></script>
  {{ if .Params.mapPage }}
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <script src="{{ "js/map.js" | relURL }}?v=20261203-3" defer></script>
    <script src="{{ "js/scenario-map-layer.js" | relURL }}?v=20261203-1" defer></script>
  {{ end }}
  {{ if .Params.scenarioPage }}
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <script src="{{ "js/scenario-builder.js" | relURL }}?v=20261203-1" defer></script>
  {{ end }}
</body>
</html>'''
put('site/layouts/_default/baseof.html', baseof)
put('site/layouts/shortcodes/scenario-builder.html', phase5['SCENARIO_SHORTCODE'])
put('site/static/js/scenario-builder.js', phase5['SCENARIO_JS'])
put('site/static/js/scenario-map-layer.js', phase5['SCENARIO_MAP_LAYER_JS'])
put('site/content/cenarios/index.md', '''+++
title = "Construtor de cenários"
status = "FERRAMENTA DE RASCUNHO · SEM SIMULAÇÃO"
scenarioPage = true
+++
''')
put('site/static/js/map.js', phase2['MAP_JS'])
put('site/layouts/shortcodes/mapa.html', '    <div class="map-control-group map-planned-group">')
put('site/assets/css/pages.css', '.page {}\n')
schema = {
    '$schema':'https://json-schema.org/draft/2020-12/schema',
    'type':'object', 'properties':{
        'origin':{'type':'object','properties':{'label':{'type':'string'},'node_id':{'type':['string','null']}}},
        'destination':{'type':'object','properties':{'label':{'type':'string'},'node_id':{'type':['string','null']}}}
    }
}
put('schemas/scenario.schema.json', json.dumps(schema))
put('src/geoinfra/scenarios.py', '''import math\nfrom pathlib import Path\nimport yaml\n\ndef load_scenario(path: Path) -> dict:\n    try:\n        with path.open("r", encoding="utf-8-sig") as stream:\n            payload = yaml.safe_load(stream)\n    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:\n        raise ValueError(f"Could not read scenario YAML at {path}: {exc}") from exc\n    if not isinstance(payload, dict):\n        raise ValueError("Scenario YAML must contain a mapping at the top level.")\n    return payload\n\ndef validate_scenario(payload: dict) -> list[str]:\n    errors = []\n    for field in ("origin", "destination"):\n        endpoint = payload.get(field, {})\n        if not isinstance(endpoint, dict):\n            errors.append(f"{field} must be a mapping.")\n    evidence = payload.get("evidence", [])\n    return errors\n''')
put('.gitignore', '__pycache__/\n')
put('site/data/catalog/sources.yaml', 'sources: []\n')
put('schemas/run-result.schema.json', json.dumps({'type':'object'})) if False else None

installer = '/mnt/data/advance_geoinfra_phase5_v4.py'
for i in range(2):
    res = subprocess.run([sys.executable, installer], cwd=root, text=True, capture_output=True)
    print(f'--- RUN {i+1} ---\n{res.stdout}\n{res.stderr}')
    if res.returncode:
        raise SystemExit(res.returncode)

map_js = (root/'site/static/js/map.js').read_text(encoding='utf-8')
assert 'window.GeoInfraMap = map;' in map_js
assert 'geoinfra:map-ready' in map_js
assert map_js.count('window.GeoInfraMap = map;') == 1
base = (root/'site/layouts/_default/baseof.html').read_text(encoding='utf-8')
assert 'js/scenario-map-layer.js' in base
assert 'js/scenario-builder.js' in base
shortcode = (root/'site/layouts/shortcodes/mapa.html').read_text(encoding='utf-8')
assert 'layer-local-scenarios' in shortcode
for rel in ['src/geoinfra/runs.py','src/geoinfra/run_cli.py','tests/test_runs.py','tests/test_scenario_json_loading.py','tests/test_scenario_coordinates.py']:
    assert (root/rel).is_file(), rel
for rel in ['site/static/js/scenario-builder.js','site/static/js/scenario-map-layer.js','site/static/js/map.js']:
    chk=subprocess.run(['node','--check',str(root/rel)],text=True,capture_output=True)
    if chk.returncode:
        print(chk.stderr)
        raise SystemExit(chk.returncode)
for rel in ['schemas/scenario.schema.json','schemas/run-result.schema.json']:
    json.loads((root/rel).read_text(encoding='utf-8'))
print('PHASE 5 V3 FIXTURE TEST: PASS', root)
