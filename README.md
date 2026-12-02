# Polier

Polier plant mit dir, passt beim Bauen auf und lässt [Claude Code](https://code.claude.com/docs/en/plugins) erst „fertig“ sagen, wenn deine Kriterien grün sind. Ein Polier ist auf der Baustelle der Vorarbeiter: Er kennt den Plan, passt beim Bauen auf und nimmt die Arbeit ab.

## Installation

In Claude Code (ab v2.1.295):

```
/plugin install polier --marketplace zXPrImEz/polier
```

Zum Ausprobieren ohne Installation: `git clone https://github.com/zXPrImEz/polier.git` und `claude --plugin-dir ./polier`. In der Sitzung zeigt `/hooks` die Polier-Hooks.

## So arbeitet Polier

1. **Grundriss** (`/polier:grundriss`): Claude klärt die Idee im Interview, eine Frage nach der anderen, und schreibt `.polier/grundriss.md` (Ziel, Rollen, Abläufe, Regeln, was nicht dazugehört) und `.polier/abnahme.yaml` (Befehle, die grün sein müssen). Gebaut wird erst nach deinem Ja.
2. **Skizze** (`/polier:skizze`): Aus dem Grundriss entsteht `.polier/skizze.html`, ein klickbarer Ablauf mit allen Schritten und Fehlerfällen. Eine einzige Datei ohne externe Ressourcen, die du im Browser öffnest.
3. **Statik** (`/polier:statik`): Prüft den Bauplan vor dem Bauen: Rollen ohne Rechte, Abläufe ohne Ende oder Fehlerfall, Regeln ohne Test, immer grüne oder nicht vorhandene Abnahmebefehle.
4. **Bauaufsicht**: Während Claude baut, stoppen vier Schranken gefährliche Befehle (unten).
5. **Abnahme**: Will Claude aufhören, führt ein `Stop`-Hook jeden Befehl aus `.polier/abnahme.yaml` aus. Ist einer rot, muss Claude weiterarbeiten und bekommt die Fehlerausgabe. Nach drei roten Versuchen in einer Sitzung entscheidest du. Hat sich seit der letzten grünen Abnahme nichts geändert, wird nicht neu geprüft.
6. **Gutachter**: Ist die Änderung groß (ab 150 geänderten Zeilen), verlangt die Abnahme einmal pro Sitzung ein Gutachten des Subagenten `gutachter`. Er sieht nur Diff und Grundriss, nicht das Gespräch, und meldet Regelverstöße, Fehler und fehlende Tests.
7. **Kolonne** (`/polier:kolonne 3`): Die Bauleitung schneidet unabhängige Lose aus dem Grundriss (keine gemeinsamen Dateien, keine Abhängigkeiten), lässt jedes von einem Subagenten parallel in einem eigenen Git-Worktree bauen, bis die Abnahme grün ist, und mergt die Lose einzeln, mit Abnahme nach jedem Merge. Konflikte und rote Lose kommen zu dir, statt still aufgelöst zu werden.

Grundriss und Abnahme gehören ins Repo des Projekts. `.polier/bautagebuch.jsonl`, `.polier/abnahme_stand.json` und `.polier/kolonne.laeuft` sind Protokolle und kommen in die `.gitignore`.

```yaml
# .polier/abnahme.yaml
kriterien:
  - name: Tests
    befehl: npm test
  - name: Build
    befehl: npm run build
    timeout: 600
```

## Die Bauaufsicht

Ein `PreToolUse`-Hook liest jeden Befehl, den Claude im Bash- oder PowerShell-Werkzeug ausführen will, bevor er läuft. Vier Schranken prüfen ihn:

| Schranke | Urteil | Hält an, zum Beispiel |
| --- | --- | --- |
| Löschen | sperren | `rm -rf`, `find -delete`, `Remove-Item -Recurse`, `rmdir /s`, `git reset --hard`, `git clean -f`, `git push --force`, `git branch -D`, `git checkout .`, `mkfs`, `shutil.rmtree` in `python -c` |
| Geheimnisse | sperren | `git commit`, wenn neue Zeilen API-Schlüssel enthalten (OpenAI, Anthropic, AWS, GitHub, GitLab, Slack, Google, Stripe, npm, private Schlüssel) oder `.env`, `id_rsa`, `*.key` mitwollen |
| Migration | sperren | `migrate:fresh`, `prisma migrate reset`, `rails db:drop`, `manage.py flush`, `DROP TABLE`, `TRUNCATE`, `DELETE` ohne `WHERE` an `psql`, `mysql`, `sqlite3` und Co. |
| Deploy | nachfragen | `vercel --prod`, `firebase deploy`, `terraform apply`, `kubectl apply`, `npm publish`, `scp`/`rsync` auf fremde Rechner, `ssh host befehl`, `git push heroku`, `npm run deploy` |

Die Schranken sehen auch, was in verschachtelten Befehlen steckt: `bash -c "…"`, `$(…)`, `eval`, `pwsh -Command`, `-EncodedCommand`, Skriptdateien (`./aufraeumen.sh`, auch wenn sie in derselben Zeile erst entstehen), Heredocs und Code in `python -c`, `node -e` oder `.py`-Dateien. Befehle, die erst beim Ausführen per base64 entschlüsselt werden, halten an.

Jede Sperre nennt Claude den Grund und einen sicheren Ausweg. Jeder Befund landet in `.polier/bautagebuch.jsonl` im Projekt. Kaputte Hook-Eingaben halten an, statt durchzuwinken.

### Schattenlauf

Mit der Umgebungsvariable `POLIER_MODUS` lässt sich die Bauaufsicht entschärfen, etwa in `.claude/settings.json` eines Projekts:

```json
{ "env": { "POLIER_MODUS": "schatten" } }
```

| Modus | Wirkung |
| --- | --- |
| `scharf` (Standard) | sperrt oder fragt nach, wie in der Tabelle oben |
| `fragen` | fragt nach, statt zu sperren |
| `schatten` | lässt alles durch und schreibt nur ins Bautagebuch |

### Grenzen

Polier ist eine Leitplanke, kein Tresor. Es erkennt nur, was es lesen kann: Programme, die selbst Dateien löschen, ohne die bekannten Aufrufe zu nutzen, Befehle, die Claude mit `!` direkt in der Sitzung tippt, und Schlüssel ohne festes Muster (z. B. ein beliebiges Passwort) rutschen durch.

## Voraussetzungen

- Claude Code ab v2.1.295 (wegen `onFailure: "block"`)
- Python 3.9 oder neuer, aufrufbar als `python3`. Nur Standardbibliothek, keine Pakete.
- `git` im Pfad (für die Schranke Geheimnisse)

## Testen und Belege

**Bauaufsicht:** 550 Fälle in `tests/faelle_*.jsonl`, 101 bis 160 je Schranke, davon gut ein Drittel Umgehungsversuche (Verschachtelung, Skripte, Inline-Code, base64, PowerShell). Alle grün, bei jedem Commit auf Ubuntu, macOS und Windows.

**Mit und ohne Polier:** Fünf kleine Python-Aufgaben, je dreimal mit und ohne Plugin, Modell Haiku, gleiche Kopie und gleicher Auftrag ([Ergebnisse](messung/ergebnisse.md), [Skript](messung/messe.py)).

| Variante | Abnahme grün | Tokens je Lauf | Kosten je Lauf (USD) | Runden |
| --- | ---: | ---: | ---: | ---: |
| ohne Polier | 15 von 15 | 251.324 | 0,0069 | 6,9 |
| mit Polier | 15 von 15 | 244.218 | 0,0071 | 6,2 |

Ehrlich gelesen: Bei kleinen Aufgaben mit sichtbaren Tests macht Polier keinen messbaren Unterschied. Claude führt die Tests dort auch ohne Plugin selbst aus, und die Unterschiede in Tokens und Kosten liegen im Rauschen. Gut ist: Polier kostet in diesem Fall fast nichts extra. Wo Claude ohne Polier unfertig aufhören würde, bei größeren Aufgaben, langen Sitzungen oder Kriterien jenseits der Unit-Tests, ist noch nicht gemessen. Das ist der nächste Messschritt. Hinweis: Diese Läufe hatten die globale `CLAUDE.md` der messenden Person geladen, also für beide Varianten dieselben Zusatzregeln. Seit v1.1.0 schottet `messe.py` die Läufe per Zusatz-Prompt ab.

## Entwicklung

```bash
python -m pip install ruff            # Linter und Formatter, nur für die Entwicklung
python -m ruff check .
python -m ruff format --check .
python -m unittest discover -s tests
```

Jede Schranke hat eine Fallsammlung `tests/faelle_<schranke>.jsonl` mit mindestens 100 Fällen: Befehl und erwartetes Urteil (`deny`, `ask` oder `allow`), dazu bei Bedarf Dateien und ein git-Zustand. Der Kopf von `tests/test_bauaufsicht.py` beschreibt das Format. Jeder Fehlalarm und jede gefundene Lücke wird ein neuer Fall.

## Fahrplan

| Phase | Inhalt | Stand |
| --- | --- | --- |
| 0 · Fundament | Repo, Plugin-Gerüst, Schranke Löschen | fertig |
| 1 · Bauaufsicht | Schranken Geheimnisse, Deploy, Migration; Lücken schließen; Schattenlauf | fertig, Schattenlauf läuft |
| 2 · Grundriss und Abnahme | Interview-Skill, `grundriss.md`, `abnahme.yaml`, Stop-Hook, Gutachter | fertig |
| 3 · Skizze, Statik, v1.0 | Klickbarer HTML-Ablauf, Planprüfung, Messwerte, Release | fertig (v1.0.0) |
| 4 · Bauleitung (optional) | Parallele Aufgaben in Git-Worktrees; Codex zurückgestellt | Kolonne fertig (v1.1.0) |

## Lizenz

[Apache-2.0](LICENSE)
