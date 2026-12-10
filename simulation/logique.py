"""Logique de décision de l'assistant (la même que dans wokwi/sketch.ino)."""
from collections import deque

LIBRE, ESCALIER, MUR, PERSONNE, AUTRE = range(5)
SEUIL_CONFIANCE = 0.75
VOTE_N, VOTE_MIN = 3, 2        # une classe est validée si elle revient 2 fois sur 3 images
D_REFLEXE = 120                # cm : en dessous, on alerte même si la caméra ne comprend pas (80 en V0)
D_ALERTE = 200                 # cm : en dessous, on alerte avec le motif de l'obstacle

MOTIFS = {None: "silence", "ESCALIER": "3 bips aigus + vibreur", "MUR": "1 bip long grave",
          "PERSONNE": "2 bips moyens", "REFLEXE": "bips très rapides + vibreur"}


class Decision:
    def __init__(self):
        self.votes = deque(maxlen=VOTE_N)

    def nouvelle_image(self, classe, confiance):
        """Une prédiction peu sûre compte comme AUTRE."""
        self.votes.append(classe if confiance >= SEUIL_CONFIANCE else AUTRE)

    def classe_votee(self):
        for c in (ESCALIER, PERSONNE, MUR, LIBRE):
            if self.votes.count(c) >= VOTE_MIN:
                return c
        return AUTRE

    def alerte(self, distance_cm):
        """distance_cm = None si le HC-SR04 ne reçoit aucun écho."""
        c = self.classe_votee()
        proche = distance_cm is not None and distance_cm <= D_ALERTE
        if c == ESCALIER:                          # un escalier descendant ne renvoie pas d'écho :
            return "ESCALIER"                      # on fait confiance à la caméra seule
        if c == MUR and proche:
            return "MUR"
        if c == PERSONNE and proche:
            return "PERSONNE"
        if distance_cm is not None and distance_cm <= D_REFLEXE:
            return "REFLEXE"                       # sécurité : indépendante du modèle d'IA
        return None
