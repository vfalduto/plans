"""Vue Projection du salon/aménagement : pour chaque position possible du vidéoprojecteur XGIMI Elfin Flip 4K, le plus
grand écran que le mur sud accepte, dessiné sur la coupe D-D (regard vers le sud) avec le faisceau.

Le calcul (`calcul`) cherche, pour une image 16/9 centrée sur le canapé, bas à `ECRAN["bas"]`, haut sous la poutre :
le rapport de projection (zoom optique) et la visée (lacet, tangage) qui la contiennent dans le cadre brut du
projecteur en utilisant le plus de pixels possible. La part de la puce gardée après correction trapézoïdale (aire de
l'image utile ramenée dans le plan image du projecteur) dit ce que coûte la correction : les pixels et la lumière
perdus. Le décalage vertical n'est publié nulle part ; un propriétaire relève qu'à plat le bas de l'image est à peu
près à la hauteur du projecteur : le calcul prend le bas du cadre brut sur l'axe de l'objectif (le haut s'il est monté
à l'envers), l'objectif à `OBJECTIF` au-dessus de son support ; la fiche donne la source et la sensibilité (±12).
"""
import hashlib
import inspect
import json
import math
from functools import cache
from pathlib import Path

from commun.blocs import fiche_position
from commun.modele import Element, Vue
from pieces.salon import piece
from pieces.salon.amenagement import dessins
from pieces.salon.amenagement import document as M
from pieces.salon.dessin import cote_h, f, rect, text
from pieces.salon.meubles import cote

# fiche ProjectorCentral (https://www.projectorcentral.com/xgimi-elfin_flip_4k.htm), lue le 30/11/2026
PROJECTEUR = dict(nom="XGIMI Elfin Flip 4K", rapport=(0.98, 1.30), lumens=1600, l=24.5, h=25.4, p=7.8,
                  source="https://www.projectorcentral.com/xgimi-elfin_flip_4k.htm")
# fiche Son-Vidéo (caractéristiques XGIMI en français), lue le 30/11/2026
SON_VIDEO = "https://www.son-video.com/article/television-videoprojection-videoprojecteurs/xgimi/elfin-flip-laser-ultra-hd-4k"
PRIX = (749, 999)                  # € : Black Friday, prix habituel
LATERAL_MAX = 40                   # ° de projection latérale au plus pour la correction automatique du trapèze (note 3)
DIAGONALE_CONSEILLEE = (60, 150)   # pouces : image de 40″ à 200″, qualité optimale de 60″ à 150″ (note 4)
# Distances recommandées du centre d'aide XGIMI (« What is the recommended projection distance of the Elfin Flip 4K? »,
# tableau en image, relevé par le client le 30/11/2026) : diagonale en pouces → (distance min, max) en m. Elles donnent
# distance / largeur 16/9 = 0,985 → 1,30, le rapport de la fiche (test_salon_projection le vérifie).
DISTANCES_XGIMI = {100: (2.18, 2.88), 110: (2.40, 3.17), 120: (2.62, 3.46), 130: (2.84, 3.75), 140: (3.05, 4.04),
                   150: (3.27, 4.33)}
OBJECTIF = 8          # hauteur de l'objectif au-dessus du support (supposée, pied orientable compris)
GAIN = 1.0            # mur blanc mat : gain ≈ 1 (le blanc chaud des murs renvoie un peu moins)
MARGE_POUTRE = 5      # haut de l'image sous le dessous de la poutre
LARGEUR_MAX = 260     # (231,7 − 5 − 80) × 16/9 = 260,8
CENTRE = (M.ECRAN["x0"] + M.ECRAN["x1"]) / 2   # centre du canapé
BAS = M.ECRAN["bas"]

_PLANTE = next(b for b in M.DECO if b.nom == "plante_sud")

# (k, bouton, titre, objectif (x, y, z), monté à l'envers, remarques)
_e, _mo = M.ENFILADE, M.MONTANTS
# Le premier champ sert d'adresse (#projection?k=…) : jamais l'id d'un meuble du plan (#plan?k=…), site.js les confondrait.
POSITIONS = (
    ("plafond", "Plafond", "Au plafond, au-dessus du canapé (position du plan)", (CENTRE, M.PROJECTEUR["cy"] + 12.5, BAS + LARGEUR_MAX * 9 / 16),
     True, "Monté à l'envers, sans correction. La fiche prévoit la projection « plafond avant » : il se suspend "
           "par le pas de vis 1/4\" du pied. Le faisceau passe au-dessus des têtes, du canapé jusqu'au mur."),
    ("sur-canape", "Tablette canapé", "Sur une tablette au-dessus du canapé, mur nord, à 127",
     (CENTRE, 12, 127 + OBJECTIF), False,
     "Tablette de 30 de profondeur à 127, 44 au-dessus du dossier. Au droit des têtes (≈ 30 du mur), le bas du "
     "faisceau passe vers 126 : une personne grande assise au fond peut l'effleurer."),
    ("appoint", "Table d'appoint", "Sur une table d'appoint à 60, contre l'accoudoir est du canapé",
     (M.CANAPE["x1"] + 17, 50, 60 + OBJECTIF), False,
     "À la place du lampadaire. Le faisceau traverse le passage entre le canapé et le meuble bas, à hauteur de "
     "corps : toute personne qui passe fait une ombre."),
    ("sur-enfilade", "Enfilade", "Sur l'enfilade, bout nord, tourné vers le mur sud",
     (35, _e["y0"] + 6, _e["z1"] + OBJECTIF), False,
     "Le faisceau passe sous la tablette 122 et frôle le bout ouest du canapé. Il coupe l'allée de 60 devant "
     "l'enfilade et l'arrivée par le passage."),
    ("t122", "Tablette 122", "Sur la tablette 122, bout nord", (16, 12, 122 + OBJECTIF), False,
     "Vider la tablette sur ≈ 50 devant le projecteur (livres, objets). Le faisceau coupe l'allée et l'arrivée par "
     "le passage."),
    ("t157", "Tablette 157", "Sur la tablette 157, bout nord", (16, 66, 157 + OBJECTIF), False,
     "La tablette commence à y 61,8. Inclinaison forte vers le bas : la correction cumule biais et tangage."),
    ("t192", "Tablette 192", "Sur la tablette 192, bout nord", (16, 12, 192 + OBJECTIF), False,
     "La plus haute : inclinaison de plus de 20° vers le bas, en plus du biais."),
)


# ------------------------------------------------------------------ calcul
def _repere(lacet, tangage):
    """Avant, côté, haut du projecteur ; lacet > 0 vers l'est (x+), tangage > 0 vers le haut ; y vers le sud."""
    cl, sl, ct, st = math.cos(lacet), math.sin(lacet), math.cos(tangage), math.sin(tangage)
    return (sl * ct, cl * ct, st), (cl, -sl, 0.0), (-sl * st, -cl * st, ct)


def _dans_image(o, rep, p):
    """Le point `p` du mur dans le plan image du projecteur (côté, haut), à distance 1 devant l'objectif."""
    av, co, ha = rep
    d = (p[0] - o[0], p[1] - o[1], p[2] - o[2])
    a = d[0] * av[0] + d[1] * av[1] + d[2] * av[2]
    return (d[0] * co[0] + d[1] * co[1] + d[2] * co[2]) / a, (d[0] * ha[0] + d[1] * ha[1] + d[2] * ha[2]) / a


def _sur_mur(o, rep, s, t):
    """Le rayon (côté s, haut t) du projecteur, sur le mur sud : (x, z)."""
    av, co, ha = rep
    d = [av[i] + s * co[i] + t * ha[i] for i in range(3)]
    k = (piece.P - o[1]) / d[1]
    return o[0] + k * d[0], o[2] + k * d[2]


def _aire(q):
    return abs(sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))) / 2


def _coins(largeur):
    h = largeur * 9 / 16
    x0, x1 = CENTRE - largeur / 2, CENTRE + largeur / 2
    return [(x0, piece.P, BAS), (x1, piece.P, BAS), (x1, piece.P, BAS + h), (x0, piece.P, BAS + h)]


def _visee(o, envers, rapport, largeur, lacets, tangages):
    """La meilleure visée parmi celles données : (part de la puce, lacet, tangage) ou None."""
    w = 1 / rapport
    h = w * 9 / 16
    t0, t1 = (-h, 0) if envers else (0, h)
    coins = _coins(largeur)
    meilleure = None
    for la in lacets:
        for ta in tangages:
            rep = _repere(math.radians(la), math.radians(ta))
            if any((p[0] - o[0]) * rep[0][0] + (p[1] - o[1]) * rep[0][1] + (p[2] - o[2]) * rep[0][2] <= 0 for p in coins):
                continue
            q = [_dans_image(o, rep, p) for p in coins]
            if all(-w / 2 <= s <= w / 2 and t0 <= t <= t1 for s, t in q):
                part = _aire(q) / (w * h)
                if meilleure is None or part > meilleure[0]:
                    meilleure = (part, la, ta)
    return meilleure


def _pas(c, demi, pas):
    n = round(demi / pas)
    return [c + i * pas for i in range(-n, n + 1)]


MEMOIRE = Path(__file__).resolve().parents[3] / "cache" / "projection"   # hors de git


@cache
def calcul(k: str) -> dict:
    """`_calculer`, gardé d'une construction à l'autre : le calcul prend plus de la moitié du temps de construction du site.
    Le nom du fichier porte l'empreinte de tout ce que le calcul lit, son code compris : une cote changée le refait."""
    _, _, _, o, envers, _ = next(p for p in POSITIONS if p[0] == k)
    entree = [o, envers, PROJECTEUR["rapport"], PROJECTEUR["lumens"], GAIN, LARGEUR_MAX, CENTRE, BAS, piece.P]
    entree += [inspect.getsource(fn) for fn in (_repere, _dans_image, _sur_mur, _aire, _coins, _visee, _pas, _calculer)]
    fichier = MEMOIRE / f"{k}-{hashlib.sha256(json.dumps(entree).encode()).hexdigest()[:16]}.json"
    try:
        c = json.loads(fichier.read_text())
    except (OSError, json.JSONDecodeError):
        c = _calculer(k)
        MEMOIRE.mkdir(parents=True, exist_ok=True)
        for ancien in MEMOIRE.glob(f"{k}-*.json"):
            ancien.unlink(missing_ok=True)
        fichier.write_text(json.dumps(c))
    return dict(c, objectif=tuple(c["objectif"]), brut=[tuple(p) for p in c["brut"]])


def _calculer(k: str) -> dict:
    """Le plus grand écran (largeur par pas de 5, au plus LARGEUR_MAX) et la visée qui garde le plus de pixels."""
    _, _, _, o, envers, _ = next(p for p in POSITIONS if p[0] == k)
    rapports = [round(PROJECTEUR["rapport"][1] - i * 0.01, 2)
                for i in range(round((PROJECTEUR["rapport"][1] - PROJECTEUR["rapport"][0]) / 0.01) + 1)]
    for largeur in range(LARGEUR_MAX, 100, -5):
        cx, cz = CENTRE, BAS + largeur * 9 / 32
        la0 = math.degrees(math.atan2(cx - o[0], piece.P - o[1]))
        ta0 = math.degrees(math.atan2(cz - o[2], math.hypot(cx - o[0], piece.P - o[1])))
        meilleur = None
        for r in rapports:
            v = _visee(o, envers, r, largeur, _pas(round(la0), 30, 1), _pas(round(ta0), 30, 1))
            if v:
                v = _visee(o, envers, r, largeur, _pas(v[1], 1, 0.1), _pas(v[2], 1, 0.1))
                if meilleur is None or v[0] > meilleur[1][0]:
                    meilleur = (r, v)
        if meilleur:
            r, (part, la, ta) = meilleur
            rep = _repere(math.radians(la), math.radians(ta))
            w = 1 / r
            h = w * 9 / 16
            t0, t1 = (-h, 0) if envers else (0, h)
            brut = [_sur_mur(o, rep, s, t) for s, t in ((-w / 2, t0), (w / 2, t0), (w / 2, t1), (-w / 2, t1))]
            haut = largeur * 9 / 16
            nits = PROJECTEUR["lumens"] * part * GAIN / (math.pi * largeur * haut / 1e4)
            return dict(k=k, objectif=o, envers=envers, largeur=largeur, hauteur=haut, rapport=r, part=part,
                        lacet=la, tangage=ta, brut=brut, nits=nits, distance=piece.P - o[1],
                        pouces=math.hypot(largeur, haut) / 2.54)
    raise ValueError(f"projection {k} : aucun écran possible")


# ------------------------------------------------------------------ dessin
def _enveloppe(points):
    """Enveloppe convexe (chaîne monotone)."""
    pts = sorted(set(points))

    def croix(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    bas, haut = [], []
    for p in pts:
        while len(bas) >= 2 and croix(bas[-2], bas[-1], p) <= 0:
            bas.pop()
        bas.append(p)
    for p in reversed(pts):
        while len(haut) >= 2 and croix(haut[-2], haut[-1], p) <= 0:
            haut.pop()
        haut.append(p)
    return bas[:-1] + haut[:-1]


def _points(pts):
    return " ".join(f"{f(x)},{f(y)}" for x, y in pts)


def scene(k: str) -> str:
    c = calcul(k)
    o, L, H = c["objectif"], c["largeur"], c["hauteur"]
    haut = BAS + H

    def extra(X):
        u0, u1 = sorted((X(CENTRE - L / 2), X(CENTRE + L / 2)))
        lentille = (X(o[0]), -o[2])
        coins = [(u0, -BAS), (u1, -BAS), (u1, -haut), (u0, -haut)]
        brut = [(X(x), -z) for x, z in c["brut"]]
        # le faisceau éclaire tout le cadre brut (trapèze) ; la correction n'en garde que le rectangle, le reste est noir
        r = [f'<polygon class="faisc" points="{_points(_enveloppe([lentille] + brut))}"/>',
             f'<polygon class="cadreb" points="{_points(brut)}"/>',
             rect(u0, -haut, u1, -BAS, "ecr")]
        r += [f'<line class="rayon" x1="{f(lentille[0])}" y1="{f(lentille[1])}" x2="{f(x)}" y2="{f(y)}"/>'
              for x, y in brut]
        hb = min(brut, key=lambda p: p[1])          # coin le plus haut du trapèze
        r.append(text(hb[0], hb[1] - 3, "avant correction (trapèze)", "lblt"))
        r.append(text(u0 + 4, -haut + 9, "après correction", "lbla", "start"))
        pl, ph = PROJECTEUR["l"], 10
        r.append(rect(lentille[0] - pl / 2, lentille[1] - (0 if c["envers"] else ph) - 2,
                      lentille[0] + pl / 2, lentille[1] + (ph if c["envers"] else 0) - 2, "projx"))
        r.append(f'<circle class="lentille" cx="{f(lentille[0])}" cy="{f(lentille[1])}" r="2.2"/>')
        dy = 14 if c["envers"] else -14
        r.append(text(lentille[0], lentille[1] + dy + (4 if dy > 0 else 0),
                      f'projecteur à {cote(c["distance"])} du mur, h {cote(o[2])}', "lblp"))
        r.append(cote_h(u0, u1, -haut - 6, f'image {L} × {cote(H)} (≈ {c["pouces"]:.0f}″)'))
        r.append(text((u0 + u1) / 2, -(BAS + H / 2) - 4, f'{c["part"] * 100:.0f} % de la puce', "lblq"))
        r.append(text((u0 + u1) / 2, -(BAS + H / 2) + 8, f'rapport {cote(c["rapport"], 2)}, ≈ {c["nits"]:.0f} nits',
                      "lblr"))
        return r

    aria = (f'Coupe D-D, mur sud, projecteur {next(p[2] for p in POSITIONS if p[0] == k).lower()} : image {L} × '
            f'{cote(H)}, {c["part"] * 100:.0f} % de la puce utilisée.')
    return dessins.coupe_svg(dessins.COUPE_D, "sud", -20, M.L + 20,
                             [BAS, round(haut, 1)], aria, extra=extra, sauf=("projection",))


def fiche(k: str) -> str:
    c = calcul(k)
    _, _, _, o, _, remarque = next(p for p in POSITIONS if p[0] == k)
    lignes = [
        ("Objectif", f'x {cote(o[0])}, y {cote(o[1])}, h {cote(o[2])}'),
        ("Distance au mur", cote(c["distance"])),
        ("Image", f'{c["largeur"]} × {cote(c["hauteur"])} (≈ {c["pouces"]:.0f}″, conseillé {DIAGONALE_CONSEILLEE[0]}″ '
                  f'à {DIAGONALE_CONSEILLEE[1]}″), bas à {cote(BAS)}, haut à {cote(BAS + c["hauteur"])}'),
        ("Zoom optique", f'rapport {cote(c["rapport"], 2)} (plage {cote(PROJECTEUR["rapport"][0], 2)} → '
                         f'{cote(PROJECTEUR["rapport"][1], 2)})'),
        ("Visée", f'biais {abs(c["lacet"]):.0f}° ({LATERAL_MAX}° au plus pour la correction automatique), '
                  f'inclinaison {abs(c["tangage"]):.0f}°'
                  + (" vers le bas" if c["tangage"] < -0.5 else " vers le haut" if c["tangage"] > 0.5 else "")),
        ("Puce utilisée", f'{c["part"] * 100:.0f} % (≈ {8.3 * c["part"]:.1f} des 8,3 millions de pixels)'),
        ("Luminosité", f'≈ {c["nits"]:.0f} nits sur un mur blanc mat, au plus (lumens mesurés en mode Performance)'),
    ]
    corps = "".join(f"<p><b>{a}</b> : {b}</p>" for a, b in lignes)
    return (f'<p class="cotes">Image {c["largeur"]} × {cote(c["hauteur"])}, {c["part"] * 100:.0f} % de la puce</p>'
            f'<h3>Chiffres</h3>{corps}<p>{remarque}</p>{FICHE}')


_PC = "https://www.projectorcentral.com/xgimi-elfin_flip_4k.htm"
_BYOTHE = "https://byothe.fr/en/test-xgimi-elfin-flip-4k-projecteur-portable-impression/"
_XGIMI_UK = "https://uk.xgimi.com/blogs/buying-guide/elfin-flip-4k-ceiling-mount-real-movie-experience"
_REDDIT = "https://us.xgimi.com/blogs/buying-guide/elfin-flip-4k-review-portable-4k-projector-testing"
_HKW = "https://en.heimkinowelten.de/xgimi-elfin-flip-4k-test/"
_AIDE = ("https://helpcenter.xgimi.com/hc/en-gb/articles/59095336603161-What-is-the-recommended-projection-distance-"
         "of-the-Elfin-Flip-4K")
FICHE = (
    '<h3>Faits sourcés</h3><ul>'
    f'<li>Rapport de projection {cote(PROJECTEUR["rapport"][0], 2)} à {cote(PROJECTEUR["rapport"][1], 2)}, zoom '
    f'optique 1,3× ; {PROJECTEUR["lumens"]} lumens ISO ; 3840 × 2160 ; 254 × 245 × 78 mm '
    f'(<a href="{_PC}">ProjectorCentral</a>, <a href="{_BYOTHE}">byothe.fr</a>, <a href="{SON_VIDEO}">Son-Vidéo</a>).'
    '</li>'
    '<li>Les 1600 lumens ISO sont mesurés en mode Performance (le plus lumineux, ventilateur plus bruyant) ; XGIMI '
    'conseille un autre mode pour l\'usage courant : les nits donnés ici sont un plafond. Triple laser RGB, DLP '
    '0,39″, contraste 20 000:1 (dynamique), ≤ 28 dB à 1 m, 1,55 kg, 120 W au plus, latence 1 ms en 1080p 120 Hz '
    f'(<a href="{SON_VIDEO}">Son-Vidéo</a>).</li>'
    '<li>Pied réglable jusqu\'à 150° ; projection avant, arrière, plafond avant et plafond arrière (<a href="'
    f'{SON_VIDEO}">Son-Vidéo</a>). Au plafond, il se monte à l\'envers par le seul pas de vis 1/4" du pied '
    f'(<a href="{_XGIMI_UK}">blog XGIMI UK</a>).</li>'
    f'<li>Image de 40″ à 200″, qualité optimale de {DIAGONALE_CONSEILLEE[0]}″ à {DIAGONALE_CONSEILLEE[1]}″ ; la '
    f'correction automatique du trapèze demande un angle de projection latérale de {LATERAL_MAX}° au plus (notes 3 '
    f'et 4 de la fiche <a href="{SON_VIDEO}">Son-Vidéo</a>). Les sept positions restent dans ces limites.</li>'
    f'<li>Prix : {PRIX[0]} € chez <a href="{SON_VIDEO}">Son-Vidéo</a> (Black Friday, {PRIX[1]} € d\'habitude), '
    'relevé le 30/11/2026.</li>'
    '<li>Distances recommandées par XGIMI : '
    + " ; ".join(f'{d}″ de {cote(a, 2)} à {cote(b, 2)} m' for d, (a, b) in DISTANCES_XGIMI.items())
    + f' (<a href="{_AIDE}">centre d\'aide XGIMI</a>). Rapportées à la largeur de l\'image : 0,985 à 1,30, le '
    f'même rapport que la fiche. Le tableau de <a href="{SON_VIDEO}">Son-Vidéo</a> (40″ à 200″, distance de '
    'l\'optique à l\'image) donne les mêmes distances à 1 cm près.</li>'
    '<li>La correction et le zoom numérique dessinent l\'image sur une partie seulement de la puce : le reste du '
    'trapèze est noir, la résolution et la lumière baissent dans la même proportion (géométrie, pas une donnée du '
    'fabricant).</li></ul>'
    '<h3>Décalage vertical</h3><p>Aucune fiche ne le chiffre (ProjectorCentral, Son-Vidéo, manuel XGIMI V1.0, '
    'tableau des distances). Le seul relevé est celui d\'un propriétaire (avis Reddit republié par XGIMI) : « posé à plat, le bas '
    'de l\'image est à peu près à la hauteur du projecteur », sans correction trapézoïdale nécessaire '
    f'(<a href="{_REDDIT}">XGIMI US</a>). Le calcul met le bas de l\'image à la hauteur de l\'objectif, objectif à '
    f'{OBJECTIF} au-dessus du support. Avec le bas de l\'image n\'importe où entre le bas et le haut du boîtier '
    '(±12), la part de la puce bouge de 7 points au plus et l\'ordre des positions ne change pas.</p>'
    '<p>Correction et zoom numérique : « réduisent la résolution utile et le détail » (<a href="'
    f'{_HKW}">heimkinowelten</a>) ; zoom numérique jusqu\'à ≈ 0,75×, « perte de détail évidente » (même avis '
    'Reddit). L\'amplitude de la correction du 4K n\'est pas publiée ; seule la correction automatique est bornée, '
    f'à {LATERAL_MAX}° de projection latérale.</p>'
    f'<h3>Écran</h3><p>Centré sur le canapé, bas à {cote(BAS)} (25 au-dessus du meuble bas), haut à {MARGE_POUTRE} '
    f'sous la poutre ({cote(piece.POUTRE["z0"])}) : {LARGEUR_MAX} de large au plus.</p>'
    f'<p>La grande plante de déco à droite du meuble bas (x {cote(_PLANTE.cx - _PLANTE.r)} → '
    f'{cote(_PLANTE.cx + _PLANTE.r)}, h {cote(_PLANTE.z1)}) passe devant le bord est d\'un écran de {LARGEUR_MAX} '
    f'(jusqu\'à x {cote(CENTRE + LARGEUR_MAX / 2)}) : la décaler vers l\'est.</p>'
    '<p>Au bout sud de l\'enfilade ou des tablettes, le mur est à 1,18 m : image de 120 de large au plus, très en '
    'biais. Position écartée.</p>'
)

CSS = """
.faisc{fill:#F2C94C;fill-opacity:.16;stroke:none}
.rayon{stroke:#B8860B;stroke-width:.5;stroke-dasharray:3 2}
.cadreb{fill:none;stroke:#B8860B;stroke-width:.7;stroke-dasharray:5 2}
.ecr{fill:#FFFFFF;fill-opacity:.85;stroke:var(--water);stroke-width:1}
.projx{fill:var(--ink);fill-opacity:.25;stroke:var(--ink);stroke-width:.6;stroke-dasharray:2 1.5}
.lentille{fill:#B8860B}
.lblp{font-size:5.5px;fill:var(--ink)}
.lblt{font-size:6px;font-weight:600;fill:#B8860B;text-anchor:middle}
.lbla{font-size:6px;font-weight:600;fill:var(--water)}
.lblq{font-size:9px;font-weight:700;text-anchor:middle}
.lblr{font-size:5.5px;fill:var(--muted);text-anchor:middle}
"""


def vue(lieu) -> Vue:
    elements = [Element(k=k, nom=nom, titre=titre, scene=scene(k), fiche=fiche(k))
                for k, nom, titre, _, _, _ in POSITIONS]
    traits = [(k, ((o[0], o[1]), (CENTRE, piece.P))) for k, _, _, o, _, _ in POSITIONS]
    return Vue("projection", elements, fiche=fiche_position(lieu, traits=traits), outils=("zoom", "mesure"))
