# Alertas IDAP - Espírito Santo

Projeto para monitorar alertas CAP do IDAP emitidos pela Defesa Civil Estadual do Espírito Santo e pela Defesa Civil Nacional quando `areaDesc` indicar `/ES`, publicando um painel estático no GitHub Pages.

## Fluxo

1. `scripts/idap_daily_maps.py` baixa o RSS/CAP, aplica a política compartilhada de emissor/área, atualiza o histórico em `.cache/historico_alertas.json`, gera o GeoJSON `site/data/alertas_idap.geojson` e o gráfico em `out/run_*`.
2. `scripts/build_dashboard.py` transforma o histórico em `site/dashboard_data.json`.
3. `site/index.html` renderiza o mapa interativo com Leaflet consumindo `site/data/alertas_idap.geojson`.
4. `site/dashboard.html` segue como dashboard operacional principal.

## Arquivos principais

- `scripts/idap_daily_maps.py`: coleta CAP, histórico, resumo, GeoJSON e gráfico.
- `scripts/build_dashboard.py`: dados agregados do dashboard.
- `site/index.html`: mapa dinâmico principal.
- `site/assets/js/mapa_dinamico.js`: lógica Leaflet do mapa dinâmico.
- `site/dashboard.html`: dashboard operacional principal.
- `site/data/geojs-es.json`: malha municipal do Espírito Santo.
- `site/data/alertas_idap.geojson`: polígonos CAP publicados para o frontend.

## Execução local

```powershell
poetry install
poetry run python -m scripts.idap_daily_maps
poetry run python -m scripts.build_dashboard
python -m http.server 8765 --directory site
```

## Registro automatico no Google Sheets

A integracao opcional registra uma linha por alerta elegivel do ES, com todos os
municipios em uma celula. Aceita o emissor estadual e o emissor nacional quando
`areaDesc` contiver `/ES`. Ela fica desativada ate configuracao e autorizacao.
Consulte [configuracao e recuperacao](docs/google-sheets-setup.md).

## Teste com RSS fake

O arquivo `resources/idap_rss_es_fake.xml` combina alertas reais do Espírito Santo no mesmo formato Atom/CAP usado pelo endpoint do IDAP. Para testar o mapa dinâmico sem depender de alertas ativos no RSS oficial:

```powershell
.\scripts\run_fake_idap_test.ps1
```

O teste gera:

- `out/test_fake/run_*/alertas_idap.geojson`
- `site/data/alertas_idap.geojson`
