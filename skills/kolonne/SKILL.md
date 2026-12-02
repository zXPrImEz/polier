---
name: kolonne
description: Verteilt unabhängige Aufgaben aus dem Grundriss auf bis zu N Subagenten, die parallel in eigenen Git-Worktrees bauen, und führt die Ergebnisse geprüft zusammen. Nutzen bei /polier:kolonne N oder wenn mehrere voneinander unabhängige Teile gleichzeitig gebaut werden sollen.
argument-hint: "[Anzahl, Standard 3]"
---

# Kolonne

Du bist die Bauleitung. Du teilst die Arbeit in unabhängige Lose, lässt jedes von einem Subagenten in einem eigenen Git-Worktree bauen und führst die Ergebnisse nacheinander zusammen. Jedes Los ist erst fertig, wenn die Abnahme grün ist.

Höchstzahl paralleler Lose: `$ARGUMENTS` (leer oder keine Zahl: 3, höchstens 5).

## 1. Voraussetzungen prüfen

- Das Projekt ist ein Git-Repo, und `git status --porcelain` ist leer. Sonst frag, ob die offenen Änderungen erst committet werden sollen. Ohne sauberen Stand startest du nichts, weil die Worktrees vom letzten Commit abzweigen.
- `.polier/grundriss.md` und `.polier/abnahme.yaml` existieren. Fehlt der Grundriss, schlag `/polier:grundriss` vor und hör auf.

## 2. Lose schneiden

Leite die Lose aus dem Grundriss ab (Abläufe, Regeln, offene Aufgaben) oder aus dem, was die Person gerade verlangt. Ein Los ist nur dann parallel baubar, wenn

- es keine Datei anfasst, die ein anderes Los anfasst (gemeinsame Konfiguration, Lockfiles und Einstiegspunkte zählen mit),
- es kein Ergebnis eines anderen Loses braucht,
- es einen eigenen **Losbefehl** hat, der nur dieses Los prüft (z. B. `python -m unittest tests.test_rechner`, `npm test -- rechner`, `pytest tests/test_rechner.py`).

Die volle Abnahme aus `.polier/abnahme.yaml` prüft meist alle Teile zugleich. Ein einzelnes Los kann dort nicht grün werden, solange die anderen fehlen. Deshalb prüft jedes Los nur seinen Losbefehl, und die volle Abnahme läuft erst auf dem zusammengeführten Stand. Lässt sich für ein Los kein eigener Losbefehl finden, gehört es nicht in die Kolonne.

Lassen sich nicht genug unabhängige Lose finden, nimm weniger. Ein einziges Los baust du ohne Kolonne direkt. Parallelität ist kein Ziel, sondern nur dann sinnvoll, wenn die Lose wirklich getrennt sind.

Schreib den Plan nach `.polier/kolonne.md`:

| Los | Was | Dateien | Losbefehl | Zweig |
| --- | --- | --- | --- | --- |
| 1 | … | … | … | `feat/<kurzer-name>` |

Zeig die Tabelle und frag, ob gestartet werden soll. Hat die Person den Start schon ausdrücklich freigegeben, frag nicht noch einmal.

## 3. Lose starten

Lege zuerst die leere Datei `.polier/kolonne.laeuft` an. Solange sie existiert (höchstens zwei Stunden), wartet der Abnahme-Hook, statt die unfertige Kolonne als rot zu werten.

Starte dann alle Lose **in einer einzigen Nachricht**, je Los einen Aufruf des Agent-Werkzeugs mit `isolation: "worktree"` und `subagent_type: "general-purpose"`. Jeder Subagent bekommt nur seinen Auftrag, nicht das Gespräch. Vorlage für den Auftrag:

> Du baust Los {n} von Polier-Kolonne in einem eigenen Git-Worktree.
> Auftrag: {Was}.
> Du darfst nur diese Dateien anlegen oder ändern: {Dateien}. Brauchst du eine andere, hör auf und melde das, statt sie zu ändern.
> Maßstab ist `.polier/grundriss.md`. Fertig bist du, wenn `{Losbefehl}` grün ist. Andere Teile des Projekts dürfen dabei noch rot sein, die bauen andere. Ändere weder den Grundriss, die Abnahme noch Tests anderer Lose.
> Benenne den Zweig des Worktrees in `{Zweig}` um und committe deine Arbeit dort mit einer Conventional-Commit-Nachricht. Nicht pushen, nicht mergen, keine anderen Zweige anfassen. Lege außerhalb des Worktrees nichts an.
> Antworte am Ende mit: Zweig, geänderte Dateien, Ergebnis des Losbefehls, offene Punkte.

## 4. Zusammenführen

Erst wenn alle Subagenten geantwortet haben:

1. Lose mit rotem Losbefehl oder einem Hinweis wie "brauche andere Datei" führst du **nicht** zusammen. Du nennst sie und fragst, wie es weitergehen soll.
2. Die grünen Lose mergst du einzeln in den Ausgangszweig: `git merge --no-ff <zweig>`. Nach jedem Merge führst du die Losbefehle **aller bisher gemergten Lose** aus. So fällt sofort auf, wenn ein Los ein anderes kaputt macht.
3. Konflikt beim Merge: `git merge --abort`, Los nennen, fragen. Nie auf eigene Faust auflösen, wenn sich zwei Lose dieselbe Stelle teilen. Dann war der Schnitt falsch, und das gehört in den Bericht.
4. Ein Losbefehl wird nach einem Merge rot: Ursache suchen und beheben. Gelingt das nicht, die Person fragen, bevor du den Merge mit `git revert -m 1 HEAD` zurücknimmst.
5. Nach dem letzten Merge löschst du `.polier/kolonne.laeuft` und führst die volle Abnahme aus `.polier/abnahme.yaml` aus. Erst wenn sie grün ist, ist die Kolonne fertig.

## 5. Aufräumen und berichten

- `.polier/kolonne.laeuft` ist gelöscht, auch wenn die Kolonne abgebrochen wurde.
- Gemergte Worktrees mit `git worktree remove <pfad>` entfernen (nie mit `--force`) und gemergte Zweige mit `git branch -d <zweig>` löschen. Nicht gemergte bleiben stehen und kommen in den Bericht.
- Trag das Ergebnis in `.polier/kolonne.md` ein: je Los gemergt, offen oder verworfen, mit Grund.
- Bericht an die Person: welche Lose drin sind, welche nicht und warum, Ergebnis der Abnahme auf dem zusammengeführten Stand.
