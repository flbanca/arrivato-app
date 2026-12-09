"""Prova di .github/scripts/pannello.sh con un repository git locale e un finto `gh`.

Copre il caso delle richieste in parallelo: main cambia mentre la PR aspetta, lo script riparte da
main, riapplica la richiesta e riprova; dopo 3 tentativi commenta e lascia la issue aperta.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from tests.test_pannello_script import FESTA, IMPOSTAZIONI

RADICE = Path(__file__).resolve().parent.parent
SCRIPT = RADICE / ".github" / "scripts" / "pannello.sh"

FINTO_GH = textwrap.dedent('''\
    import json, os, pathlib, subprocess, sys
    args = sys.argv[1:]
    log = pathlib.Path(os.environ["FINTO_STATO"]) / "log.jsonl"
    def scrivi(**k):
        with log.open("a") as f:
            f.write(json.dumps(k, ensure_ascii=False) + "\\n")
    def git(*a, check=True):
        return subprocess.run(["git", "-C", os.environ["FINTO_ALTRO"], *a], capture_output=True, text=True, check=check)
    def main_aggiornato():
        git("fetch", "-q", "origin")
        git("checkout", "-q", "-B", "main", "origin/main")
    if args[:2] == ["issue", "comment"]:
        scrivi(cmd="comment", body=pathlib.Path(args[args.index("--body-file") + 1]).read_text())
    elif args[:2] == ["issue", "close"]:
        scrivi(cmd="close")
    elif args[:2] == ["pr", "create"]:
        scrivi(cmd="pr-create", title=args[args.index("--title") + 1])
        print("https://example.org/pr/1")
    elif args[:2] == ["pr", "close"]:
        scrivi(cmd="pr-close")
    elif args[:2] == ["workflow", "run"]:
        scrivi(cmd="workflow", args=args[2:])
    elif args[:2] == ["pr", "merge"]:
        fatti = sum(1 for r in log.read_text().splitlines() if '"merge-' in r) if log.exists() else 0
        modo = os.environ.get("FINTO_MODO", "")
        if modo == "sempre-no":
            scrivi(cmd="merge-no")
            print("Pull request is not mergeable", file=sys.stderr)
            sys.exit(1)
        if modo.startswith("corsa") and fatti == 0:
            # Un'altra richiesta arriva su main prima di questa e cambia la stessa riga.
            main_aggiornato()
            f = pathlib.Path(os.environ["FINTO_ALTRO"]) / "dati/consigli.toml"
            f.write_text(f.read_text().replace("in_home = 3", os.environ["FINTO_ALTRA_RIGA"]))
            git("commit", "-qam", "altra richiesta")
            git("push", "-q", "origin", "main")
        main_aggiornato()
        r = git("merge", "--squash", "origin/pannello/" + os.environ["NUMERO"], check=False)
        vuoto = git("diff", "--cached", "--quiet", check=False).returncode == 0
        if r.returncode != 0 or vuoto:
            git("reset", "-q", "--hard", "origin/main")
            scrivi(cmd="merge-no")
            print("merge conflict", file=sys.stderr)
            sys.exit(1)
        subject = args[args.index("--subject") + 1]
        git("commit", "-qm", subject)
        git("push", "-q", "origin", "main")
        scrivi(cmd="merge-ok", subject=subject)
    else:
        print("comando non previsto", args, file=sys.stderr)
        sys.exit(2)
''')


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "servono git e bash")
class WorkflowPannello(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = Path(self._t.name)
        self.env = dict(os.environ)
        self.env.update({"GIT_AUTHOR_NAME": "Prova", "GIT_AUTHOR_EMAIL": "prova@example.org",
                         "GIT_COMMITTER_NAME": "Prova", "GIT_COMMITTER_EMAIL": "prova@example.org",
                         "GIT_CONFIG_GLOBAL": str(self.t / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"})
        self.env.pop("PANNELLO_CORPO", None)
        origine, seme = self.t / "origine.git", self.t / "seme"
        self.git("init", "-q", "--bare", "-b", "main", str(origine))
        (seme / "scripts").mkdir(parents=True)
        (seme / "schede/eventi").mkdir(parents=True)
        (seme / "dati").mkdir()
        shutil.copy(RADICE / "scripts/pannello.py", seme / "scripts/pannello.py")
        (seme / "schede/eventi/festa-di-prova-2026.md").write_text(FESTA, encoding="utf-8")
        (seme / "dati/consigli.toml").write_text(IMPOSTAZIONI, encoding="utf-8")
        (seme / ".gitignore").write_text("_site/\n__pycache__/\n", encoding="utf-8")
        self.git("init", "-q", "-b", "main", str(seme))
        self.git("-C", str(seme), "add", "-A")
        self.git("-C", str(seme), "commit", "-qm", "base")
        self.git("-C", str(seme), "remote", "add", "origin", str(origine))
        self.git("-C", str(seme), "push", "-q", "origin", "main")
        self.lavoro, self.altro = self.t / "lavoro", self.t / "altro"
        self.git("clone", "-q", str(origine), str(self.lavoro))
        self.git("clone", "-q", str(origine), str(self.altro))
        self.stato = self.t / "stato"
        self.stato.mkdir()
        gh = self.t / "gh"
        gh.write_text(f"#!{sys.executable}\n" + FINTO_GH, encoding="utf-8")
        gh.chmod(0o755)
        self.env.update({"GH": str(gh), "PYTHON": sys.executable, "NUMERO": "7", "RUNNER_TEMP": str(self.t / "runner"),
                         "RUN_URL": "https://example.org/run/1", "PANNELLO_ATTESA": "0", "PANNELLO_PROVE": "true",
                         "FINTO_STATO": str(self.stato), "FINTO_ALTRO": str(self.altro)})
        (self.t / "runner").mkdir()

    def tearDown(self):
        self._t.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True, env=self.env).stdout

    def esegui(self, corpo, **env):
        e = dict(self.env, PANNELLO_CORPO=corpo, **env)
        r = subprocess.run(["bash", str(SCRIPT)], cwd=self.lavoro, env=e, capture_output=True, text=True, timeout=120)
        righe = (self.stato / "log.jsonl").read_text().splitlines() if (self.stato / "log.jsonl").exists() else []
        return r, [json.loads(x) for x in righe]

    def main_remoto(self, percorso):
        self.git("-C", str(self.altro), "fetch", "-q", "origin")
        return self.git("-C", str(self.altro), "show", f"origin/main:{percorso}")

    def comandi(self, log):
        return [x["cmd"] for x in log]

    def test_richiesta_unita(self):
        spia = self.t / "spia"
        r, log = self.esegui(f"Dal pannello.\n\npannello: in-home\nnumero: 5\n\n$(touch {spia}) `touch {spia}`\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(spia.exists())
        self.assertEqual(self.comandi(log), ["pr-create", "merge-ok", "workflow", "comment", "close"])
        self.assertEqual(log[1]["subject"], "chore(site): pannello, in Home girano 5 consigli (#7)")
        self.assertEqual(log[2]["args"], ["sito.yml", "--ref", "main"])
        self.assertIn("Fatto: in Home girano 5 consigli.", log[3]["body"])
        self.assertIn("L'app vede la modifica entro circa 6 ore.", log[3]["body"])
        self.assertIn("in_home = 5", self.main_remoto("dati/consigli.toml"))

    def test_main_cambia_e_la_richiesta_si_riapplica(self):
        r, log = self.esegui("pannello: in-home\nnumero: 5", FINTO_MODO="corsa", FINTO_ALTRA_RIGA="in_home = 4")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.comandi(log), ["pr-create", "merge-no", "merge-no", "merge-no", "merge-ok",
                                             "workflow", "comment", "close"])
        self.assertIn("in_home = 5", self.main_remoto("dati/consigli.toml"))
        self.assertIn("Tentativo 2 di 3", r.stdout)

    def test_main_cambia_e_la_richiesta_e_gia_fatta(self):
        r, log = self.esegui("pannello: in-home\nnumero: 5", FINTO_MODO="corsa", FINTO_ALTRA_RIGA="in_home = 5")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.comandi(log), ["pr-create", "merge-no", "merge-no", "merge-no", "comment", "pr-close", "close"])
        self.assertIn("Niente è cambiato", log[4]["body"])

    def test_dopo_tre_tentativi_commenta_e_lascia_aperta(self):
        r, log = self.esegui("pannello: togli\nid: festa-di-prova-2026", FINTO_MODO="sempre-no")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.comandi(log), ["pr-create"] + ["merge-no"] * 9 + ["comment"])
        self.assertIn("dopo 3 tentativi", log[-1]["body"])
        self.assertIn("La issue resta aperta", log[-1]["body"])
        self.assertIn("attivo = true", self.main_remoto("schede/eventi/festa-di-prova-2026.md"))

    def test_controlli_falliti_niente_merge(self):
        r, log = self.esegui("pannello: togli\nid: festa-di-prova-2026", PANNELLO_PROVE="echo test rotto; exit 1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.comandi(log), ["pr-create", "comment"])
        self.assertIn("non passano", log[-1]["body"])
        self.assertIn("test rotto", log[-1]["body"])

    def test_richiesta_non_capita(self):
        r, log = self.esegui("pannello: boh")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.comandi(log), ["comment", "close"])
        self.assertTrue(log[0]["body"].startswith("Non ho capito la richiesta: niente è cambiato."))

    def test_errore_imprevisto_lascia_un_commento(self):
        r, log = self.esegui("pannello: togli\nid: festa-di-prova-2026", PYTHON="/non/esiste/python")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.comandi(log), ["comment"])
        self.assertIn("Qualcosa non ha funzionato", log[0]["body"])
        self.assertIn("https://example.org/run/1", log[0]["body"])


if __name__ == "__main__":
    unittest.main()
