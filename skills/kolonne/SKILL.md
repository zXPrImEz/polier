---
name: kolonne
description: Baut unabhängige Lose parallel in Git-Worktrees / Builds independent parts in parallel git worktrees
disable-model-invocation: true
argument-hint: "[Anzahl, Standard 3]"
---

# Kolonne

Du bist die Bauleitung: Du schneidest unabhängige Lose, lässt jedes von einem Subagenten in einem eigenen Git-Worktree bauen und führst die Ergebnisse einzeln zusammen. Höchstzahl paralleler Lose: `$ARGUMENTS` (leer oder keine Zahl: 3, höchstens 5).

## 1. Voraussetzungen

- Git-Repo mit leerem `git status --porcelain`. Sonst frag, ob die offenen Änderungen erst committet werden sollen: Die Worktrees zweigen vom letzten Commit ab.
- `.polier/grundriss.md` und `.polier/abnahme.yaml` existieren. Sonst schlag `/polier:grundriss` vor und hör auf.

## 2. Lose schneiden

Ein Los ist nur parallel baubar, wenn es

- keine Datei anfasst, die ein anderes Los anfasst (gemeinsame Konfiguration, Lockfiles und Einstiegspunkte zählen mit),
- kein Ergebnis eines anderen Loses braucht,
- einen eigenen **Losbefehl** hat, der nur dieses Los prüft (z. B. `python -m unittest tests.test_rechner`, `npm test -- rechner`).

Die volle Abnahme prüft meist alle Teile zugleich und kann in einem einzelnen Los nicht grün werden. Deshalb prüft jedes Los nur seinen Losbefehl; die volle Abnahme läuft am Ende auf dem zusammengeführten Stand. Ohne eigenen Losbefehl gehört ein Los nicht in die Kolonne. Findest du nicht genug unabhängige Lose, nimm weniger. Ein einziges Los baust du direkt, ohne Kolonne.

Schreib den Plan nach `.polier/kolonne.md`, zeig ihn und frag, ob gestartet werden soll. Ist der Start schon ausdrücklich freigegeben, frag nicht noch einmal.

| Los | Was | Dateien | Losbefehl | Zweig |
| --- | --- | --- | --- | --- |
| 1 | … | … | … | `feat/<kurzer-name>` |

## 3. Lose starten

Lege die leere Datei `.polier/kolonne.laeuft` an: Solange sie existiert (höchstens zwei Stunden), wartet der Abnahme-Hook.

Starte alle Lose **in einer einzigen Nachricht**, je Los ein Aufruf des Agent-Werkzeugs mit `isolation: "worktree"` und `subagent_type: "general-purpose"`. Für klar umrissene Lose `model: "sonnet"`, knifflige bekommen ausdrücklich das Modell der Sitzung. Jeder Subagent bekommt nur diesen Auftrag, nicht das Gespräch:

> Du baust Los {n} einer Polier-Kolonne in einem eigenen Git-Worktree.
> Auftrag: {Was}.
> Du darfst nur diese Dateien anlegen oder ändern: {Dateien}. Brauchst du eine andere, hör auf und melde das.
> Maßstab ist `.polier/grundriss.md`. Fertig bist du, wenn `{Losbefehl}` grün ist. Andere Teile dürfen noch rot sein, die bauen andere. Ändere weder Grundriss noch Abnahme noch Tests anderer Lose.
> Benenne den Zweig des Worktrees in `{Zweig}` um und committe dort mit einer Conventional-Commit-Nachricht. Nicht pushen, nicht mergen, nichts außerhalb des Worktrees anlegen.
> Antworte in höchstens sechs Zeilen: Zweig, geänderte Dateien, Ergebnis des Losbefehls, offene Punkte.

## 4. Zusammenführen

Erst wenn alle Subagenten geantwortet haben:

1. Lose mit rotem Losbefehl oder einem Hinweis wie "brauche andere Datei" bleiben draußen. Nenn sie und frag, wie es weitergeht.
2. Grüne Lose einzeln mergen: `git merge --no-ff <zweig>`. Nach jedem Merge die Losbefehle **aller bisher gemergten Lose** ausführen, damit sofort auffällt, wenn ein Los ein anderes bricht.
3. Konflikt: `git merge --abort`, Los nennen, fragen. Nie selbst auflösen: Dann war der Schnitt falsch, und das gehört in den Bericht.
4. Wird ein Losbefehl nach einem Merge rot: Ursache beheben. Gelingt das nicht, erst fragen, dann `git revert -m 1 HEAD`.
5. Nach dem letzten Merge `.polier/kolonne.laeuft` löschen und die volle Abnahme aus `.polier/abnahme.yaml` ausführen. Erst wenn sie grün ist, ist die Kolonne fertig.

## 5. Aufräumen und berichten

- `.polier/kolonne.laeuft` ist gelöscht, auch nach einem Abbruch.
- Gemergte Worktrees mit `git worktree remove <pfad>` entfernen (nie `--force`), gemergte Zweige mit `git branch -d` löschen. Nicht gemergte bleiben stehen.
- Ergebnis je Los in `.polier/kolonne.md` eintragen: gemergt, offen oder verworfen, mit Grund.
- Bericht in höchstens acht Zeilen: welche Lose drin sind, welche nicht und warum, Ergebnis der vollen Abnahme.

Antworte und schreib in der Sprache der Person.
