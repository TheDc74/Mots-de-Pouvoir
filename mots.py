"""
mots.py — les mots des ennemis et la comparaison "souple" entre ce que tu dis et ces mots.

Whisper fait parfois de petites erreurs ("tomates", "chateau", "Le dragon !").
On compare donc les mots SANS accents ni majuscules, et on accepte s'ils se
ressemblent a plus de SEUIL (70 %).
"""

import random
import unicodedata
from difflib import SequenceMatcher

SEUIL = 0.72
MOT_TONNERRE = "tonnerre"

# Mots choisis pour etre faciles a prononcer et bien differents les uns des autres.
FACILES = [
    "dragon", "tomate", "pirate", "banane", "fusée", "château", "tortue", "robot", "girafe",
    "piano", "volcan", "cactus", "citron", "fantôme", "guitare", "hibou", "igloo", "kayak",
    "marteau", "nuage", "panda", "requin", "sirène", "tambour", "wagon", "zèbre", "ballon",
    "cerise", "domino", "éclair", "gâteau", "momie", "ninja", "radar", "soleil", "valise",
    "chameau", "épée", "fromage", "laser", "pizza", "trésor", "comète", "lézard", "pyjama",
    "violon", "zombie", "crayon", "biscuit", "moto", "fourmi", "lapin", "renard", "sorcière",
]
MOYENS = [
    "crocodile", "dinosaure", "kangourou", "météore", "sorcier", "toboggan", "bouclier",
    "caramel", "galaxie", "moustache", "raquette", "squelette", "trompette", "champignon",
    "papillon", "horloge", "licorne", "pingouin", "tornade", "vampire", "chocolat", "astronaute",
    "parapluie", "citrouille", "grenouille", "araignée", "ordinateur", "dromadaire", "écureuil",
]
DIFFICILES = [
    "hélicoptère", "aspirateur", "hippopotame", "extraterrestre", "trampoline", "crustacé",
    "chauve-souris", "rhinocéros", "spaghetti", "boomerang", "labyrinthe", "chrysanthème",
    "photographe", "saxophone", "tyrannosaure", "anticonstitutionnel", "accordéon",
]

COMMANDES_JOUER = ["décollage", "rejouer", "jouer", "c'est parti", "allons-y", "commencer"]


def normaliser(texte):
    """'Le Château !' -> ['le', 'chateau']"""
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return "".join(c if c.isalnum() else " " for c in texte).split()


def _sans_accent(mot):
    return "".join(normaliser(mot))


def score(mot, tokens):
    """Ressemblance (0 a 1) entre un mot cible et ce qui a ete dit.
    On teste chaque mot dit, et aussi 2 ou 3 mots colles ('chauve souris', 'para pluie')."""
    cible = _sans_accent(mot)
    meilleur = 0.0
    for n in (1, 2, 3):
        for i in range(len(tokens) - n + 1):
            candidat = "".join(tokens[i:i + n])
            meilleur = max(meilleur, SequenceMatcher(None, cible, candidat).ratio())
    return meilleur


def contient_commande(tokens, commandes):
    return any(score(c, tokens) >= 0.8 for c in commandes)


def choisir(niveau, mots_a_l_ecran):
    """Choisit un mot du bon niveau qui ne ressemble pas a ceux deja a l'ecran."""
    if niveau <= 0:
        reserve = FACILES
    elif niveau == 1:
        reserve = FACILES + MOYENS
    else:
        reserve = MOYENS + DIFFICILES
    presents = [_sans_accent(m) for m in mots_a_l_ecran]
    for _ in range(60):
        mot = random.choice(reserve)
        m = _sans_accent(mot)
        if all(m[:2] != p[:2] and SequenceMatcher(None, m, p).ratio() < 0.5 for p in presents):
            return mot
    return random.choice(reserve)
