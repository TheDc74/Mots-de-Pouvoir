"""
MOTS DE POUVOIR
---------------
Des ennemis foncent sur ton bouclier. Chacun porte un mot au-dessus de la tete :
dis ce mot dans ton micro (ou tape-le + Entree) et ton vaisseau le pulverise.

  - Combo : enchaine les ennemis pour multiplier tes points (jusqu'a x5)
  - TONNERRE : remplis la jauge puis dis "tonnerre" -> tous les ennemis explosent
  - Toutes les 5 vagues : un BOSS protege par plusieurs mots

Touches : Entree = valider le mot tape   Echap = pause   F11 = plein ecran
Lancer  : python jeu.py                  (options : --modele=tiny  --sans-voix)
"""

import json
import math
import os
import random
import sys

import pygame

import mots as M
import rendu as R
from sons import Sons

# ---------- Reglages ----------
MODELE_VOIX = "base"   # "tiny" = plus rapide, moins precis. "small" = plus precis, plus lent.
CHARGE_MAX = 8         # ennemis a detruire pour remplir la jauge TONNERRE
DUREE_COMBO = 4.5      # secondes pour enchainer le prochain ennemi

L, H = R.LARGEUR, R.HAUTEUR
BOUCLIER_X = 235
VAISSEAU = (118, 392)
COULOIRS = [190, 272, 354, 436, 518, 600]
DOSSIER = os.path.dirname(os.path.abspath(__file__))
FICHIER_RECORD = os.path.join(DOSSIER, "record.json")

TYPES = {
    #            couleur     taille cotes vitesse points
    "eclair":  (R.ROSE,     19,    3,    1.45,   150),
    "rodeur":  (R.VIOLET,   26,    4,    1.0,    100),
    "colosse": (R.ORANGE,   36,    6,    0.7,    250),
    "boss":    (R.ROUGE,    58,    8,    0.32,   1500),
}


# ======================================================================
#  Objets du jeu
# ======================================================================
class Ennemi:
    def __init__(self, genre, mots_, x, y, vitesse):
        self.genre = genre
        self.couleur, self.taille, self.cotes, mult, self.points = TYPES[genre]
        self.mots, self.i = mots_, 0
        self.x, self.y0, self.y = x, y, y
        self.vitesse = vitesse * mult
        self.angle = random.uniform(0, 6.28)
        self.rot = random.choice((-1, 1)) * random.uniform(0.7, 1.5)
        self.ph = random.uniform(0, 6.28)
        self.age = 0.0
        self.flash = 0.0

    @property
    def mot(self):
        return self.mots[self.i]

    @property
    def rayon(self):
        return self.taille * max(0.05, R.ease_out_back(min(1.0, self.age / 0.4)))

    @property
    def danger(self):
        return self.x - BOUCLIER_X < 250

    def update(self, dt):
        self.age += dt
        self.x -= self.vitesse * dt
        self.y = self.y0 + math.sin(self.age * 1.6 + self.ph) * 9
        self.angle += self.rot * dt
        self.flash = max(0.0, self.flash - dt * 3)

    def draw_corps(self, s, t):
        r, x, y = self.rayon, self.x, self.y
        col = R.ROUGE if (self.danger and math.sin(t * 12) > 0) else self.couleur
        R.blit_glow(s, (x, y), r * 2.6, col, 0.55)
        pts = R.polygone(x, y, r, self.cotes, self.angle)
        pygame.draw.polygon(s, R.assombrir(col, 0.22), pts)
        pygame.draw.polygon(s, col, pts, 3)
        if self.genre == "boss":  # un anneau par mot de protection restant
            for k in range(len(self.mots) - self.i - 1):
                pygame.draw.circle(s, R.assombrir(col, 0.85 - 0.2 * k), (int(x), int(y)), int(r + 14 + k * 10), 2)
        pygame.draw.polygon(s, R.eclaircir(col, 0.35), R.polygone(x, y, r * 0.5, self.cotes, -self.angle * 1.6), 2)
        pygame.draw.circle(s, R.eclaircir(col, 0.7), (int(x), int(y)),
                           max(2, int(r * 0.16 * (1 + 0.25 * math.sin(t * 6 + self.ph)))))
        if self.flash > 0.4:
            pygame.draw.polygon(s, R.BLANC, pts)

    def pos_etiquette(self, lab):
        extra = (len(self.mots) - self.i - 1) * 10 + 14 if self.genre == "boss" else 0
        lx = min(max(4, int(self.x - lab.get_width() / 2)), L - lab.get_width() - 4)
        return lx, int(self.y - self.rayon - extra - lab.get_height() - 4)

    def draw_etiquette(self, s, n_tape=0):
        if self.age > 0.12:
            lab = R.etiquette(self.mot.upper(), self.couleur, n_tape, self.danger)
            s.blit(lab, self.pos_etiquette(lab))


class Vaisseau:
    def __init__(self):
        self.x, self.y = VAISSEAU
        self.angle = self.cible = 0.0
        self.recul = 0.0
        self.t = 0.0

    def viser(self, x, y):
        self.cible = math.atan2(y - self.y, x - self.x)
        self.angle = self.cible
        self.recul = 12

    def bout(self):
        d = 46 - self.recul
        return self.x + math.cos(self.angle) * d, self.y + math.sin(self.angle) * d

    def update(self, dt):
        self.t += dt
        self.y = VAISSEAU[1] + math.sin(self.t * 1.8) * 7
        self.cible *= max(0.0, 1 - dt * 1.5)          # le canon revient doucement vers l'avant
        self.angle += (self.cible - self.angle) * min(1.0, dt * 10)
        self.recul = max(0.0, self.recul - dt * 70)

    def draw(self, s, col):
        x, y = self.x, self.y
        R.blit_glow(s, (x, y), 100, col, 0.32)
        fl = 16 + random.uniform(0, 14)
        pygame.draw.polygon(s, R.ORANGE, [(x - 22, y - 9), (x - 22 - fl, y), (x - 22, y + 9)])
        pygame.draw.polygon(s, R.JAUNE, [(x - 22, y - 4), (x - 22 - fl * 0.55, y), (x - 22, y + 4)])
        corps = [(x + 34, y), (x - 4, y - 27), (x - 26, y - 19), (x - 17, y), (x - 26, y + 19), (x - 4, y + 27)]
        pygame.draw.polygon(s, R.assombrir(col, 0.25), corps)
        pygame.draw.polygon(s, col, corps, 3)
        bx, by = self.bout()
        pygame.draw.line(s, R.eclaircir(col, 0.5), (x, y), (bx, by), 7)
        pygame.draw.circle(s, R.BLANC, (int(bx), int(by)), 4)
        pygame.draw.circle(s, R.eclaircir(col, 0.6), (int(x + 2), int(y)), 8)
        pygame.draw.circle(s, R.NUIT, (int(x + 2), int(y)), 4)


class Laser:
    def __init__(self, p1, p2, col):
        self.p1, self.p2, self.col, self.vie = p1, p2, col, 0.22

    def draw(self, s):
        k = self.vie / 0.22
        pygame.draw.line(s, R.assombrir(self.col, 0.35 * k), self.p1, self.p2, int(16 * k) + 1)
        pygame.draw.line(s, R.assombrir(self.col, k), self.p1, self.p2, int(6 * k) + 1)
        pygame.draw.line(s, R.assombrir(R.BLANC, k), self.p1, self.p2, max(1, int(2.5 * k + 0.5)))
        R.blit_glow(s, self.p2, 46, self.col, round(0.9 * k, 1))


class Eclair:
    def __init__(self, x, y):
        self.x, self.y, self.vie = x, y, 0.45
        self.x0 = x + random.uniform(-120, 120)

    def draw(self, s):
        k = self.vie / 0.45
        pts = R.eclair_points(self.x0, 0, self.x, self.y, 14, 30)
        pygame.draw.lines(s, R.assombrir(R.JAUNE, 0.4 * k), False, pts, 10)
        pygame.draw.lines(s, R.assombrir(R.JAUNE, k), False, pts, 4)
        pygame.draw.lines(s, R.assombrir(R.BLANC, k), False, pts, 2)
        R.blit_glow(s, (self.x, self.y), 70, R.JAUNE, round(0.9 * k, 1))


class Flottant:
    """Texte ou lettre qui s'envole et disparait."""

    def __init__(self, surf, x, y, vx=0.0, vy=-45.0, vie=1.0, gravite=0.0):
        self.s = surf.copy()
        self.x, self.y, self.vx, self.vy = x - surf.get_width() / 2, y, vx, vy
        self.vie = self.vmax = vie
        self.g = gravite

    def update(self, dt):
        self.vie -= dt
        self.vy += self.g * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, s):
        self.s.set_alpha(int(255 * min(1.0, self.vie / self.vmax * 1.6)))
        s.blit(self.s, (int(self.x), int(self.y)))


# ======================================================================
#  Le jeu
# ======================================================================
class Jeu:
    def __init__(self, ecran, voix=True, modele=MODELE_VOIX):
        self.ecran = ecran
        self.monde = pygame.Surface((L, H))
        self.fond = R.creer_fond()
        self.etoiles = R.Etoiles()
        self.sons = Sons()
        self.t = 0.0
        self.record = self.charger_record()
        self.ecouteur = None
        if voix:
            try:
                from voix import Ecouteur
                self.ecouteur = Ecouteur(modele)
                self.ecouteur.demarrer()
            except Exception as e:
                print("Voix desactivee :", e)
        self.niveau_micro = 0.0
        self.entendus = []        # [texte, reussi?, age]
        self.saisie = ""
        self.pause = False
        self.panneau = self._fabriquer_panneau()
        self.voile = pygame.Surface((L, H), pygame.SRCALPHA)
        self.voile.fill((2, 2, 12, 175))
        self.aller_menu()

    # ---------- Record ----------
    def charger_record(self):
        try:
            with open(FICHIER_RECORD, encoding="utf-8") as f:
                return int(json.load(f).get("record", 0))
        except Exception:
            return 0

    def sauver_record(self):
        try:
            with open(FICHIER_RECORD, "w", encoding="utf-8") as f:
                json.dump({"record": self.record}, f)
        except Exception:
            pass

    # ---------- Scenes ----------
    def vider_monde(self):
        self.ennemis, self.lasers, self.eclairs, self.flottants = [], [], [], []
        self.part, self.anneaux = R.Particules(), R.Anneaux()
        self.boums, self.impacts = [], []
        self.vaisseau = Vaisseau()
        self.secousse = self.flash = self.flash_rouge = 0.0
        self.ralenti = 0.0
        self.depart = None
        self.banniere = None
        self.score = self.combo = self.meilleur_combo = self.charge = 0
        self.vies = 3
        self.combo_t = 0.0
        self.tonnerre_pret = False
        self.tues = self.essais = self.reussis = 0
        self.tues_vague = self.total_vague = 0
        self.vague = 0
        self.a_venir = []
        self.fin_vague = None

    def aller_menu(self):
        self.scene = "menu"
        self.vider_monde()
        self.ennemis = [Ennemi("colosse", ["décollage"], 1050, 445, 0)]

    def nouvelle_partie(self):
        self.vider_monde()
        self.scene = "jeu"
        self.nouveau_record = False
        self.prochaine_vague()

    def aller_fin(self):
        self.scene = "fin"
        self.nouveau_record = self.score > self.record
        if self.nouveau_record:
            self.record = self.score
            self.sauver_record()
        self.ennemis = [Ennemi("colosse", ["rejouer"], 960, 450, 0)]
        self.depart = None

    # ---------- Vagues ----------
    def prochaine_vague(self):
        self.vague += 1
        n = self.vague
        self.fin_vague = None
        if n % 5 == 0:
            self.a_venir = ["boss"] + ["eclair"] * (n // 5 + 1)
            self.annoncer(f"VAGUE {n}", "BOSS : plusieurs mots à dire !", R.ROUGE)
        else:
            self.a_venir = []
            for _ in range(min(5 + 2 * n, 26)):
                r = random.random()
                if n >= 3 and r < 0.16 + 0.02 * n:
                    self.a_venir.append("colosse")
                elif n >= 2 and r < 0.5:
                    self.a_venir.append("eclair")
                else:
                    self.a_venir.append("rodeur")
            self.annoncer(f"VAGUE {n}", "Prépare ta voix...", R.VIOLET)
        self.total_vague, self.tues_vague = len(self.a_venir), 0
        duree_traversee = max(8.0, 15.5 - 0.8 * (n - 1))      # secondes pour atteindre le bouclier
        self.vit_base = (L + 70 - BOUCLIER_X) / duree_traversee
        self.max_simul = min(2 + (n + 1) // 2, 6)
        self.intervalle = max(1.0, 2.9 - 0.2 * n)
        self.spawn_t = 2.2
        self.sons.jouer("vague")

    def annoncer(self, titre, sous_titre, couleur, duree=2.4):
        self.banniere = [titre, sous_titre, couleur, 0.0, duree]

    def faire_apparaitre(self):
        genre = self.a_venir[0]
        presents = [m for e in self.ennemis for m in e.mots[e.i:]]
        if genre == "boss":
            y = 395
            mots_ = []
            for k in range(3 + self.vague // 10):
                mots_.append(M.choisir(1 if k < 2 else 2, presents + mots_))
        else:
            libres = [c for c in COULOIRS if not any(
                (e.genre == "boss" and abs(e.y0 - c) < 110) or (e.x > L - 380 and abs(e.y0 - c) < 40)
                for e in self.ennemis)]
            if not libres:
                return False
            y = random.choice(libres)
            niveau = {"eclair": 0, "rodeur": 0 if self.vague < 4 else 1, "colosse": 1 if self.vague < 6 else 2}[genre]
            mots_ = [M.choisir(niveau, presents)]
        self.a_venir.pop(0)
        self.ennemis.append(Ennemi(genre, mots_, L + 70, y, self.vit_base))
        return True

    # ---------- Actions ----------
    def couleur_vaisseau(self):
        return {3: R.CYAN, 2: R.JAUNE}.get(self.vies, R.ROUGE) if self.scene == "jeu" else R.CYAN

    def tirer(self, e):
        self.vaisseau.viser(e.x, e.y)
        bout = self.vaisseau.bout()
        col = self.couleur_vaisseau()
        self.lasers.append(Laser(bout, (e.x, e.y), col))
        self.part.ajouter(bout[0], bout[1], col, 8, vit=(80, 260), vie=(0.1, 0.3),
                          direction=self.vaisseau.angle, dispersion=0.5)
        self.sons.jouer("laser")
        if e.i + 1 >= len(e.mots):
            self.tuer(e)
        else:  # boss : un bouclier de moins
            e.i += 1
            e.flash = 1.0
            e.x += 40
            self.part.ajouter(e.x, e.y, e.couleur, 26, vit=(150, 450))
            self.anneaux.ajouter(e.x, e.y, R.BLANC, e.rayon + 60, 0.4, 4)
            self.secousse += 6
            self.score += 50
            self.sons.jouer("impact")

    def tuer(self, e, tonnerre=False):
        if e not in self.ennemis:
            return
        self.ennemis.remove(e)
        x, y = e.x, e.y
        boss = e.genre == "boss"
        self.combo += 1
        self.combo_t = DUREE_COMBO
        self.meilleur_combo = max(self.meilleur_combo, self.combo)
        mult = min(5, 1 + self.combo // 3)
        gain = e.points * mult
        self.score += gain
        self.tues += 1
        self.tues_vague += 1
        if not tonnerre:
            self.charge = min(CHARGE_MAX, self.charge + (4 if boss else 1))

        # --- Feu d'artifice ---
        self.part.ajouter(x, y, e.couleur, 70 if boss else 30, vit=(150, 700 if boss else 520))
        self.part.ajouter(x, y, R.BLANC, 14 if boss else 8, vit=(60, 300), taille=(2, 5), genre=1)
        self.anneaux.ajouter(x, y, e.couleur, e.taille * (5 if boss else 3.5), 0.5, 6)
        self.anneaux.ajouter(x, y, R.BLANC, e.taille * 2, 0.3, 3)
        self.boums.append([x, y, e.taille * (5 if boss else 3), 0.35, 0.35, e.couleur])
        lab = R.etiquette(e.mots[-1].upper(), e.couleur)
        lx, ly = e.pos_etiquette(lab)
        for k, ch in enumerate(e.mots[-1].upper()):     # les lettres du mot volent en eclats
            if ch.strip():
                self.flottants.append(Flottant(R.texte(ch, 26, R.BLANC), lx + 18 + k * 15, ly + 4,
                                               random.uniform(-160, 160), random.uniform(-320, -120), 0.9, 900))
        coul_gain = R.JAUNE if mult > 1 else R.BLANC
        self.flottants.append(Flottant(R.texte(f"+{gain}", 30 if boss else 24, coul_gain), x, y - 20, vie=1.1))
        if self.combo >= 3 and self.combo % 3 == 0 and mult > 1:
            self.flottants.append(Flottant(R.texte(f"COMBO x{mult} !", 30, R.JAUNE), x, y + 24, vie=1.3))
            self.sons.jouer("combo")
        self.secousse += 22 if boss else 7
        if boss:
            self.flash = max(self.flash, 0.5)
        self.sons.jouer("explosion")

    def lancer_tonnerre(self):
        self.tonnerre_pret = False
        self.charge = 0
        self.flash = 0.45
        self.secousse += 26
        self.sons.jouer("tonnerre")
        self.annoncer("TONNERRE !", "", R.JAUNE, 1.3)
        for e in list(self.ennemis):
            self.eclairs.append(Eclair(e.x, e.y))
            if e.genre == "boss" and e.i + 1 < len(e.mots):
                e.i += 1
                e.flash = 1.0
            else:
                self.tuer(e, tonnerre=True)

    def degat(self, e):
        self.ennemis.remove(e)
        self.vies -= 1
        self.combo = 0
        self.impacts.append((e.y, self.t))
        self.part.ajouter(BOUCLIER_X, e.y, R.ROUGE, 45, vit=(150, 600), direction=0, dispersion=1.3)
        self.anneaux.ajouter(BOUCLIER_X, e.y, R.ROUGE, 140, 0.5, 6)
        self.secousse += 18
        self.flash_rouge = 0.6
        self.sons.jouer("degat")
        if self.vies <= 0:
            self.ralenti = 1.6
            self.sons.jouer("fin")
            for x in list(self.ennemis):  # tout explose, sans points
                self.ennemis.remove(x)
                self.part.ajouter(x.x, x.y, x.couleur, 30, vit=(150, 520))
                self.anneaux.ajouter(x.x, x.y, x.couleur, x.taille * 3.5, 0.5, 6)

    def soumettre(self, txt):
        """Recoit une phrase (voix ou clavier) et tire sur les ennemis qui correspondent."""
        tokens = M.normaliser(txt)
        if not tokens:
            return
        ok = False
        if self.scene in ("menu", "fin"):
            if self.depart is None and self.ennemis and M.contient_commande(tokens, M.COMMANDES_JOUER):
                self.tirer(self.ennemis[0])
                self.depart = 0.9
                ok = True
        elif self.scene == "jeu" and not self.pause and self.vies > 0:
            if self.tonnerre_pret and M.score(M.MOT_TONNERRE, tokens) >= M.SEUIL:
                self.lancer_tonnerre()
                ok = True
            else:
                cibles = [e for e in self.ennemis if M.score(e.mot, tokens) >= M.SEUIL]
                for e in cibles:
                    self.tirer(e)
                ok = bool(cibles)
            self.essais += 1
            self.reussis += ok
        if not ok:
            self.sons.jouer("rate")
        self.entendus.insert(0, [txt, ok, 0.0])
        del self.entendus[3:]

    # ---------- Evenements ----------
    def evenements(self, evs):
        for ev in evs:
            if ev.type == pygame.QUIT:
                return False
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif ev.key == pygame.K_ESCAPE:
                    if self.scene == "jeu":
                        self.pause = not self.pause
                    elif self.scene == "fin":
                        self.aller_menu()
                    else:
                        return False
                elif self.pause and ev.key == pygame.K_q:
                    self.pause = False
                    self.aller_menu()
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if self.saisie.strip():
                        self.soumettre(self.saisie)
                    elif self.scene in ("menu", "fin"):
                        self.soumettre("jouer")
                    self.saisie = ""
                elif ev.key == pygame.K_BACKSPACE:
                    self.saisie = self.saisie[:-1]
            elif ev.type == pygame.TEXTINPUT and not self.pause and len(self.saisie) < 28:
                self.saisie += ev.text
        return True

    # ---------- Mise a jour ----------
    def update(self, dt):
        self.t += dt
        ec = self.ecouteur
        if ec:
            ec.actif = not self.pause
            if self.scene == "jeu":
                ec.indices = [e.mot for e in self.ennemis] + ([M.MOT_TONNERRE] if self.tonnerre_pret else [])
            else:
                ec.indices = ["décollage", "rejouer", "c'est parti"]
            while not ec.textes.empty():
                self.soumettre(ec.textes.get_nowait())
            self.niveau_micro += (ec.niveau - self.niveau_micro) * min(1.0, dt * 18)
        for e in self.entendus:
            e[2] += dt
        if self.pause:
            return

        if self.ralenti > 0:
            self.ralenti -= dt
            dt *= 0.25
            if self.ralenti <= 0:
                self.aller_fin()
        self.etoiles.update(dt, 1.0 if self.scene != "jeu" else 1.0 + self.vague * 0.08)
        self.vaisseau.update(dt)

        if self.scene == "jeu" and self.vies > 0:
            self.update_partie(dt)
        else:
            for e in self.ennemis:
                e.update(dt)
            if self.depart is not None:
                self.depart -= dt
                if self.depart <= 0:
                    self.nouvelle_partie()

        # --- Effets ---
        self.part.update(dt)
        self.anneaux.update(dt)
        for liste in (self.lasers, self.eclairs):
            for o in liste:
                o.vie -= dt
        self.lasers = [o for o in self.lasers if o.vie > 0]
        self.eclairs = [o for o in self.eclairs if o.vie > 0]
        for f in self.flottants:
            f.update(dt)
        self.flottants = [f for f in self.flottants if f.vie > 0]
        for b in self.boums:
            b[3] -= dt
        self.boums = [b for b in self.boums if b[3] > 0]
        self.impacts = [i for i in self.impacts if self.t - i[1] < 0.7]
        self.secousse = min(28.0, self.secousse) * math.exp(-dt * 7)
        self.flash = max(0.0, self.flash - dt * 2.2)
        self.flash_rouge = max(0.0, self.flash_rouge - dt * 1.5)
        if self.banniere:
            self.banniere[3] += dt
            if self.banniere[3] > self.banniere[4]:
                self.banniere = None

    def update_partie(self, dt):
        self.spawn_t -= dt
        if self.spawn_t <= 0 and self.a_venir and len(self.ennemis) < self.max_simul:
            self.spawn_t = self.intervalle if self.faire_apparaitre() else 0.3

        for e in list(self.ennemis):
            e.update(dt)
            if random.random() < dt * 28:   # trainee de moteur
                self.part.ajouter(e.x + e.rayon * 0.9, e.y, R.assombrir(e.couleur, 0.8), 1, vit=(30, 90),
                                  vie=(0.3, 0.6), taille=(1.5, 3.5), genre=1, direction=0, dispersion=0.5)
            if e.x - e.rayon < BOUCLIER_X:
                self.degat(e)
                if self.vies <= 0:
                    return

        self.combo_t -= dt
        if self.combo_t <= 0:
            self.combo = 0
        if self.charge >= CHARGE_MAX and not self.tonnerre_pret:
            self.tonnerre_pret = True
            self.sons.jouer("pret")
            self.flottants.append(Flottant(R.texte("TONNERRE PRÊT !", 30, R.JAUNE), L / 2, 150, vie=1.6))

        if not self.a_venir and not self.ennemis:
            if self.fin_vague is None:
                self.fin_vague = 2.0
                bonus = 100 * self.vague * self.vies
                self.score += bonus
                self.annoncer("VAGUE TERMINÉE", f"Bonus bouclier +{bonus}", R.VERT, 1.9)
            else:
                self.fin_vague -= dt
                if self.fin_vague <= 0:
                    self.prochaine_vague()

    # ======================================================================
    #  Dessin
    # ======================================================================
    def prefixe_tape(self, mot):
        """Combien de lettres du mot correspondent a ce qui est deja tape au clavier."""
        b = "".join(M.normaliser(self.saisie))
        if not b:
            return 0
        n = j = 0
        for ch in mot:
            c = "".join(M.normaliser(ch))
            if not c:
                n += 1
                continue
            if j < len(b) and b[j] == c:
                j += 1
                n += 1
            else:
                break
        return n if j == len(b) else 0

    def dessiner(self):
        s = self.monde
        s.blit(self.fond, (0, 0))
        self.etoiles.draw(s)
        col = self.couleur_vaisseau()
        if self.scene == "jeu":
            self.dessiner_bouclier(s, col)
        for e in self.ennemis:
            e.draw_corps(s, self.t)
        self.vaisseau.draw(s, col)
        for o in self.lasers:
            o.draw(s)
        for o in self.eclairs:
            o.draw(s)
        self.part.draw(s)
        self.anneaux.draw(s)
        for x, y, r, vie, vmax, c in self.boums:
            k = vie / vmax
            R.blit_glow(s, (x, y), r * (0.6 + 0.6 * (1 - k)), c, round(0.9 * k, 1))
        for e in self.ennemis:
            e.draw_etiquette(s, self.prefixe_tape(e.mot) if self.scene == "jeu" else 0)
        for f in self.flottants:
            f.draw(s)

        ecran = self.ecran
        a = self.secousse
        if a > 0.5:
            ecran.fill((0, 0, 0))
            ecran.blit(s, (random.uniform(-a, a), random.uniform(-a, a)))
        else:
            ecran.blit(s, (0, 0))
        if self.flash > 0:
            v = int(150 * min(1.0, self.flash))
            ecran.fill((v, v, v), special_flags=pygame.BLEND_RGB_ADD)
        if self.flash_rouge > 0:
            ecran.fill((int(150 * self.flash_rouge), 0, int(20 * self.flash_rouge)), special_flags=pygame.BLEND_RGB_ADD)

        if self.scene == "menu":
            self.hud_menu(ecran)
        elif self.scene == "fin":
            self.hud_fin(ecran)
        else:
            self.hud_jeu(ecran)
        self.dessiner_banniere(ecran)
        self.panneau_voix(ecran)
        if self.pause:
            ecran.blit(self.voile, (0, 0))
            self.centrer_neon(ecran, "PAUSE", 90, R.CYAN, 260)
            self.centrer(ecran, "Échap : reprendre      Q : retour au menu", 24, R.GRIS, 400)

    def dessiner_bouclier(self, s, col):
        R.blit_add(s, self.halo_bouclier(col), (BOUCLIER_X - 20, 95))
        for y in range(98, 660, 8):
            b = 0.5 + 0.25 * math.sin(y * 0.045 + self.t * 3.5)
            dx = 0.0
            for yi, ti in self.impacts:
                d, age = abs(y - yi), self.t - ti
                if d < 130:
                    k = (1 - d / 130) * (1 - age / 0.7)
                    b += 1.3 * k
                    dx += math.sin(d * 0.15 - age * 25) * 12 * k
            pygame.draw.line(s, R.assombrir(col, min(1.0, b)), (BOUCLIER_X + dx, y), (BOUCLIER_X + dx, y + 5), 3)

    # ---------- Aides texte ----------
    def centrer(self, ecran, txt, taille, couleur, y, x=None):
        img = R.texte(txt, taille, couleur)
        ecran.blit(img, ((L // 2 if x is None else x) - img.get_width() // 2, y))

    def halo_bouclier(self, col):
        """Bande lumineuse verticale du bouclier (calculee une fois par couleur)."""
        cache = self.__dict__.setdefault("_halos", {})
        if col not in cache:
            h = pygame.Surface((40, 565))
            h.fill((0, 0, 0))
            for dx in range(20):
                k = (1 - dx / 20) ** 2 * 0.35
                c = R.assombrir(col, k)
                pygame.draw.line(h, c, (20 - dx, 0), (20 - dx, 564))
                pygame.draw.line(h, c, (20 + dx, 0), (20 + dx, 564))
            cache[col] = h
        return cache[col]

    def centrer_neon(self, ecran, txt, taille, couleur, y, k=1.0, x=None):
        img = R.texte_neon(txt, taille, couleur)
        cx = L // 2 if x is None else x
        R.blit_add(ecran, img, (cx - img.get_width() // 2, y - img.get_height() // 2), k)

    def dessiner_banniere(self, ecran):
        if not self.banniere:
            return
        titre, sous, col, t, d = self.banniere
        k = min(1.0, t / 0.25, (d - t) / 0.4)
        decal = (1 - min(1.0, t / 0.25)) * 40
        self.centrer_neon(ecran, titre, 76, col, int(300 - decal), k)
        if sous and k > 0.3:
            img = R.texte(sous, 26, R.BLANC)
            img.set_alpha(int(255 * k))
            ecran.blit(img, (L // 2 - img.get_width() // 2, 352))
            img.set_alpha(None)

    # ---------- HUD en partie ----------
    def hud_jeu(self, ecran):
        ecran.blit(R.texte("SCORE", 16, R.GRIS), (24, 12))
        R.blit_add(ecran, R.texte_neon(f"{self.score:,}".replace(",", " "), 40, R.CYAN), (6, 14))
        if self.combo >= 2 and self.combo_t > 0:
            mult = min(5, 1 + self.combo // 3)
            ecran.blit(R.texte(f"COMBO {self.combo}   x{mult}", 20, R.JAUNE), (24, 76))
            pygame.draw.rect(ecran, R.assombrir(R.JAUNE, 0.3), (24, 102, 170, 5), border_radius=3)
            pygame.draw.rect(ecran, R.JAUNE, (24, 102, int(170 * self.combo_t / DUREE_COMBO), 5), border_radius=3)

        self.centrer_neon(ecran, f"VAGUE {self.vague}", 28, R.VIOLET, 30)
        avance = self.tues_vague / max(1, self.total_vague)
        pygame.draw.rect(ecran, (40, 30, 70), (L // 2 - 110, 58, 220, 6), border_radius=3)
        pygame.draw.rect(ecran, R.VIOLET, (L // 2 - 110, 58, int(220 * avance), 6), border_radius=3)

        for i in range(3):  # vies
            x, y = L - 40 - i * 44, 32
            pts = R.polygone(x, y, 15, 6, math.pi / 6)
            if i < self.vies:
                R.blit_glow(ecran, (x, y), 34, R.ROSE, 0.45)
                pygame.draw.polygon(ecran, R.assombrir(R.ROSE, 0.5), pts)
                pygame.draw.polygon(ecran, R.ROSE, pts, 2)
            else:
                pygame.draw.polygon(ecran, (60, 50, 80), pts, 2)

        x0, y0 = L - 262, 66  # jauge tonnerre
        pret = self.tonnerre_pret
        pulse = 0.8 + 0.2 * math.sin(self.t * 8)
        ecran.blit(R.texte("TONNERRE", 15, R.JAUNE if pret else R.GRIS), (x0, y0))
        for k in range(CHARGE_MAX):
            r = pygame.Rect(x0 + 90 + k * 17, y0 + 3, 13, 11)
            plein = k < self.charge
            couleur = R.assombrir(R.JAUNE, pulse) if pret else (R.JAUNE if plein else (55, 50, 40))
            pygame.draw.rect(ecran, couleur, r, 0 if plein else 1, border_radius=2)
        if pret:
            self.centrer_neon(ecran, "DIS « TONNERRE » !", 24, R.JAUNE, y0 + 40, pulse, x=L - 150)

    # ---------- Menu ----------
    def hud_menu(self, ecran):
        flotte = math.sin(self.t * 1.5) * 5
        self.centrer_neon(ecran, "MOTS DE", 44, R.CYAN, int(92 + flotte))
        self.centrer_neon(ecran, "POUVOIR", 112, R.ROSE, int(170 + flotte))
        self.centrer(ecran, "Prononce le mot au-dessus d'un ennemi pour le pulvériser.", 23, R.BLANC, 246)
        regles = [
            (R.CYAN, "Parle dans ton micro — ou tape le mot puis Entrée"),
            (R.JAUNE, "Enchaîne les ennemis : combo jusqu'à x5"),
            (R.VERT, "Jauge pleine ? Dis « TONNERRE » et tout explose"),
            (R.ROUGE, "Toutes les 5 vagues : un boss à plusieurs mots"),
        ]
        for k, (c, txt) in enumerate(regles):
            y = 345 + k * 46
            pygame.draw.polygon(ecran, c, R.polygone(300, y + 13, 8, 4, self.t + k))
            ecran.blit(R.texte(txt, 21, (210, 215, 235)), (322, y))
        if self.record:
            ecran.blit(R.texte(f"RECORD  {self.record:,}".replace(",", " "), 20, R.JAUNE), (300, 545))
        k = 0.85 + 0.15 * math.sin(self.t * 4)
        self.centrer_neon(ecran, "Dis « DÉCOLLAGE »", 30, R.ORANGE, 548, k, x=1050)
        self.centrer(ecran, "ou appuie sur Entrée", 18, R.GRIS, 574, x=1050)
        ecran.blit(R.texte("F11 : plein écran   ·   Échap : quitter", 15, R.GRIS), (L - 300, 630))

    # ---------- Fin de partie ----------
    def hud_fin(self, ecran):
        self.centrer_neon(ecran, "FIN DE PARTIE", 76, R.ROSE, 95)
        self.centrer_neon(ecran, f"{self.score:,}".replace(",", " "), 64, R.CYAN, 200)
        if self.nouveau_record:
            self.centrer_neon(ecran, "NOUVEAU RECORD !", 28, R.JAUNE, 262, 0.85 + 0.15 * math.sin(self.t * 6))
        else:
            self.centrer(ecran, f"Record : {self.record:,}".replace(",", " "), 22, R.GRIS, 250)
        precision = f"{100 * self.reussis // self.essais} %" if self.essais else "—"
        stats = [("Vague atteinte", str(self.vague)), ("Ennemis détruits", str(self.tues)),
                 ("Meilleur combo", str(self.meilleur_combo)), ("Mots compris", precision)]
        for k, (nom, val) in enumerate(stats):
            y = 340 + k * 50
            ecran.blit(R.texte(nom, 22, R.GRIS), (240, y))
            v = R.texte(val, 26, R.BLANC)
            ecran.blit(v, (560 - v.get_width(), y - 2))
            pygame.draw.line(ecran, (40, 40, 70), (240, y + 36), (560, y + 36), 1)
        k = 0.85 + 0.15 * math.sin(self.t * 4)
        self.centrer_neon(ecran, "Dis « REJOUER »", 30, R.ORANGE, 555, k, x=960)
        self.centrer(ecran, "ou appuie sur Entrée", 18, R.GRIS, 581, x=960)
        ecran.blit(R.texte("Échap : menu", 15, R.GRIS), (L - 140, 630))

    # ---------- Panneau du bas : micro + clavier ----------
    def _fabriquer_panneau(self):
        p = pygame.Surface((L - 24, 50), pygame.SRCALPHA)
        pygame.draw.rect(p, (10, 10, 28, 200), p.get_rect(), border_radius=14)
        pygame.draw.rect(p, (60, 60, 110, 160), p.get_rect(), 1, border_radius=14)
        return p

    def etat_voix(self):
        ec = self.ecouteur
        if ec is None:
            return "Voix désactivée — joue au clavier", R.GRIS
        if ec.etat == "chargement":
            return "Chargement de l'IA vocale" + "." * (1 + int(self.t * 3) % 3), R.ORANGE
        if ec.etat == "calibrage":
            return "Silence ! Je calibre le micro...", R.JAUNE
        if ec.etat == "erreur":
            return f"Voix indisponible ({ec.erreur})", R.ROUGE
        if self.pause:
            return "Micro en pause", R.GRIS
        if ec.en_cours:
            return "Je réfléchis...", R.VIOLET
        if ec.parle:
            return "Je t'écoute...", R.VERT
        return "Parle !", R.CYAN

    def panneau_voix(self, ecran):
        y0 = H - 62
        ecran.blit(self.panneau, (12, y0))
        cy = y0 + 25
        txt, col = self.etat_voix()
        # icone micro
        pygame.draw.rect(ecran, col, (34, cy - 13, 12, 19), border_radius=6)
        pygame.draw.arc(ecran, col, (29, cy - 9, 22, 20), math.pi, 2 * math.pi, 2)
        pygame.draw.line(ecran, col, (40, cy + 11), (40, cy + 15), 2)
        # barres de volume
        niv = self.niveau_micro if (self.ecouteur and self.ecouteur.etat == "pret") else 0
        for k in range(7):
            h = 3 + int(26 * niv * (0.55 + 0.45 * math.sin(self.t * 17 + k * 1.3) ** 2))
            pygame.draw.rect(ecran, col if h > 4 else (50, 50, 80), (62 + k * 6, cy - h // 2, 4, h), border_radius=2)
        ecran.blit(R.texte(txt, 18, col), (112, cy - 11))

        # derniers mots entendus
        x = 470
        for k, (mot, ok, age) in enumerate(self.entendus[:2]):
            if age > 5:
                continue
            c = (R.VERT if ok else R.ROUGE) if k == 0 else R.GRIS
            court = mot if len(mot) <= 26 else mot[:25] + "…"
            img = R.texte(f"« {court} »", 18 if k == 0 else 15, c)
            ecran.blit(img, (x + 18, cy - img.get_height() // 2))
            if ok:
                pygame.draw.lines(ecran, c, False, [(x, cy), (x + 5, cy + 5), (x + 13, cy - 6)], 3)
            else:
                pygame.draw.line(ecran, c, (x + 1, cy - 6), (x + 11, cy + 5), 3)
                pygame.draw.line(ecran, c, (x + 11, cy - 6), (x + 1, cy + 5), 3)
            x += img.get_width() + 46

        # saisie clavier
        bx = L - 330
        pygame.draw.rect(ecran, (20, 20, 45), (bx, cy - 16, 300, 32), border_radius=9)
        pygame.draw.rect(ecran, R.CYAN if self.saisie else (60, 60, 100), (bx, cy - 16, 300, 32), 1, border_radius=9)
        if self.saisie:
            img = R.texte(self.saisie, 20, R.BLANC)
            ecran.blit(img, (bx + 12, cy - img.get_height() // 2))
            if int(self.t * 2.5) % 2 == 0:
                cx = bx + 14 + img.get_width()
                pygame.draw.line(ecran, R.CYAN, (cx, cy - 10), (cx, cy + 10), 2)
        else:
            img = R.texte("ou tape un mot + Entrée", 17, R.GRIS)
            ecran.blit(img, (bx + 12, cy - img.get_height() // 2))


# ======================================================================
def main():
    modele = MODELE_VOIX
    for a in sys.argv[1:]:
        if a.startswith("--modele="):
            modele = a.split("=", 1)[1]
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    pygame.display.set_caption("Mots de Pouvoir")
    drapeaux = pygame.SCALED | pygame.RESIZABLE
    try:
        ecran = pygame.display.set_mode((L, H), drapeaux, vsync=1)
    except pygame.error:
        ecran = pygame.display.set_mode((L, H), drapeaux)
    pygame.key.start_text_input()
    jeu = Jeu(ecran, voix="--sans-voix" not in sys.argv, modele=modele)
    horloge = pygame.time.Clock()
    while True:
        dt = min(0.05, horloge.tick(60) / 1000)
        if not jeu.evenements(pygame.event.get()):
            break
        jeu.update(dt)
        jeu.dessiner()
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
