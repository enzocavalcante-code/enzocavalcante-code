# scripts

Geradores das imagens do perfil. O workflow `.github/workflows/profile-stats.yml`
roda `activity_graph.py` e `stats_cards.py` a cada 8 horas e publica o resultado no
branch `output`, sobrescrito a cada execução. O `main` não recebe commits automáticos.

Os botões (`badges.py`) são estáticos: rode à mão só se quiser mudá-los.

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
