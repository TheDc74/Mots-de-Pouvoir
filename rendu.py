"""
rendu.py — tout ce qui sert a dessiner : couleurs, lueurs neon, textes, etoiles, particules.

Astuce perf : les lueurs (glow) sont calculees UNE fois puis gardees en cache,
et on les colle en mode "addition de lumiere" (BLEND_RGB_ADD), ce qui ne coute presque rien.
"""

import math
import random
import pygame

LARGEUR, HAUTEUR = 1280, 720

# ---------- Palette neon ----------
CYAN = (40, 230, 255)
ROSE = (255, 60, 170)
VIOLET = (170, 90, 255)
ORANGE = (255, 150, 40)
ROUGE = (255, 50, 70)
JAUNE = (255, 225, 60)
VERT = (60, 255, 150)
BLANC = (245, 248, 255)
GRIS = (120, 130, 160)
NUIT = (6, 6, 18)


def mix(a, b, t):
    """Melange deux couleurs (t=0 -> a, t=1 -> b)."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def assombrir(c, k):
    return tuple(int(v * k) for v in c)


def eclaircir(c, k):
    return mix(c, (255, 255, 255), k)


def polygone(x, y, r, cotes, angle):
    """Points d'un polygone regulier (triangle, carre, hexagone...)."""
    return [(x + math.cos(angle + i * 2 * math.pi / cotes) * r,
             y + math.sin(angle + i * 2 * math.pi / cotes) * r) for i in range(cotes)]


def ease_out_back(t):
    """Courbe d'animation qui depasse un peu puis revient (effet 'pop')."""
    c = 1.7
    t -= 1
    return 1 + (c + 1) * t ** 3 + c * t ** 2


# ---------- Lueurs (glow) ----------
_cache_glow = {}


def glow(rayon, couleur, intensite=0.6):
    rayon = max(4, int(rayon) // 4 * 4)  # arrondi -> moins de versions en cache
    cle = (rayon, couleur, intensite)
    s = _cache_glow.get(cle)
    if s is None:
        s = pygame.Surface((rayon * 2, rayon * 2))
        s.fill((0, 0, 0))
        etapes = min(40, max(8, rayon // 2))
        for i in range(etapes):
            t = i / etapes                      # 0 = bord, 1 = centre
            k = (t ** 2.2) * intensite
            pygame.draw.circle(s, tuple(min(255, int(v * k)) for v in couleur),
                               (rayon, rayon), max(1, int(rayon * (1 - t))))
        _cache_glow[cle] = s
    return s


def blit_glow(surf, pos, rayon, couleur, intensite=0.6):
    g = glow(rayon, couleur, intensite)
    r = g.get_width() // 2
    surf.blit(g, (pos[0] - r, pos[1] - r), special_flags=pygame.BLEND_RGB_ADD)


def blit_add(surf, img, pos, k=1.0):
    """Colle une image en mode lumiere, avec un fondu k entre 0 et 1."""
    if k <= 0.01:
        return
    if k < 0.99:
        img = img.copy()
        v = int(255 * k)
        img.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
    surf.blit(img, pos, special_flags=pygame.BLEND_RGB_ADD)


# ---------- Textes ----------
_polices = {}
_cache_textes = {}


def police(taille):
    f = _polices.get(taille)
    if f is None:
        f = pygame.font.SysFont("bahnschrift,segoeui,arial", taille, bold=True)
        _polices[taille] = f
    return f


def _memo(cle, fabrique):
    s = _cache_textes.get(cle)
    if s is None:
        if len(_cache_textes) > 600:
            _cache_textes.clear()
        s = _cache_textes[cle] = fabrique()
    return s


def texte(txt, taille, couleur=BLANC):
    return _memo(("t", txt, taille, couleur), lambda: police(taille).render(txt, True, couleur))


def texte_neon(txt, taille, couleur):
    """Texte lumineux (halo flou + coeur clair). A coller avec blit_add."""
    def fab():
        f = police(taille)
        pad = max(8, taille // 2)
        base = f.render(txt, True, couleur, (0, 0, 0))
        w, h = base.get_width() + pad * 2, base.get_height() + pad * 2
        halo = pygame.Surface((w, h))
        halo.fill((0, 0, 0))
        halo.blit(base, (pad, pad))
        petit = pygame.transform.smoothscale(halo, (max(1, w // 7), max(1, h // 7)))
        flou = pygame.transform.smoothscale(petit, (w, h))
        s = pygame.Surface((w, h))
        s.fill((0, 0, 0))
        s.blit(flou, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        s.blit(flou, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        s.blit(f.render(txt, True, eclaircir(couleur, 0.55), (0, 0, 0)), (pad, pad),
               special_flags=pygame.BLEND_RGB_ADD)
        return s
    return _memo(("n", txt, taille, couleur), fab)


def etiquette(mot, couleur, n_tape=0, danger=False):
    """La bulle avec le mot au-dessus d'un ennemi."""
    def fab():
        f = police(26)
        deb = f.render(mot[:n_tape], True, JAUNE) if n_tape else None
        fin = f.render(mot[n_tape:], True, BLANC)
        w_txt = (deb.get_width() if deb else 0) + fin.get_width()
        h = f.get_height() + 8
        w = w_txt + 30
        s = pygame.Surface((w, h + 8), pygame.SRCALPHA)
        bord = ROUGE if danger else couleur
        rect = pygame.Rect(0, 0, w, h)
        pygame.draw.rect(s, (8, 8, 24, 225), rect, border_radius=h // 2)
        pygame.draw.rect(s, bord, rect, 2, border_radius=h // 2)
        pygame.draw.polygon(s, bord, [(w // 2 - 7, h - 1), (w // 2 + 7, h - 1), (w // 2, h + 7)])
        x = 15
        if deb:
            s.blit(deb, (x, 4))
            x += deb.get_width()
        s.blit(fin, (x, 4))
        return s
    return _memo(("e", mot, couleur, n_tape, danger), fab)


# ---------- Fond ----------
def creer_fond():
    """Degrade + nebuleuses + vignette, calcule une seule fois au demarrage."""
    fond = pygame.Surface((LARGEUR, HAUTEUR))
    for y in range(HAUTEUR):
        t = y / HAUTEUR
        pygame.draw.line(fond, mix((8, 6, 26), (18, 6, 32), t), (0, y), (LARGEUR, y))
    rnd = random.Random(7)
    for couleur, n in ((VIOLET, 4), (CYAN, 2), (ROSE, 3)):
        for _ in range(n):
            pos = (rnd.randint(0, LARGEUR), rnd.randint(0, HAUTEUR))
            blit_glow(fond, pos, rnd.randint(180, 340), couleur, 0.10)
    vignette = pygame.Surface((LARGEUR, HAUTEUR))
    vignette.fill((70, 70, 70))
    v = pygame.Surface((LARGEUR + 400, LARGEUR + 400))
    v.fill((0, 0, 0))
    r = (LARGEUR + 400) // 2
    for i in range(40):
        t = i / 40
        k = int(185 * min(1, t * 1.6))
        pygame.draw.circle(v, (k, k, k), (r, r), int(r * (1 - t)))
    vignette.blit(v, (LARGEUR // 2 - r, HAUTEUR // 2 - r), special_flags=pygame.BLEND_RGB_ADD)
    fond.blit(vignette, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    return fond


class Etoiles:
    """Champ d'etoiles en 3 couches qui defilent (effet de profondeur)."""

    def __init__(self, n=170):
        self.e = []
        for _ in range(n):
            couche = random.choice((0, 0, 0, 1, 1, 2))
            self.e.append([random.uniform(0, LARGEUR), random.uniform(0, HAUTEUR), couche,
                           random.uniform(0, 6.28)])
        self.t = 0

    def update(self, dt, vitesse=1.0):
        self.t += dt
        for e in self.e:
            e[0] -= (12, 32, 80)[e[2]] * dt * vitesse
            if e[0] < 0:
                e[0] += LARGEUR
                e[1] = random.uniform(0, HAUTEUR)

    def draw(self, surf):
        for x, y, c, ph in self.e:
            b = 0.55 + 0.45 * math.sin(self.t * 2 + ph)
            v = int((70, 130, 220)[c] * b)
            taille = (1, 2, 2)[c]
            surf.fill((v, v, min(255, v + 30)), (int(x), int(y), taille, taille))


# ---------- Particules ----------
class Particules:
    """Etincelles (traits) et points lumineux. Stockees en listes pour aller vite."""

    MAX = 450

    def __init__(self):
        self.p = []

    def ajouter(self, x, y, couleur, n, vit=(120, 520), vie=(0.3, 0.8), taille=(2, 4), genre=0,
                direction=None, dispersion=math.pi):
        for _ in range(n):
            a = (direction if direction is not None else 0) + random.uniform(-dispersion, dispersion)
            v = random.uniform(*vit)
            duree = random.uniform(*vie)
            self.p.append([x, y, math.cos(a) * v, math.sin(a) * v, duree, duree,
                           random.uniform(*taille), couleur, genre])
        if len(self.p) > self.MAX:
            del self.p[:len(self.p) - self.MAX]

    def update(self, dt):
        frein = max(0.0, 1 - 2.2 * dt)
        vivantes = []
        for p in self.p:
            p[4] -= dt
            if p[4] > 0:
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[2] *= frein
                p[3] *= frein
                vivantes.append(p)
        self.p = vivantes

    def draw(self, surf):
        line, circle = pygame.draw.line, pygame.draw.circle
        for x, y, vx, vy, vie, vmax, taille, c, genre in self.p:
            k = vie / vmax
            col = (int(c[0] * k), int(c[1] * k), int(c[2] * k))
            if genre == 0:
                line(surf, col, (x, y), (x - vx * 0.045, y - vy * 0.045), max(1, int(taille * k + 0.5)))
            else:
                circle(surf, col, (int(x), int(y)), max(1, int(taille * k)))


class Anneaux:
    """Ondes de choc circulaires."""

    def __init__(self):
        self.a = []

    def ajouter(self, x, y, couleur, rmax=90, duree=0.45, largeur=5):
        self.a.append([x, y, rmax, duree, duree, couleur, largeur])

    def update(self, dt):
        for a in self.a:
            a[3] -= dt
        self.a = [a for a in self.a if a[3] > 0]

    def draw(self, surf):
        for x, y, rmax, vie, vmax, c, larg in self.a:
            k = vie / vmax
            r = int(rmax * (1 - k ** 2))
            if r > 2:
                pygame.draw.circle(surf, assombrir(c, k), (int(x), int(y)), r, max(1, int(larg * k + 0.5)))


def eclair_points(x1, y1, x2, y2, segments=12, ecart=28):
    """Ligne brisee aleatoire (pour les eclairs)."""
    pts = [(x1, y1)]
    for i in range(1, segments):
        t = i / segments
        pts.append((x1 + (x2 - x1) * t + random.uniform(-ecart, ecart), y1 + (y2 - y1) * t))
    pts.append((x2, y2))
    return pts
