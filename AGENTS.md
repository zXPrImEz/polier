# Polier

Claude-Code-Plugin: Bauplan (Grundriss), Bauaufsicht (Hooks, die gefährliche Befehle stoppen) und Abnahme (Stop-Hook prüft Kriterien).

## Befehle

```bash
python -m ruff check .                 # Lint
python -m ruff format --check .        # Format
python -m unittest discover -s tests   # Tests, inkl. aller Fallsammlungen
claude --plugin-dir .                  # Plugin in einer echten Sitzung ausprobieren
```

Alle drei Prüfungen müssen grün sein, bevor etwas nach `main` geht.

## Aufbau

- `hooks/bauaufsicht.py`: Einstieg des `PreToolUse`-Hooks (Bash und PowerShell), fragt alle Schranken, wählt das schwerste Urteil, schreibt das Bautagebuch, kennt `POLIER_MODUS`.
- `hooks/befehl.py`: zerlegt Befehle in `Teil`e und eingebetteten `Code`, auch aus `$(...)`, `bash -c`, Skripten und Heredocs.
- `hooks/schranke_*.py`: je `NAME`, `URTEIL` (`deny`/`ask`), `AUSWEG` und eine oder mehrere von `pruefe_teil(teil)`, `pruefe_code(code)`, `pruefe_alle(teile, kontext)`; Rückgabe ist ein Grund oder `None`.
- `hooks/abnahme_stop.py`: `Stop`-Hook. Führt `.polier/abnahme.yaml` aus, blockiert bei Rot (höchstens 3 Mal pro Sitzung), merkt sich den letzten grünen Stand in `.polier/abnahme_stand.json`, verlangt bei großen Änderungen einmal den Gutachter.
- `skills/grundriss/`: Interview-Skill mit den Vorlagen für `grundriss.md` und `abnahme.yaml`.
- `skills/skizze/`: klickbarer HTML-Ablauf aus dem Grundriss, Vorlage `vorlagen/skizze.html` (eine Datei, keine externen Ressourcen).
- `skills/statik/`: Planprüfung; `statik.py` prüft das Mechanische, den Rest der Skill.
- `skills/kolonne/`: Bauleitung; schneidet unabhängige Lose, startet je Los einen Subagenten mit `isolation: "worktree"`, mergt einzeln mit Abnahme.
- `agents/gutachter.md`: kalter Prüf-Subagent, liest nur Diff und Grundriss.
- `messung/`: `messe.py` misst die Aufgaben in `messung/aufgaben/` mit und ohne Plugin (kostet echte Tokens, nicht Teil der Tests); Ergebnisse in `messung/ergebnisse.md`.
- `.claude-plugin/marketplace.json`: Marktplatz-Eintrag; Version mit `plugin.json` und `pyproject.toml` gleich halten. Prüfen mit `claude plugin validate .`.

## Regeln

- Hooks: Python 3.9+, nur Standardbibliothek. Stdin als UTF-8-Bytes lesen, JSON-Ausgabe als ASCII (Windows-Konsolen nutzen sonst cp1252).
- Im Zweifel anhalten: unlesbare Eingaben enden mit Exit-Code 2, Schranken in `hooks.json` mit `"onFailure": "block"`.
- Pfade in `hooks.json` immer über `${CLAUDE_PLUGIN_ROOT}` und in der Exec-Form mit `args`.
- Jede Schranke hat eine Fallsammlung `tests/faelle_<schranke>.jsonl` mit mindestens 100 Fällen; jeder Fehlalarm und jede Lücke wird ein neuer Fall.
- Keine echten oder echt aussehenden Schlüssel ins Repo: Testschlüssel nur als Platzhalter wie `<<AWS>>`, die der Test zur Laufzeit baut.
- Sperrgründe sachlich formulieren und immer einen sicheren Ausweg nennen.
- Keine Texte, Skill-Namen oder Begriffe aus Code Guardian oder precoder.ai übernehmen.
