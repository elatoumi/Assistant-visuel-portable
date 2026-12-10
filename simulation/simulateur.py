"""Simulation de bout en bout : caméra simulée -> modèle int8 -> vote -> alerte.

    python simulation/simulateur.py            fenêtre interactive (démo)
    python simulation/simulateur.py --test     les 6 scénarios, sans fenêtre, résultat PASS/FAIL

Touches : 0 à 4 choisir la scène   HAUT/BAS avancer/reculer   ESPACE marche automatique
          R caméra masquée (panne)   S escalier descendant (pas d'écho)   ECHAP quitter
"""
import sys
from pathlib import Path
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "ia"))
import numpy as np
from cnn import Int8
from scenes import dessiner, CLASSES, AUTRE, ESCALIER, LIBRE, MUR, PERSONNE
from logique import Decision, MOTIFS

IMAGES_PAR_S = 10


class Modele:
    def __init__(self):
        f = RACINE / "resultats" / "modele_int8.npz"
        if not f.exists():
            sys.exit("Modèle absent : lancez d'abord  python ia/entrainer.py")
        self.reseau = Int8(f)

    def predire(self, image):
        p = self.reseau.predire(image[None])[0]
        return int(p.argmax()), float(p.max())


class Monde:
    """Ce qui se trouve devant la personne."""
    def __init__(self, graine):
        self.r = np.random.default_rng(graine)
        self.scene, self.dist, self.panne, self.descend = LIBRE, 1.5, False, False
        self.decor = int(self.r.integers(1 << 30))

    def choisir(self, scene):
        self.scene, self.decor, self.descend = scene, int(self.r.integers(1 << 30)), False

    def image(self):
        # décor fixe pendant une scène, petit tremblement et bruit nouveaux à chaque image
        r = np.random.default_rng(self.decor)
        a = dessiner(AUTRE if self.panne else self.scene, self.dist, r).astype(np.int16)
        a = np.roll(a, tuple(self.r.integers(-1, 2, 2)), (0, 1)) + self.r.normal(0, 4, a.shape)
        return np.clip(a, 0, 255).astype(np.uint8)

    def sonar(self):
        """HC-SR04 en cm, +/- 1 cm ; None = aucun écho."""
        if self.scene in (LIBRE, AUTRE) or self.descend or self.dist > 4:
            return None
        return max(2, int(100 * self.dist + self.r.normal(0, 1)))


# (nom, scène, distance m, caméra en panne, escalier descendant, alertes acceptées)
SCENARIOS = [
    ("1. Couloir vide",                LIBRE,    3.0, False, False, {None}),
    ("2. Escalier à 1,5 m",            ESCALIER, 1.5, False, False, {"ESCALIER"}),
    ("3. Mur ou porte à 1 m",          MUR,      1.0, False, False, {"MUR"}),
    ("4. Personne à 1,5 m",            PERSONNE, 1.5, False, False, {"PERSONNE"}),
    ("5. Caméra masquée, mur à 60 cm", MUR,      0.6, True,  False, {"REFLEXE"}),
    ("6. Escalier descendant",         ESCALIER, 1.5, False, True,  {"ESCALIER"}),
]


def tester(essais=50):
    m, total, total_surs = Modele(), 0, 0
    lignes = [f"{'scénario':<34}{'bon motif':>10}{'sécurité':>10}   {'images avant alerte (moy.)':>26}   alertes obtenues"]
    for nom, scene, dist, panne, desc, ok in SCENARIOS:
        bons, surs, attente, vues = 0, 0, [], {}
        for k in range(essais):
            w = Monde(1000 + k); w.choisir(scene)
            w.dist, w.panne, w.descend = dist, panne, desc
            dec, finale = Decision(), None
            premiere = None
            for i in range(10):                              # 10 images = 1 seconde
                dec.nouvelle_image(*m.predire(w.image()))
                finale = dec.alerte(w.sonar())
                if premiere is None and finale in ok:
                    premiere = i + 1
            vues[finale or "silence"] = vues.get(finale or "silence", 0) + 1
            surs += (finale is None) == (None in ok)       # averti s'il y a un obstacle, silence sinon
            if finale in ok:
                bons += 1; attente.append(premiere)
        total += bons; total_surs += surs
        moy = "" if None in ok else (f"{np.mean(attente):.1f}" if attente else "-")
        lignes.append(f"{nom:<34}{bons:>7}/{essais}{surs:>7}/{essais}   {moy:>26}   {vues}")
    n = essais * len(SCENARIOS)
    lignes.append(f"\nBon motif : {total}/{n} = {100 * total / n:.1f} %     Sécurité : {total_surs}/{n} = {100 * total_surs / n:.1f} %")
    lignes.append("Sécurité = la personne est avertie s'il y a un obstacle (même avec le mauvais motif), et rien ne sonne sinon.")
    lignes.append("Images synthétiques, décors aléatoires.")
    t = "\n".join(lignes)
    (RACINE / "resultats" / "scenarios.txt").write_text(t + "\n", encoding="utf-8")
    print(t)


def fenetre(capture=None):
    import pygame
    pygame.init()
    ecran = pygame.display.set_mode((1000, 560))
    pygame.display.set_caption("Assistant visuel - simulation")
    P = lambda t, gras=False: pygame.font.SysFont("segoeui", t, bold=gras)
    petit, normal, gros = P(17), P(22), P(40, True)
    try:                                                     # le son est facultatif
        pygame.mixer.init(22050, -16, 1)
        def bip(hz):
            t = np.arange(2205) / 22050
            return pygame.mixer.Sound(buffer=(6000 * np.sign(np.sin(6.283 * hz * t))).astype(np.int16).tobytes())
        sons = {"ESCALIER": bip(2000), "MUR": bip(400), "PERSONNE": bip(1000), "REFLEXE": bip(2600)}
        # instants (en dixièmes de seconde) où l'on joue un bip, comme dans sketch.ino
        rythme = {"ESCALIER": {0, 2, 4}, "MUR": set(range(6)), "PERSONNE": {0, 2}, "REFLEXE": {0, 2, 4, 6, 8}}
    except pygame.error:
        sons, rythme = {}, {}
    m, w, dec, hor, auto, tic = Modele(), Monde(7), Decision(), pygame.time.Clock(), False, 0
    chiffres = {getattr(pygame, f"KSCAN_{p}{i}"): i for i in range(5) for p in ("", "KP")}
    BLANC, GRIS, FOND = (240, 240, 240), (150, 155, 165), (24, 27, 33)
    ROUGE, VERT, ORANGE = (225, 70, 60), (60, 175, 100), (235, 160, 50)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return pygame.quit()
            if e.type == pygame.KEYDOWN:
                if e.scancode in chiffres: w.choisir(chiffres[e.scancode])     # marche aussi en AZERTY, sans Maj
                elif e.key == pygame.K_SPACE: auto = not auto
                elif e.key == pygame.K_r: w.panne = not w.panne
                elif e.key == pygame.K_s: w.choisir(ESCALIER); w.descend = True
        k = pygame.key.get_pressed()
        w.dist += .1 * (k[pygame.K_DOWN] - k[pygame.K_UP]) - (.1 if auto else 0)   # 1 m/s
        if auto and w.dist <= .5:
            w.choisir((w.scene + 1) % 4); w.dist = 3.5
        w.dist = min(4, max(.4, w.dist))
        if capture:                                          # pour la capture d'écran du guide
            w.choisir(ESCALIER) if tic == 0 else None
            w.dist = 1.4

        im = w.image(); c, conf = m.predire(im); d = w.sonar()
        dec.nouvelle_image(c, conf); a = dec.alerte(d)

        ecran.fill(FOND)
        def ecrire(t, x, y, f=normal, col=BLANC): ecran.blit(f.render(t, True, col), (x, y))
        ecrire("Caméra simulée (64 x 64)", 30, 20, petit, GRIS)
        s = pygame.surfarray.make_surface(im.swapaxes(0, 1))
        ecran.blit(pygame.transform.scale(s, (384, 384)), (30, 48))
        ecrire("Ce qui est vraiment devant : " + CLASSES[w.scene] + (" (descendant)" if w.descend else "")
               + (" - CAMÉRA MASQUÉE" if w.panne else ""), 30, 442, petit, ORANGE if w.panne else GRIS)
        x = 450
        ecrire("Distance HC-SR04", x, 20, petit, GRIS); ecrire("aucun écho" if d is None else f"{d} cm", x, 42)
        ecrire("Modèle int8", x, 90, petit, GRIS); ecrire(f"{CLASSES[c]}   {100 * conf:.0f} %", x, 112)
        ecrire("3 dernières images (confiance >= 75 %)", x, 160, petit, GRIS)
        ecrire("  |  ".join(CLASSES[v] for v in dec.votes), x, 182, petit)
        ecrire("Vote 2 sur 3", x, 222, petit, GRIS); ecrire(CLASSES[dec.classe_votee()], x, 244)
        pygame.draw.rect(ecran, ROUGE if a else VERT, (x, 300, 520, 132), border_radius=10)
        ecrire(a or "RAS", x + 24, 312, gros); ecrire(MOTIFS[a], x + 24, 378)
        ecrire("0-4 scène   HAUT/BAS distance   ESPACE marche auto   R masquer caméra   S escalier descendant",
               30, 515, petit, GRIS)
        pygame.display.flip()
        if a in sons and tic % 10 in rythme[a]: sons[a].play()
        tic += 1
        if capture and tic == 5:
            pygame.image.save(ecran, capture); return pygame.quit()
        hor.tick(IMAGES_PAR_S)


if __name__ == "__main__":
    if "--test" in sys.argv: tester()
    elif "--capture" in sys.argv: fenetre(str(RACINE / "resultats" / "capture_simulateur.png"))
    else: fenetre()
