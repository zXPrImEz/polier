---
name: skizze
description: Baut aus .polier/grundriss.md einen klickbaren Ablauf als eine einzige HTML-Datei (.polier/skizze.html), damit man die Idee ausprobieren kann, bevor Code entsteht. Nutzen nach einem Grundriss oder bei /polier:skizze.
---

# Skizze

Du machst aus dem Grundriss einen klickbaren Ablauf. Die Person soll ihre Idee im Browser durchklicken und Lücken sehen, bevor gebaut wird. Die Skizze ist kein Design und kein Code fürs Produkt, nur ein Bild der Abläufe.

## Ablauf

1. Lies `.polier/grundriss.md`. Fehlt er, schlag zuerst `/polier:grundriss` vor und hör auf.
2. Nimm `vorlagen/skizze.html` aus diesem Skill-Ordner als Gerüst. Behalte Stil und Skript, ersetze die Platzhalter in `{…}` und die Beispielbildschirme.
3. Für jeden Ablauf aus dem Grundriss:
   - eine Überschrift in der Navigation und je Schritt einen Bildschirm (`<section class="bildschirm">`) mit Ablauf, Schrittnummer und Rolle oben
   - für jeden Fehlerfall einen eigenen Bildschirm
   - Knöpfe mit `data-ziel="<id>"`, die zum nächsten Schritt oder zum Fehlerfall führen, beschriftet mit dem Verb der Handlung ("Konto anlegen", nicht "Weiter")
   - Wo eine Regel aus dem Grundriss greift, eine Zeile `<p class="regel">`
4. Inhalte: echte Felder und Beispieldaten passend zum Projekt. Namen immer neutral (Max Mustermann, Monika Mustermann). Kein Lorem ipsum.
5. Die Datei bleibt eigenständig: keine externen Schriften, Skripte, Bilder oder CDNs. Jedes Feld hat ein `<label>`, jeder Knopf ist ein `<button>`.
6. Speichere als `.polier/skizze.html` und sag der Person, wie sie die Datei öffnet (Doppelklick oder Pfad im Browser).
7. Frag am Ende: Fehlt ein Schritt, ein Fehlerfall oder eine Rolle? Was die Person nennt, kommt zuerst in den Grundriss, dann in die Skizze.

## Regeln

- Nur zeigen, was im Grundriss steht. Fällt dir beim Skizzieren eine Lücke auf, nenn sie als Frage, statt sie still zu füllen.
- Ein Ablauf ohne Ende oder ein Fehlerfall ohne Ausweg ist ein Befund, den du nennst.
