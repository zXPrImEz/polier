"""Polier-Schranke "Deploy": fragt nach, bevor etwas auf fremde Rechner oder in Produktion geht."""

import os
import re

from befehl import basis, git_unterbefehl, ohne_runner
from sprache import t as _t

NAME = "Deploy"
NAME_EN = "Deploy"
URTEIL = "ask"
AUSWEG = _t(
    "Nur nach ausdrücklicher Freigabe durch den Nutzer ausführen; "
    "zum Testen eine Vorschau- oder Staging-Umgebung nutzen.",
    "Run only after the user has explicitly approved it; use a preview or staging environment for testing.",
)

ALIASE = {"netlify-cli": "netlify", "firebase-tools": "firebase"}
PROD_REMOTES = {"heroku", "dokku", "production", "prod", "live"}
SSH_MIT_WERT = set("BbcDEeFIiJLlmOoPpQRSWw")
SCRIPT_RUNNER = {"npm", "pnpm", "yarn", "bun"}
ZIEL_RUNNER = {"make", "just", "task", "mage"}
HEIKLE_NAMEN = re.compile(r"deploy|release|publish", re.I)

# Programm -> Unterbefehle, die veröffentlichen oder Produktion ändern
UNTERBEFEHLE = {
    "firebase": {"deploy"},
    "fly": {"deploy"},
    "flyctl": {"deploy"},
    "wrangler": {"deploy", "publish"},
    "railway": {"up", "deploy"},
    "serverless": {"deploy"},
    "sls": {"deploy"},
    "cdk": {"deploy", "destroy"},
    "terraform": {"apply", "destroy"},
    "tofu": {"apply", "destroy"},
    "pulumi": {"up", "destroy"},
    "kubectl": {"apply", "delete", "replace", "rollout", "scale", "patch", "edit", "create", "set"},
    "helm": {"install", "upgrade", "uninstall", "rollback", "delete"},
    "eb": {"deploy"},
    "kamal": {"deploy", "rollback"},
    "cap": {"deploy"},
    "dep": {"deploy"},
    "gcloud": {"deploy"},
    "az": {"deploy"},
    "npm": {"publish"},
    "pnpm": {"publish"},
    "yarn": {"publish"},
    "bun": {"publish"},
    "cargo": {"publish"},
    "twine": {"upload"},
    "gem": {"push"},
    "poetry": {"publish"},
    "uv": {"publish"},
    "flit": {"publish"},
    "hatch": {"publish"},
    "dotnet": {"push"},
    "docker": {"push", "deploy"},
    "podman": {"push"},
    "eas": {"submit"},
    "fastlane": {"deliver", "supply", "pilot", "release", "upload_to_app_store", "upload_to_play_store"},
}


def _entfernt(arg):
    """host:pfad oder user@host:pfad, aber kein Laufwerk wie C:/."""
    if arg.startswith(("rsync://", "ssh://", "sftp://")):
        return True
    return bool(re.match(r"^(?:[\w.-]+@)?[\w.-]{2,}:", arg))


def _vertraut(p, args):
    """True, wenn jeder Zielrechner in POLIER_VERTRAUTE_HOSTS steht (Komma-Liste, z. B. der eigene Server)."""
    vertraut = {h.strip().lower() for h in os.environ.get("POLIER_VERTRAUTE_HOSTS", "").split(",") if h.strip()}
    if not vertraut:
        return False
    if p in ("scp", "rsync"):
        ziele = [a for a in args if _entfernt(a)]
    else:
        i = 0
        while i < len(args) and args[i].startswith("-"):
            i += 2 if len(args[i]) == 2 and args[i][1] in SSH_MIT_WERT else 1
        ziele = args[i : i + 1]
    hosts = {re.sub(r"^\w+://", "", z).split("@")[-1].split(":")[0].lower() for z in ziele}
    return bool(hosts) and hosts <= vertraut


def _ssh_befehl(args):
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if len(args[i]) == 2 and args[i][1] in SSH_MIT_WERT else 1
    return len(args) > i + 1


def _skriptname(p, al):
    if p in SCRIPT_RUNNER and al:
        if al[0] in ("run", "run-script") and len(al) > 1:
            return al[1]
        if p in ("yarn", "bun") and not al[0].startswith("-"):
            return al[0]
    if p in ZIEL_RUNNER:
        return " ".join(a for a in al if not a.startswith("-"))
    return ""


def pruefe_teil(teil):
    w = ohne_runner(teil.woerter or [])
    if not w:
        return None
    p, args = basis(w[0]), w[1:]
    p = ALIASE.get(p.split("@")[0], p.split("@")[0]) if not p.startswith("@") else p  # vercel@latest
    al = [a.lower() for a in args]
    if any(a.startswith(("--dry-run", "--dryrun")) for a in al):
        return None
    if p in ("ssh", "scp", "rsync", "sftp") and _vertraut(p, args):
        return None
    if p in ("scp", "rsync") and args and _entfernt(args[-1]):
        return _t(f"{p} überträgt Dateien auf einen anderen Rechner", f"{p} copies files to another machine")
    if p == "sftp":
        return _t("sftp überträgt Dateien auf einen anderen Rechner", "sftp copies files to another machine")
    if p == "ssh" and _ssh_befehl(args):
        return _t("ssh führt einen Befehl auf einem anderen Rechner aus", "ssh runs a command on another machine")
    if p == "git":
        sub, rest, _ = git_unterbefehl(w, "")
        ziel = next((a for a in rest if not a.startswith("-")), "")
        if sub == "push" and ziel.lower() in PROD_REMOTES:
            return _t(f"git push auf das Remote {ziel} veröffentlicht", f"git push to the remote {ziel} publishes")
        return None
    if p == "vercel" and ({"--prod", "--production"} & set(al) or al[:1] in (["promote"], ["rollback"])):
        return _t("vercel veröffentlicht in Produktion", "vercel deploys to production")
    if p == "netlify" and "deploy" in al and {"--prod", "-p"} & set(al):
        return _t("netlify veröffentlicht in Produktion", "netlify deploys to production")
    if p == "aws" and ("deploy" in al or (args and args[-1].startswith("s3://") and {"cp", "sync", "mv"} & set(al))):
        return _t("aws lädt in die Cloud hoch oder deployt", "aws uploads to the cloud or deploys")
    if p == "gh" and "release" in al and "create" in al:
        return _t("gh release create veröffentlicht ein Release", "gh release create publishes a release")
    if p == "ansible-playbook":
        return _t("ansible-playbook verändert entfernte Rechner", "ansible-playbook changes remote machines")
    if p in UNTERBEFEHLE and UNTERBEFEHLE[p] & set(al):
        befehl = f"{p} {sorted(UNTERBEFEHLE[p] & set(al))[0]}"
        return _t(f"{befehl} veröffentlicht oder ändert Produktion", f"{befehl} publishes or changes production")
    name = _skriptname(p, al)
    if name and HEIKLE_NAMEN.search(name):
        return _t(
            f"{p} {name} startet ein Deploy- oder Release-Skript", f"{p} {name} starts a deploy or release script"
        )
    return None
