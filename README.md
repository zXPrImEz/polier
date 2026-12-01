# Polier

Polier ist ein Plugin für [Claude Code](https://code.claude.com/docs/en/plugins). Ein Polier ist auf der Baustelle der Vorarbeiter: Er kennt den Plan, passt beim Bauen auf und nimmt die Arbeit ab. Genau das soll Polier für Claude Code tun.

**Stand: Version 0.1, Phase 0.** Fertig ist die erste Schranke der Bauaufsicht. Grundriss, Abnahme und die übrigen Schranken folgen, siehe [Fahrplan](#fahrplan).

## Was schon geht: Schranke „Löschen“

Ein `PreToolUse`-Hook liest jeden Bash-Befehl, bevor Claude ihn ausführt, und verweigert zerstörerische Befehle mit Begründung und sicherem Ausweg:

| Gestoppt | Durchgelassen |
| --- | --- |
| `rm -rf build`, `rm -r`, `rm --recursive` | `rm datei.txt` |
| `bash -c "rm -rf …"`, `echo $(rm -rf .)` | `grep "rm -rf" README.md` |
| `find … -delete`, `find … -exec rm` | `echo "git reset --hard"` |
| `git reset --hard`, `git clean -f`, `git push --force`, `git branch -D` | `git status && git diff` |

Kaputte Hook-Eingaben halten an, statt durchzuwinken. Jede Sperre landet in `.polier/bautagebuch.jsonl` im Projekt.

**Grenzen:** Polier ist eine Leitplanke, kein Tresor. Befehle in Skriptdateien (`./aufraeumen.sh`), Inline-Code (`python -c …`) und verschleierte Befehle erkennt diese Fassung noch nicht.

## Voraussetzungen

- Claude Code ab v2.1.295 (wegen `onFailure: "block"`)
- Python 3.9 oder neuer, aufrufbar als `python3`. Nur Standardbibliothek, keine Pakete.

## Installation zum Ausprobieren

```bash
git clone https://github.com/zXPrImEz/polier.git
claude --plugin-dir ./polier
```

In der Sitzung zeigt `/hooks` den Polier-Hook unter `PreToolUse`.

## Entwicklung

```bash
python -m pip install ruff            # Linter und Formatter, nur für die Entwicklung
python -m ruff check .
python -m ruff format --check .
python -m unittest discover -s tests
```

Neue Testfälle kommen als Zeile in `tests/faelle_loeschen.jsonl`: Befehl und erwartetes Urteil (`deny` oder `allow`). Jeder Fehlalarm und jede gefundene Lücke wird ein neuer Fall.

## Fahrplan

| Phase | Inhalt | Wochen |
| --- | --- | --- |
| 0 · Fundament | Repo, Plugin-Gerüst, Schranke Löschen | 1 |
| 1 · Bauaufsicht | Schranken Geheimnisse, Deploy, Migration; Lücken schließen; Schattenlauf | 2–4 |
| 2 · Grundriss und Abnahme | Interview-Skill, `grundriss.md`, `abnahme.yaml`, Stop-Hook, Gutachter | 5–8 |
| 3 · Skizze, Statik, v1.0 | Klickbarer HTML-Ablauf, Planprüfung, Messwerte, Release | 9–12 |
| 4 · Bauleitung (optional) | Parallele Aufgaben in Git-Worktrees, Codex | ab 13 |

## Lizenz

[Apache-2.0](LICENSE)
