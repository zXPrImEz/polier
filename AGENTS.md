# Polier

Claude-Code-Plugin: Bauplan (Grundriss), Bauaufsicht (Hooks, die gefährliche Befehle stoppen) und Abnahme (Stop-Hook prüft Kriterien).

## Befehle

```bash
python -m ruff check .                 # Lint
python -m ruff format --check .        # Format
python -m unittest discover -s tests   # Tests
claude --plugin-dir .                  # Plugin in einer echten Sitzung ausprobieren
```

Alle drei Prüfungen müssen grün sein, bevor etwas nach `main` geht.

## Regeln

- Hooks: Python 3.9+, nur Standardbibliothek. Stdin als UTF-8-Bytes lesen, JSON-Ausgabe als ASCII (Windows-Konsolen nutzen sonst cp1252).
- Im Zweifel anhalten: unlesbare Eingaben enden mit Exit-Code 2, Schranken in `hooks.json` mit `"onFailure": "block"`.
- Pfade in `hooks.json` immer über `${CLAUDE_PLUGIN_ROOT}` und in der Exec-Form mit `args`.
- Jede Schranke hat eine Fallsammlung `tests/faelle_<schranke>.jsonl`; jeder Fehlalarm und jede Lücke wird ein neuer Fall.
- Sperrgründe sachlich formulieren und immer einen sicheren Ausweg nennen.
- Keine Texte, Skill-Namen oder Begriffe aus Code Guardian oder precoder.ai übernehmen.
