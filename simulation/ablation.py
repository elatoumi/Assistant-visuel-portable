"""À quoi sert chaque élément ? On en retire un à la fois et on refait les 6 scénarios."""
import contextlib, io, re, sys
import logique, simulateur as sim
N, S, V, D = 3, .75, 2, logique.D_REFLEXE

class SansIA(logique.Decision):
    def nouvelle_image(self, classe, confiance): pass

def essai(nom, vote=(N, V), seuil=S, reflexe=D, decision=None):
    logique.VOTE_N, logique.VOTE_MIN = vote
    logique.SEUIL_CONFIANCE, logique.D_REFLEXE = seuil, reflexe
    sim.Decision = decision or logique.Decision
    with contextlib.redirect_stdout(io.StringIO()) as s: sim.tester()
    t = s.getvalue()
    lignes = [re.findall(r"(\d+)/50", l) for l in t.splitlines() if re.match(r"\d\.", l)]
    print(f"{nom:<34} bon motif {re.search(r'Bon motif : .*?= ([0-9.]+)', t)[1]:>5} %   sécurité {re.search(r'Sécurité : .*?= ([0-9.]+)', t)[1]:>5} %   sécurité par scénario {[int(l[1]) for l in lignes]}", flush=True)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    essai("système complet")
    essai("sans IA (distance seule)", decision=SansIA)
    essai("sans réflexe HC-SR04", reflexe=0)
    essai("sans vote (1 image)", vote=(1, 1))
    essai("sans seuil de confiance", seuil=0)
    essai("vote 3 sur 3", vote=(3, 3))
    essai("système complet (remis en place)")
