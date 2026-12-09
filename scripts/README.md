# scripts

Geradores das imagens do perfil. O workflow `.github/workflows/activity-graph.yml`
roda todos eles a cada 6 horas e a cada push, e grava o resultado em `assets/`.

| Script | Gera |
|---|---|
| `activity_graph.py` | `assets/activity-dark.svg` e `assets/activity-light.svg` |
| `stats_cards.py` | `assets/stats.svg`, `assets/langs.svg`, `assets/dashboard.svg` e `assets/status-bar.svg` |
| `dashboard.py` | `assets/dashboard.svg` (usado também pelo `stats_cards.py`) |
| `badges.py` | botões das redes sociais (`assets/badge-*.svg`) |

## Rodar localmente

Os scripts só usam a biblioteca padrão do Python. Os que buscam dados precisam de
um token do GitHub e do nome do usuário:

```bash
GH_USER=<usuario> GITHUB_TOKEN=$(gh auth token) python scripts/stats_cards.py
```

Para gravar em outra pasta em vez de `assets/`, defina `OUT_DIR`.
