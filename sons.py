"""
sons.py — effets sonores fabriques avec des maths (numpy), aucun fichier audio a fournir.
"""

import numpy as np
import pygame

FREQ = 44100


def _t(duree):
    return np.linspace(0, duree, int(FREQ * duree), False)


def _passe_bas(x, k):
    """Adoucit un bruit (moyenne glissante) -> son plus sourd."""
    return np.convolve(x, np.ones(k) / k, mode="same")


def _laser():
    t = _t(0.2)
    f = np.linspace(1700, 260, len(t))
    ph = 2 * np.pi * np.cumsum(f) / FREQ
    return (0.55 * np.sign(np.sin(ph)) * 0.4 + 0.6 * np.sin(ph)) * np.exp(-t * 16)


def _explosion():
    t = _t(0.7)
    bruit = _passe_bas(np.random.uniform(-1, 1, len(t)), 18)
    boum = np.sin(2 * np.pi * np.cumsum(np.linspace(120, 40, len(t))) / FREQ)
    return (bruit * 2.2 * np.exp(-t * 7) + boum * np.exp(-t * 9)) * 0.9


def _impact():
    t = _t(0.25)
    ph = 2 * np.pi * np.cumsum(np.linspace(900, 500, len(t))) / FREQ
    return np.sin(ph) * np.exp(-t * 20) * 0.6 + np.random.uniform(-1, 1, len(t)) * np.exp(-t * 30) * 0.3


def _degat():
    t = _t(0.5)
    ph = 2 * np.pi * np.cumsum(np.linspace(160, 45, len(t))) / FREQ
    scie = 2 * ((ph / (2 * np.pi)) % 1) - 1
    return (scie * 0.7 + _passe_bas(np.random.uniform(-1, 1, len(t)), 6) * 0.6) * np.exp(-t * 5)


def _notes(freqs, duree=0.09, decroit=14):
    morceaux = []
    for f in freqs:
        t = _t(duree)
        morceaux.append((np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * decroit))
    return np.concatenate(morceaux) * 0.5


def _tonnerre():
    t = _t(1.6)
    grondement = _passe_bas(np.random.uniform(-1, 1, len(t)), 60) * 6
    craquement = np.random.uniform(-1, 1, len(t)) * (np.random.rand(len(t)) > 0.985)
    return (grondement * np.exp(-t * 2.2) + craquement * np.exp(-t * 5) * 0.8) * 0.9


def _rate():
    return _notes([220, 160], 0.11, 18)


class Sons:
    def __init__(self):
        self.ok = False
        self.sons = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(FREQ, -16, 2, 512)
            recettes = {
                "laser": (_laser, 0.35), "explosion": (_explosion, 0.45), "impact": (_impact, 0.4),
                "degat": (_degat, 0.55), "vague": (_notes([523, 659, 784, 1047]), 0.3),
                "combo": (_notes([880, 1175], 0.07), 0.25), "tonnerre": (_tonnerre, 0.7),
                "pret": (_notes([784, 1047, 1319, 1568], 0.07, 10), 0.3), "rate": (_rate, 0.25),
                "fin": (_notes([523, 415, 330, 262], 0.22, 5), 0.35),
            }
            for nom, (recette, volume) in recettes.items():
                onde = recette() if callable(recette) else recette
                data = (np.clip(onde * volume, -1, 1) * 32767).astype(np.int16)
                self.sons[nom] = pygame.sndarray.make_sound(np.ascontiguousarray(np.column_stack([data, data])))
            self.ok = True
        except Exception as e:  # pas de carte son ? le jeu marche quand meme, en silence
            print("Sons desactives :", e)

    def jouer(self, nom):
        if self.ok and nom in self.sons:
            self.sons[nom].play()
