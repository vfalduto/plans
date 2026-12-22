"""Le meuble haut de la salle de bain : tout ce qui est propre au meuble est ici, une seule fois.

Un caisson en mélaminé blanc de 18, fixé au mur du fond au-dessus du carrelage : serviettes au nord, pharmacie au sud,
deux portes coulissantes dans des rainures, fileur jusqu'au plafond. Il se pose sur un chevalet, lui-même sur le plateau
du meuble bas : sa hauteur est toujours lue dans meubles/meuble_bas.py (cale()).

Dans l'ordre : ① les cotes, avec leur origine ; ② les pièces et leurs perçages ; ③ panneaux, quincaillerie et prix ;
④ la découpe, le chant et les achats ; ⑤ les planches du moteur et les contrôles ; ⑥ les dessins ; ⑦ la découpe, le montage et
les achats de la page ; ⑧ l'explication ; ⑨ les changements et le document du site.

Changer une cote ici met à jour les plans, l'iso, la 3D, le débit, les achats, les textes, les contrôles, et la colonne du
meuble bas, qui lit d'ici le dessous du caisson. Les relevés de la pièce sont dans pieces/sdb/piece.py. Guide : docs/meubles.md.

Cotes en cm, repère de la pièce : x vers l'est (le mur du fond), y vers le sud, z depuis le sol.
"""
import functools
import math
from collections import Counter
from dataclasses import dataclass, replace
from html import escape

from commun.blocs import Achat, chiffres, note_source, tableau_achats, tete, vue_lecture
from commun.blocs_construction import Calepin, Colonne, DessinMeuble, Etape, calepinage, etapes, tableau_debit, vues_plans
from commun.meuble import Charge, Cotes, Coulissante, Meuble, Planche, chiffrage, evider, poids
from commun.meuble_controles import NIVEAUX, Alerte, Obstacle, controler
from commun.meuble_pages import vue_3d, vue_controles
from commun.modele import Vue
from pieces.sdb import calepinage as CAL, dessin_cotes as DC, iso, piece as P
from pieces.sdb.achats_communs import RELEVE_V6, deux_meubles, note_article, ordre_conseille, prix
from pieces.sdb.archives import FIGEES_COMMUNES

VERSION = "V6.10"
NATURE = "fabriqué"
ETAT = "à construire"
f, text = DC.f, DC.text


def bas():
    """La fiche du meuble bas, lue à l'appel : elle lit ici le dessous du caisson, les deux ne peuvent pas s'attendre."""
    from meubles import meuble_bas
    return meuble_bas


def cm(v):
    """Cote en cm affichée : 1 décimale au plus, virgule française."""
    return f"{round(v, 1):g}".replace(".", ",")


def virg(v, n=2):
    """Nombre à n décimales, virgule française, sans zéro inutile (5,04 ; 0,86 ; 3)."""
    s = f"{v:.{n}f}".replace(".", ",")
    return s.rstrip("0").rstrip(",") if "," in s else s


def lettres(n):
    mots = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix"]
    return mots[n] if 0 <= n < len(mots) else str(n)


# ================================================================== ① les cotes
COTES = Cotes()   # COTES(nom, valeur, origine : mesurée, fiche, supposée ou choisie, détail) note la cote et rend sa valeur

# la pièce : valeurs de pieces/sdb/piece.py, notées ici pour les contrôles
COTES("Plafond", P.H, "supposée",
      f"{P.H} donné par le client, 254,5 relevé au salon : le mesurer dans la salle de bain AVANT de découper le meuble haut. "
      "La hauteur du caisson, ses chevilles et le fileur en dépendent", critique=True)
COTES("Mur du fond, du nord au sud", P.Y1 - P.Y0, "mesurée", "relevé client, au sol ; à remesurer en haut avant de couper", critique=True)
COTES("Carrelage, hauteur", P.CARRELAGE, "mesurée", "relevé client ; les chevilles passent au-dessus", critique=True)
COTES("Carrelage, épaisseur avec la colle", P.EP_CARRELAGE, "supposée",
      "à mesurer au bord du carrelage : elle donne les cales derrière le fond et la longueur des vis", critique=True)
COTES("Mur du fond, matière", "inconnue", "supposée", "un trou d'essai, caché par le caisson, avant de choisir et d'acheter la fixation : "
      "aucune n'est supposée, aucune n'est dans les achats", critique=True)

# le caisson
TH = COTES("Épaisseur des panneaux", 1.8, "fiche", "tablettes de mélaminé de 18")
DE = DL = COTES("Section du tasseau de joint", 3.8, "fiche", "sapin brut 38 × 38")
H_HAUT = COTES("Hauteur du caisson", 90, "choisie", "96 avant la V3.4")
JEU_PLAFOND = COTES("Du dessus du caisson au plafond", 2, "choisie", "de quoi le présenter ; le fileur ferme cet espace")
Z_HAUT1 = P.H - JEU_PLAFOND               # dessus du caisson
Z_HAUT = Z_HAUT1 - H_HAUT                 # dessous du caisson : 158
CH = dict(x0=P.X1 - COTES("Profondeur du caisson", 45, "choisie", "le plateau du meuble bas dépasse devant"), x1=P.X1,
          y0=P.Y0 + 0.5, y1=P.Y1 - 0.5, z0=Z_HAUT, z1=Z_HAUT1,
          retrait=COTES("Montant central, retrait derrière les portes", 6, "choisie", "la place des deux rainures"))
ETAGERES = dict(n=COTES("Étagères à serviettes", 2, "choisie", "3 cases"), s=COTES("Étagères de la pharmacie", 4, "choisie", "5 cases"))
CENTRE = (P.Y0 + P.Y1) / 2
# portes coulissantes, sans kit (V5.4) : deux rainures à la défonceuse dans le dessus et le dessous ; celle du haut est plus
# profonde, on y soulève la porte pour la dégager de celle du bas. Largeur, profondeurs, retraits (cm)
RAINURE = dict(l=2.0, haut=1.2, bas=0.5, bord=1.0, entre=0.8)   # bord : 5 mm d'aggloméré devant la rainure cassaient (V6.9)
RAINURE["x"] = [CH["x0"] + RAINURE["bord"] + k * (RAINURE["l"] + RAINURE["entre"]) for k in range(2)]   # bord avant des rainures
RECOUVREMENT = COTES("Portes, recouvrement au milieu", 3, "choisie")
PATIN = COTES("Patins des portes, épaisseur", 0.5, "supposée", "lue dans un extrait de la fiche Leroy Merlin : mesurer le patin acheté avant de "
              "couper les portes", critique=True)
CHANT_EP = COTES("Chant thermocollant, épaisseur", 0.05, "supposée", "collé, valeur courante, de mémoire")
JEU_POSE = COTES("Portes, jeu pour les poser", 0.2, "choisie", "la porte soulevée au fond de la rainure du haut doit passer au-dessus du dessous")


CHEVALET_X, CHEVALET_Y = (CH["x0"] + 5, CH["x0"] + 39), (20, P.Y1 - 20)     # emprise du chevalet de pose : deux cadres de tasseau, reliés


def cale():
    """Hauteur du chevalet de pose : du dessus du plateau du meuble bas au dessous du caisson. Lue dans la fiche du meuble bas :
    recopiée d'un ancien meuble, elle a valu 70,7 au lieu de 66 jusqu'à la V6.6."""
    return Z_HAUT - bas().Z_DESSUS


# ================================================================== ② les pièces et leurs perçages
@dataclass
class Bloc:
    """Pièce rectangulaire (x0 → x1, y0 → y1, z0 → z1) ; rep : repère du débit ; etape : celle du montage où elle arrive ;
    entailles : rectangles (x0, x1, y0, y1) entaillés sur toute l'épaisseur."""
    role: str
    nom: str
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float
    rep: str = ""
    etape: int = 0
    entailles: tuple = ()
    groupe: str = "caisson_haut"


PIECES = []


def H_(*a, **k):
    PIECES.append(Bloc(*a, **k))
    return PIECES[-1]


_hx = CH["x1"] - TH
_hy0, _hy1 = CH["y0"] + TH, CH["y1"] - TH
_hz0, _hz1 = CH["z0"] + TH, CH["z1"] - TH


# ------------------------------------------------------------------ les pièces
H_("caisson", "ch_cote_n", CH["x0"], _hx, CH["y0"], _hy0, CH["z0"], CH["z1"], rep="K1", etape=1)
H_("caisson", "ch_cote_s", CH["x0"], _hx, _hy1, CH["y1"], CH["z0"], CH["z1"], rep="K1", etape=1)
H_("caisson", "ch_dessous", CH["x0"], _hx, _hy0, _hy1, CH["z0"], _hz0, rep="K2", etape=1)
H_("caisson", "ch_dessus", CH["x0"], _hx, _hy0, _hy1, _hz1, CH["z1"], rep="K2", etape=1)
# V6.0 : fond de nouveau en deux moitiés (une tablette fait 600 de large), jointes derrière le montant central
# (V5.24 : d'une pièce, dans la plaque de contreplaqué de 1220). Revue finale : vissées dans le chant de 18 du montant,
# les vis des deux moitiés tombaient à 4 mm de leur bord ; un tasseau de joint G12 (barre en rab des lots du meuble bas)
# se met debout derrière le montant, à cheval sur la jonction, et chaque moitié s'y visse. Le montant s'arrête devant
# lui (DE plus court) ; les étagères voisines sont entaillées à l'arrière pour le contourner.
H_("caisson", "ch_montant", CH["x0"] + CH["retrait"], _hx - DE, CENTRE - TH / 2, CENTRE + TH / 2, _hz0, _hz1, rep="K3", etape=1)
TASSEAU_JOINT = H_("bois", "ch_tasseau_joint", _hx - DE, _hx, CENTRE - DL / 2, CENTRE + DL / 2, _hz0, _hz1, rep="G12",
                   etape=1)
H_("fond", "ch_fond_n", _hx, CH["x1"], CH["y0"], CENTRE - 0.1, CH["z0"], CH["z1"], rep="K8", etape=1)
H_("fond", "ch_fond_s", _hx, CH["x1"], CENTRE + 0.1, CH["y1"], CH["z0"], CH["z1"], rep="K8", etape=1)
_hi_h = _hz1 - _hz0
for cote, n, y0, y1, rep in (("n", ETAGERES["n"], _hy0 + 0.2, CENTRE - TH / 2 - 0.2, "K4"),
                             ("s", ETAGERES["s"], CENTRE + TH / 2 + 0.2, _hy1 - 0.2, "K5")):
    case = (_hi_h - n * TH) / (n + 1)
    # entaille arrière autour du tasseau de joint, 2 mm de jeu
    ent = ((TASSEAU_JOINT.x0 - 0.2, _hx - 0.3, TASSEAU_JOINT.y0 - 0.2, y1) if cote == "n" else
           (TASSEAU_JOINT.x0 - 0.2, _hx - 0.3, y0, TASSEAU_JOINT.y1 + 0.2))
    for k in range(n):
        z = _hz0 + (k + 1) * case + k * TH
        H_("etagere", f"ch_etagere_{cote}{k + 1}", CH["x0"] + CH["retrait"] + 0.5, _hx - 0.3, y0, y1, z, z + TH,
           rep=rep, etape=3, entailles=(ent,))
ENTAILLE_ETAGERE = (_hx - 0.3 - (TASSEAU_JOINT.x0 - 0.2), TASSEAU_JOINT.y1 + 0.2 - (CENTRE + TH / 2 + 0.2))   # profondeur × largeur
_lp = (_hy1 - _hy0 + RECOUVREMENT) / 2      # largeur d'une porte
# hauteur finie d'une porte, patin et deux chants compris : ce qu'il y a entre le dessous et le fond de la rainure du haut, moins le jeu
PORTE_FINIE = _hi_h + RAINURE["haut"] - JEU_POSE
_zp0 = _hz0 - RAINURE["bas"] + PATIN + CHANT_EP          # le panneau est au-dessus de son patin
_zp1 = _zp0 + PORTE_FINIE - PATIN - 2 * CHANT_EP
for k, (nom, y0) in enumerate((("n", _hy0), ("s", _hy1 - _lp))):
    xa = RAINURE["x"][k] + (RAINURE["l"] - TH) / 2
    H_("porte", f"ch_porte_{nom}", xa, xa + TH, y0, y0 + _lp, _zp0, _zp1, rep="K6", etape=3)
H_("fileur", "ch_fileur", CH["x0"], CH["x0"] + TH, CH["y0"], CH["y1"], CH["z1"], P.H, rep="K7", etape=3)
LED = Bloc("led", "profil_led", CH["x0"] + 2, CH["x0"] + 4, _hy0 + 2, _hy1 - 2, Z_HAUT - 1, Z_HAUT, etape=3)
N_PORTES = sum(b.rep == "K6" for b in PIECES)

# ------------------------------------------------------------------ perçages
# Chaque vissage est décrit par visser(a, b, vis) : vis à travers la pièce a dans la pièce b, qui se touchent. Les trous
# se placent sur la face de a opposée à b : en bout de pièce, n trous répartis sur la section ; le long d'une pièce, un
# trou à BORD de chaque bout puis au plus tous les PAS. La notice les dessine et les liste étape par étape.
TROUS = []
BORD, PAS = 4, 25
# vis → (passage dans la pièce traversée, avant-trou dans la pièce reçue) ; Ø en mm (usage courant, de mémoire)
PERCAGE = {
    "vis60": ("Ø 5 traversant + fraisure", "Ø 3, 30 de profondeur"),     # le perçage type de « Comment percer »
    "vis40": ("Ø 4 traversant + fraisure", "Ø 2,5, 20 de profondeur"),
}
VIS = {"vis60": "vis 5 × 60", "vis40": "vis 4 × 40"}


def _bornes(p):
    return [(p.x0, p.x1), (p.y0, p.y1), (p.z0, p.z1)]


def trou(etape, a, b, vis, c, n, pos=""):
    TROUS.append(dict(etape=etape, a=a.nom, b=b.nom if b else "", ra=a.rep, rb=b.rep if b else "", x=c[0], y=c[1],
                      z=c[2], n=n, vis=vis, pos=pos))


def visser(a, b, vis, etape, n=2, us=None, pos=None):
    """Vis à travers a dans b ; us : positions imposées le long de l'assemblage (sinon calculées) ; pos : leur texte."""
    A, Bb = _bornes(a), _bornes(b)
    for k in range(3):
        if abs(A[k][1] - Bb[k][0]) < 1e-6:
            s, w = -1, A[k][0]
            break
        if abs(A[k][0] - Bb[k][1]) < 1e-6:
            s, w = 1, A[k][1]
            break
    else:
        raise ValueError(f"{a.nom} et {b.nom} ne se touchent pas")
    autres = [i for i in range(3) if i != k]
    ov = {i: (max(A[i][0], Bb[i][0]), min(A[i][1], Bb[i][1])) for i in autres}
    assert all(o[1] > o[0] for o in ov.values()), (a.nom, b.nom, ov)
    lg = max(autres, key=lambda i: ov[i][1] - ov[i][0])
    tr = autres[0] if autres[1] == lg else autres[1]
    a0, a1 = ov[lg]
    long_ = a1 - a0
    if us is None and long_ <= 2 * BORD + 1:      # en bout : n trous répartis sur la section
        us = [a0 + long_ * (j + 1) / (n + 1) for j in range(n)]
        bord = ("du bord avant", "du bord nord", "du dessous")[lg]
        pos = f"{n} trous à " + " et ".join(f"{u - a0:.1f}".replace(".", ",") for u in us) + f" {bord}, dans l'axe"
    else:
        if us is None:
            m = max(n, math.ceil((long_ - 2 * BORD) / PAS) + 1)
            us = [a0 + BORD + (long_ - 2 * BORD) * j / (m - 1) for j in range(m)]
        ecart = max((v - u for u, v in zip(us, us[1:])), default=0)
        pos = pos or (f"{len(us)} trous, à {us[0] - a0:.0f} des bouts, tous les ≈ {ecart:.0f}, dans l'axe".replace(".", ",")
               if len(us) > 2 else f"{len(us)} trous à {us[0] - a0:.1f} des bouts, dans l'axe".replace(".", ","))
    t = sum(ov[tr]) / 2
    for u in us:
        c = [0, 0, 0]
        c[k], c[lg], c[tr] = w, u, t
        nrm = [0, 0, 0]
        nrm[k] = s
        trou(etape, a, b, vis, c, tuple(nrm), pos)


def touche(a, b):
    A, Bb = _bornes(a), _bornes(b)
    contact = any(abs(A[k][1] - Bb[k][0]) < 1e-6 or abs(A[k][0] - Bb[k][1]) < 1e-6 for k in range(3))
    return contact and sum(min(A[k][1], Bb[k][1]) > max(A[k][0], Bb[k][0]) for k in range(3)) == 2


_pc = {b.nom: b for b in PIECES}
VIS_COTE = (CH["x0"] + 8, (CH["x0"] + 8 + _hx - BORD) / 2, _hx - BORD)    # des côtés dans le dessus et le dessous, derrière les rainures (V6.9)
for cote in ("ch_cote_n", "ch_cote_s"):
    for b_ in ("ch_dessous", "ch_dessus"):
        visser(_pc[cote], _pc[b_], "vis40", 1, us=VIS_COTE, pos=f"3 trous à {' ; '.join(cm(x - CH['x0']) for x in VIS_COTE)} du chant avant, dans l'axe : "
               "aucun dans les rainures")
for b_ in ("ch_dessous", "ch_dessus"):
    visser(_pc[b_], _pc["ch_montant"], "vis40", 1)
    visser(_pc[b_], _pc["ch_tasseau_joint"], "vis40", 1)
for f_ in ("ch_fond_n", "ch_fond_s"):
    for b_ in ("ch_cote_n", "ch_cote_s", "ch_dessous", "ch_dessus", "ch_montant", "ch_tasseau_joint"):
        if touche(_pc[f_], _pc[b_]):
            visser(_pc[f_], _pc[b_], "vis40", 1)
# fixation au mur du fond : de l'intérieur, à travers le fond, toutes les chevilles au-dessus du carrelage, dans le mur nu ;
# deux rangées de trois. Les cotes du relevé sont prises sur le carreau (X1) : au-dessus, le mur nu est EP_CARRELAGE plus
# loin. Le fond s'appuie sur le carreau en bas ; en haut, une cale de cette épaisseur derrière chaque cheville.
CHEVILLES_Z = (P.CARRELAGE + 6, _hz1 - 6)
for z in CHEVILLES_Z:
    for y in (10, CENTRE - 8 if z == CHEVILLES_Z[1] else CENTRE + 8, P.Y1 - 10):
        f_ = _pc["ch_fond_n" if y < CENTRE else "ch_fond_s"]
        trou(2, f_, None, "cheville", (_hx, y, z), (-1, 0, 0), f"6 trous au-dessus du carrelage ({P.CARRELAGE}) : deux "
             f"rangées à {cm(CHEVILLES_Z[0])} et {cm(CHEVILLES_Z[1])} du sol, à 10 des côtés et près du montant")
N_CHEVILLES = sum(t["vis"] == "cheville" for t in TROUS)
TAQUETS_X = (CH["x0"] + 10, _hx - 0.3 - 5)    # à 10 du chant avant du caisson, à 5 du bord arrière des étagères : sous elles


def blocs():
    """Tout ce que dessinent les vues : les pièces, puis le profil LED."""
    return PIECES + [LED]


# ================================================================== ③ panneaux, quincaillerie, prix
# Weldom Marseille Saint-Barnabé, prix TTC, stock lu sur la fiche produit : tablettes le 12/10/2026, tasseaux et
# quincaillerie le 13/10/2026 ; stock None : relevé en ligne du 26/10/2026, stock non lu. Cotes en mm. Les tablettes ont leurs
# deux chants longs finis : pas de délignage. Un tasseau est rangé comme une « tablette » de 38 de large.
TABLETTES_18 = [
    dict(L=2500, l=600, prix=16.50, stock=25, ref="9134941", nom="Tablette mélaminé 250 × 60 × 18 blanc"),
    dict(L=2500, l=500, prix=13.59, stock=50, ref="9134940", nom="Tablette mélaminé 250 × 50 × 18 blanc"),
    dict(L=2500, l=400, prix=12.50, stock=30, ref="9134939", nom="Tablette mélaminé 250 × 40 × 18 blanc"),
    dict(L=2500, l=300, prix=11.50, stock=37, ref="9134938", nom="Tablette mélaminé 250 × 30 × 18 blanc"),
]
PANNEAUX = {"M18": TABLETTES_18,
            "G": [dict(L=2000, l=38, prix=23.60 / 6, lot=6, prix_lot=23.60, stock=12, ref="5634083",
                       nom="Lot de 6 tasseaux sapin brut 38 × 38 × 2000, petits nœuds, FSC")]}
STOCK = {"K": "M18", "G": "G"}            # matériau → panneau acheté
MATERIAUX = {
    "K": (f"Tablette mélaminée blanche {TH * 10:.0f} mm", "tout le caisson haut, fond en deux moitiés (aggloméré non "
          "hydrofuge : chants coupés plaqués de chant thermocollant blanc ; pas de vernis)"),
    "G": ("Tasseau sapin brut 38 × 38, non traité",
          "tasseau de joint du fond G12 (non traité : poncer, puis peindre ou vernir toutes les faces)"),
}
# matériaux possibles, relevés au Weldom le 26/10/2026 (en ligne, stock non lu)
_t18 = TABLETTES_18[0]
MATERIAUX_HAUT = [
    dict(nom="Tablette mélaminée blanche", ep=1.8, magasin="Weldom", ref=_t18["ref"], prix=_t18["prix"],
         format=f"{_t18['L']} × {_t18['l']} (aussi en 500, 400 et 300 de large)", qualites="aucune finition, blanc d'usine",
         defauts="chants coupés à plaquer ; aggloméré qui gonfle à l'eau", finition="chant thermocollant sur les coupes",
         retenu=True),
    dict(nom="Aggloméré brut", ep=1.6, magasin="Weldom", ref="9128556", prix=13.35,
         format="prédécoupe 1200 × 600 (ou demi-panneau 2500 × 600 à 21,50 €)", qualites="bon marché",
         defauts="chants poreux ; aggloméré qui gonfle à l'eau", finition="à peindre, sous-couche d'abord", retenu=False),
    dict(nom="Médium (MDF)", ep=1.6, magasin="Weldom", ref="9128677", prix=12.50,
         format="prédécoupes 1200 × 400 (ou 800 × 600, réf. 9128697, 12,50 €)", qualites="se peint très bien",
         defauts="lourd ; petites plaques seulement", finition="à peindre", retenu=False),
    dict(nom="OSB3 trois plis Swiss Krono", ep=1.8, magasin="Weldom", ref="68398456", prix=20.50, format="2500 × 675",
         qualites="grand format, solide", defauts="aspect brut : se peint, mais la texture reste", finition="à peindre",
         retenu=False),
    dict(nom="Tablette sapin lamellé-collé", ep=1.8, magasin="Weldom", ref=None, prix=36.70, format="2000 × 500",
         qualites="bois massif", defauts="plus cher", finition="se peint ou se vernit", retenu=False),
]
NOMS = {
    "K1": "Côté du caisson haut", "K2": "Dessus et dessous du caisson haut", "K3": "Montant central haut",
    "K4": "Étagère serviettes", "K5": "Étagère pharmacie et produits divers", "K6": "Porte coulissante",
    "K7": "Fileur de plafond", "G12": "Tasseau de joint du fond", "K8": "Fond du caisson haut",
}
USINAGES = {
    "K1": f"Taquets Ø 5 pas 32 côté intérieur, à {cm(TAQUETS_X[0] - CH['x0'])} cm du chant avant et à {cm(_hx - TAQUETS_X[1])} cm du chant arrière",
    "K4": f"Entaille de {ENTAILLE_ETAGERE[0] * 10:.0f} × {ENTAILLE_ETAGERE[1] * 10:.0f} au coin arrière, côté montant "
          "central, autour du tasseau de joint G12 (scie sauteuse)",
    "K5": f"Entaille de {ENTAILLE_ETAGERE[0] * 10:.0f} × {ENTAILLE_ETAGERE[1] * 10:.0f} au coin arrière, côté montant "
          "central, autour du tasseau de joint G12 (scie sauteuse)",
    "K2": f"Deux rainures de {RAINURE['l'] * 10:.0f} de large à la défonceuse, sur toute la longueur, à "
          f"{RAINURE['bord'] * 10:.0f} et {(RAINURE['bord'] + RAINURE['l'] + RAINURE['entre']) * 10:.0f} du chant avant : "
          f"{RAINURE['haut'] * 10:.0f} de profondeur sous le dessus, {RAINURE['bas'] * 10:.0f} sur le dessous",
    "K6": f"Patins PTFE adhésifs sous le chant bas ; on la pose en la soulevant dans la rainure du haut "
           f"({RAINURE['haut'] * 10:.0f}) puis en la laissant descendre dans celle du bas ({RAINURE['bas'] * 10:.0f}). Porte + patin + deux chants = {PORTE_FINIE * 10:.0f} : mesurer le patin avant de couper, essayer une porte avant de couper l'autre",
    "K3": f"En retrait de {CH['retrait']:g} derrière le chant avant, arrêté devant le tasseau de joint G12 ; taquets sur les deux faces, à {cm(TAQUETS_X[0] - CH['x0'] - CH['retrait'])} de son chant avant et à {cm(_hx - DE - TAQUETS_X[1])} de son chant arrière",
    "K7": "Collé à la colle MS après la pose, coupé à la mesure prise sur place : la rainure passe dessous, aucune vis possible",
    "G12": "Debout derrière le montant central, à cheval sur la jonction des deux moitiés du fond K8 : chaque moitié s'y "
           "visse ; vissé en bout par le dessus et le dessous K2. Taillé dans un tasseau sapin brut 38 × 38 de 2 m, peint "
           "avant l'assemblage",
    "K8": "Deux moitiés, jointes derrière le montant central K3 et vissées dans le tasseau de joint G12 ; six trous Ø 6 "
          "pour la fixation au mur, au-dessus du carrelage",
}
# Vis au mur, pour un mur PLEIN seulement : rien n'en est acheté tant que le mur
# n'est pas connu (V6.9). Règle du fabricant (Fischer, fiche des chevilles SX Plus Green, relevée le 26/10/2026) : longueur de vis ≥
# longueur de la cheville + épaisseur à fixer (le fond et la cale EP_CARRELAGE) + un diamètre de vis. Cheville Standers
# 8 × 50, perçage recommandé de 60 (fiche Weldom 5589927). On prend la plus courte des vis Ø 6 qui convient ; tête fraisée
# autoforeuse, noyée dans le fond, sans rondelle.
VIS_MUR = dict(d=6, cheville=50, percage=60,
               source="https://www.fischer.fr/fr-fr/produits/fixations-courantes/chevilles-en-nylon/chevilles-a-expansion-sx-plus-green",
               articles=[
                   dict(L=70, lot=10, prix=6.45, ref="5621168", nom="Lot de 10 vis acier tête plate Spax 6 × 70"),
                   dict(L=90, lot=30, prix=11.75, ref="5618792", nom="Lot de 30 vis acier tête fraisée Standers 6 × 90"),
                   dict(L=100, lot=10, prix=7.95, ref="5566898", nom="Lot de 10 vis acier tête fraisée bombée Torx Spax 6 × 100"),
               ])
VIS_MUR["fixe"] = TH * 10 + P.EP_CARRELAGE * 10                     # mm traversés avant le mur nu
VIS_MUR["L_min"] = VIS_MUR["fixe"] + VIS_MUR["cheville"] + VIS_MUR["d"]
_vm = min((a for a in VIS_MUR["articles"] if a["L"] >= VIS_MUR["L_min"]), key=lambda a: (a["L"], a["prix"]),
          default=VIS_MUR["articles"][-1])                         # aucune assez longue : propres() le dit
VIS_MUR.update(L=_vm["L"], ref=_vm["ref"], article=_vm)
VIS_MUR["trou"] = max(VIS_MUR["percage"], 5 * math.ceil((VIS_MUR["L"] - VIS_MUR["fixe"] + 3) / 5))   # profondeur dans le mur
PERCAGE["cheville"] = ("Ø 6 traversant + fraisure", "dans le mur nu (au-dessus du carrelage), foret et profondeur de la fixation choisie")
VIS["cheville"] = "fixation selon le mur"
FIXATION_MIN = 25       # daN par point, sur la fiche de la fixation : l'effort calculé et de la marge
SX = "https://media.adeo.com/media/4355916/media.pdf"      # Fischer SX, fiche de 2017 : charges admissibles en traction, lues le 22/12/2026
# (mur trouvé, repère : cheville nylon Fischer SX 8 × 40, ce qu'on fait)
MURS = [("Béton, brique pleine", "70 et 60 daN", "Cheville nylon Ø 8 possible, si elle est dans le mur et non dans l'enduit"),
        ("Brique creuse", "17 daN", "Insuffisant : scellement chimique avec tamis"),
        ("Béton cellulaire", "4 daN", "Refusé sans une fixation faite pour ce mur"),
        ("Carreau de plâtre", "non donné", "Refusé sans une fixation faite pour ce mur"),
        ("Plaque de plâtre", "non donné", "Refusé sur la plaque seule : il faut reprendre l'ossature")]
QUINCAILLERIE = {
    "vis40": "vis à bois 4 × 40",
    "taquet": "taquet d'étagère Ø 5",
    "patins": "patins glisseurs PTFE adhésifs 15 × 100, lot de 2 (sous les portes coulissantes)",
    "led": "ruban LED 1,5 m 4000 K + profil alu",
    "silicone": "silicone sanitaire",
    "colle": "colle MS polymère : chants cachés, fileur",
    "chant": "bande de chant thermocollante blanche de 23 mm, rouleau de 5 m (Primo)",
    "cheville": "fixation choisie après le trou d'essai (mur nu, au-dessus du carrelage) + cales de l'épaisseur du carrelage derrière le fond",
}
# chant thermocollant : visibles, (chants longs, chants courts) à plaquer, chacun coupé de marge en plus. Le fileur K7 (chants
# contre le plafond et le dessus) et le fond K8 n'en ont pas.
CHANT = dict(rouleau=5000, marge=20, visibles={"K1": (1, 1), "K2": (1, 0), "K3": (1, 0), "K4": (1, 0), "K5": (1, 0), "K6": (2, 2)},
             nom="Bande de chant thermocollante blanc Primo 500 × 2,3 cm", prix=9.50, ref="5566191")


# ================================================================== ④ débit, découpe, chant et achats
def lignes_debit() -> list[dict]:
    """Une ligne par repère : quantité, longueur × largeur × épaisseur en mm."""
    par = {}
    for b in PIECES:
        par.setdefault(b.rep, []).append(tuple(sorted((b.x1 - b.x0, b.y1 - b.y0, b.z1 - b.z0), reverse=True)))
    r = []
    for rep in sorted(par, key=lambda r: (r[0], int(r[1:]))):
        L, l, e = (round(v * 10) for v in max(par[rep]))
        r.append(dict(rep=rep, mat=rep[0], nom=NOMS[rep], q=len(par[rep]), L=L, l=l, e=e, u=USINAGES.get(rep, "")))
    return r


def section(p: dict) -> str:
    """Largeur d'une ligne de débit : la section d'un tasseau (38 × 38), sinon la largeur."""
    return f'{p["l"]} × {p["e"]}' if p["mat"] == "G" else f'{p["l"]}'


@functools.cache
def plan_de_coupe() -> dict:
    """Les pièces dans les panneaux du commerce, au moins cher, calculé une fois. Une pièce trop grande pour tous les
    panneaux n'y est pas : le contrôle des panneaux la dit, en bloquant."""
    ok = [p for p in lignes_debit() if any(p["L"] <= x["L"] and p["l"] <= x["l"] for x in PANNEAUX[STOCK[p["mat"]]])]
    vide = {cle: dict(retenu=dict(nom="", n=0, prix=0, panneaux=[]), essais=[]) for cle in PANNEAUX}
    return vide | CAL.calepinage(ok, PANNEAUX, STOCK)


def _rouleaux(longueurs):
    """Nombre de rouleaux de chant : chaque chant d'un seul tenant, rangé dans le premier rouleau où il tient (du plus
    long au plus court)."""
    reste = []
    for lg in sorted(longueurs, reverse=True):
        k = next((i for i, r in enumerate(reste) if r >= lg), None)
        if k is None:
            reste.append(CHANT["rouleau"] - lg)
        else:
            reste[k] -= lg
    return len(reste)


@functools.cache
def chants() -> dict:
    """Chant à plaquer, d'après le plan de découpe : pour chaque pièce, ses chants coupés visibles moins ceux qui tombent sur
    un chant long d'usine de la tablette. chants : [(repère, étape, longueur mm)] ; rouleaux, rouleaux par étape, mètres."""
    deb = {p["rep"]: p for p in lignes_debit()}
    etape = {b.rep: b.etape for b in PIECES}
    r = []
    for cal in plan_de_coupe().values():
        for pn in cal["retenu"]["panneaux"]:
            for rep, x, y, a, b in pn.poses():
                if rep not in CHANT["visibles"]:
                    continue
                L, l = deb[rep]["L"], deb[rep]["l"]
                usine = (y == 0) + (y + b == pn.fmt["l"])           # chants posés sur un chant long d'usine
                longs, courts = CHANT["visibles"][rep]
                if a == L and L != l:
                    longs = max(0, longs - usine)
                else:
                    courts = max(0, courts - usine)
                r += [(rep, etape[rep], L + CHANT["marge"])] * longs + [(rep, etape[rep], l + CHANT["marge"])] * courts
    par_etape = {e: _rouleaux([lg for _, e2, lg in r if e2 == e]) for e in sorted({e for _, e, _ in r})}
    return dict(chants=r, rouleaux=_rouleaux([lg for _, _, lg in r]), par_etape=par_etape, metres=sum(lg for _, _, lg in r) / 1000)


def metres_chant() -> float:
    return chants()["metres"]


def rouleaux_chant() -> int:
    """Rouleaux à acheter : le métrage rapporté au rouleau, arrondi au supérieur."""
    return -(-round(metres_chant() * 1000) // CHANT["rouleau"])


N_TAQUETS = 4 * sum(ETAGERES.values())
N_VIS40 = sum(t["vis"] == "vis40" for t in TROUS)
STOCKS = {f_["ref"]: f_["stock"] for fs in PANNEAUX.values() for f_ in fs} | {"5567370": 4, "87978094": 4, "5618719": 3}
# à poser sous le caisson : le profil fait plus d'un mètre. Prix de la version noire (87978154), celui de la blanche n'a pas été lu
PROFIL = dict(nom="Profilé plat alu 2 m pour ruban LED, blanc, Inspire — Leroy Merlin", prix=14.90, ref="87978139", L=200)
CALES = dict(nom="Cales PVC universelles Acbat, lot de 50 — Castorama Saint-Loup", prix=10.50, ref="3663797000805")   # épaisseurs non données par la fiche


def quincaillerie():
    """Ce qui s'achète en plus des panneaux, dans l'ordre de la liste. La fraise des rainures est au client."""
    colle = bas().COLLE
    lignes = [("Lot de 20 taquets acier gris Ø 5", 5.35, math.ceil(N_TAQUETS / 20), "5567370"),
              ("Kit ruban LED 1,5 m 4000 K (sans profil)", 7.50, 1, "87978094"),
              (PROFIL["nom"], PROFIL["prix"], math.ceil((LED.y1 - LED.y0) / PROFIL["L"]), PROFIL["ref"]),
              ("Lot de 2 patins glisseurs adhésifs PTFE Standers 15 × 100", 6.20, N_PORTES, "85066315"),
              (CALES["nom"], CALES["prix"], 1, CALES["ref"]),
              ("Boîte de 150 vis Standers 4 × 40", 9.00, math.ceil(N_VIS40 / 150), "5618719"),
              ("Silicone d'étanchéité GEB 593350 blanc 310 ml (acétique, biocide)", 9.00, 1, "95216443"),
              (colle["nom"], colle["prix"], 1, colle["ref"]),
              (CHANT["nom"], CHANT["prix"], rouleaux_chant(), CHANT["ref"])]
    ailleurs = {PROFIL["ref"]: "lm", CALES["ref"]: "casto", colle["ref"]: "casto"}
    return [dict(poste=nom, ref=ref, mag=ailleurs.get(ref, "weldom"), q=dict(fixe=q), prix=pu, statut="relevé", url=None, note="")
            for nom, pu, q, ref in lignes]


# ================================================================== ⑤ les planches du moteur et les contrôles
NOMS_3D = {"ch_cote_n": "côté nord", "ch_cote_s": "côté sud", "ch_dessous": "dessous", "ch_dessus": "dessus", "ch_montant": "montant central",
           "ch_tasseau_joint": "tasseau de joint", "ch_fond_n": "fond, moitié nord", "ch_fond_s": "fond, moitié sud", "ch_fileur": "fileur",
           "ch_porte_n": "porte des serviettes", "ch_porte_s": "porte de la pharmacie", "profil_led": "profil LED"}
# les panneaux du moteur, en cm ; un lot de tasseaux se compte à la barre : une seule sert, propres() le vérifie
FORMATS = {x["ref"]: dict(L=x["L"] / 10, l=x["l"] / 10, ep=DE if "lot" in x else TH, prix=x.get("prix_lot", x["prix"]), ref=x["ref"], nom=x["nom"],
                          court="sapin 38 × 38" if "lot" in x else f"mélaminé blanc, {x['L'] // 10} × {x['l'] // 10}", mag="weldom", statut="relevé", url=None, matiere="contreplaque" if "lot" in x else "melamine")   # sapin : dessiné et pesé comme le contreplaqué
           for fs in PANNEAUX.values() for x in fs}


def _entailles(b):
    """Ce qu'on enlève d'une pièce : l'entaille des étagères, les deux rainures du dessus et du dessous."""
    trous = [(*e, b.z0, b.z1) for e in b.entailles]
    for x in RAINURE["x"] if b.rep == "K2" else ():
        z = (b.z0, b.z0 + RAINURE["haut"]) if b.nom == "ch_dessus" else (b.z1 - RAINURE["bas"], b.z1)
        trous.append((x, x + RAINURE["l"], b.y0, b.y1, *z))
    return [P.moteur(*t) for t in trous]


def planches():
    """Les planches du moteur, dans le repère du mur du fond ; chacune dans le panneau où le plan de découpe l'a mise."""
    ou = {}
    for cal in plan_de_coupe().values():
        for pn in cal["retenu"]["panneaux"]:
            for rep, *_ in pn.poses():
                ou.setdefault(rep, []).append(pn.fmt["ref"])
    r = []
    for b in blocs():
        boite, trous = P.moteur(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1), _entailles(b)
        cotes = {a: v1 - v0 for a, (v0, v1) in zip("xyz", boite)}
        nom = NOMS_3D.get(b.nom) or f"étagère {'serviettes' if b.rep == 'K4' else 'pharmacie'} {b.nom[-1]}"
        panneau = "" if not b.rep else ou[b.rep].pop(0) if ou.get(b.rep) else PANNEAUX[STOCK[b.rep[0]]][0]["ref"]
        r.append(Planche(NOMS.get(b.rep, "Profil LED"), nom, "", *boite, fil=max(cotes, key=cotes.get), groupe="haut", panneau=panneau,
                         matiere="" if panneau else "acier", mobile=nom if b.rep == "K6" else "", repere=b.rep,
                         morceaux=evider(boite, trous) if trous else ()))
    return r


def mobiles():
    """Les deux portes, chacune dans sa rainure ; elles glissent l'une vers l'autre."""
    course = (_hy1 - _hy0) - _lp
    return [Coulissante("porte des serviettes", -round(course, 2)), Coulissante("porte de la pharmacie", round(course, 2))]


CHARGES = [Charge(NOMS["K4"], 10, "une pile de serviettes, ordre de grandeur"),
           Charge(NOMS["K5"], 10, "des flacons sur toute la planche, ordre de grandeur")]


@functools.cache
def meuble():
    return Meuble("Meuble haut", NATURE, planches(), etat=ETAT, mobiles=mobiles(), cotes=COTES, charges=CHARGES, panneaux=FORMATS,
                  quincaillerie=quincaillerie(), magasins={"weldom": dict(nom="Weldom", url=""), "lm": dict(nom="Leroy Merlin", url=""),
                  "casto": dict(nom="Castorama Saint-Loup", url="")}, groupes={"haut": ("K", "Meuble haut")},
                  trait=CAL.TRAIT / 10)


@functools.cache
def chiffre():
    return chiffrage(meuble())


def articles():
    """La liste d'achats : (nom, référence, quantité, prix unitaire, stock lu)."""
    return [(li["poste"], li["ref"], li["q"], li["pu"], STOCKS.get(li["ref"])) for li in chiffre()["lignes"]]


def total() -> float:
    return chiffre()["total"]


def obstacles():
    """Ce qui entoure le meuble, dans le repère du moteur : murs, plafond, meuble bas, et la porte d'entrée dans ses deux positions."""
    def ici(nom, *b, quand=""):
        return Obstacle(nom, *P.moteur(*b), quand)
    B = bas()
    return [
        ici("mur du fond", P.X1, P.X1 + 10, -10, P.Y1 + 10, 0, P.H),
        ici("mur nord", B.GONDS_X, P.X1, -10, P.Y0, 0, P.H),
        ici("mur sud", B.BOUT_SUD, P.X1, P.Y1, P.Y1 + 10, 0, P.H),
        ici("plafond", 0, P.X1, 0, P.Y1, P.H, P.H + 10),
        ici("plateau du meuble bas", B.PX0, B.PX1, B.PY0, B.PY1, 0, B.Z_DESSUS),
        ici("colonne de prises", B.COL_A[0], P.X1, P.Y0, B.COL_B[1], B.Z_DESSUS, B.Z_DESSUS + B.COL_H),
        ici("vantail de la porte d'entrée", B.GONDS_X - B.EP_VANTAIL, B.GONDS_X, P.Y0, P.PORTE["l"], 0, B.H_VANTAIL,
            quand="porte d'entrée ouverte à 90°"),
    ]


def masses():
    """(caisson vide, ce qu'on soulève à la pose, contenu supposé, charge moyenne par cheville), en kg : lues par le montage et
    les contrôles."""
    vide, contenu = poids(meuble()), sum(c.kg * n for c, n in zip(CHARGES, ETAGERES.values()))
    return vide, poids(meuble(), lambda p: p.repere not in ("K4", "K5", "K6", "K7")), contenu, (vide + contenu) / N_CHEVILLES


def effort():
    """Ce que tire une vis du haut, en daN : sa part du poids, et l'arrachement du caisson qui pivote sur son bord bas."""
    vide, _, contenu, cheville = masses()
    bras = [z - Z_HAUT for z in CHEVILLES_Z]
    tire = (vide + contenu) * (CH["x1"] - CH["x0"]) / 2 * bras[1] / (N_CHEVILLES / 2 * sum(b * b for b in bras))
    return math.hypot(cheville, tire) * 0.981


def vis_dans_rainure():
    """Les vis 4 × 40 qui entrent dans une rainure des portes : (pièce traversée, à combien du chant avant)."""
    rainures = [(x, x + RAINURE["l"], *z) for x in RAINURE["x"] for z in ((_hz1, _hz1 + RAINURE["haut"]), (_hz0 - RAINURE["bas"], _hz0))]
    sortie = []
    for t in TROUS:
        if t["vis"] == "vis40":
            (x0, x1), (z0, z1) = (sorted((t[k], t[k] - 4 * t["n"][i])) for k, i in (("x", 0), ("z", 2)))
            if any(x0 - 0.2 < rx1 and x1 + 0.2 > rx0 and z0 - 0.2 < rz1 and z1 + 0.2 > rz0 for rx0, rx1, rz0, rz1 in rainures):
                sortie.append((t["ra"], t["x"] - CH["x0"]))
    return sortie


def barres_chevalet():
    """Les barres de tasseau du chevalet : 4 montants, 4 traverses de 34 en profondeur, 2 de 75 en largeur, trait de scie compris."""
    reste = []
    for lg in sorted([max(0, cale() - 2 * DE)] * 4 + [34] * 4 + [75] * 2, reverse=True):
        k = next((i for i, r in enumerate(reste) if r >= lg + CAL.TRAIT / 10), None)
        if k is None:
            reste.append(PANNEAUX["G"][0]["L"] / 10 - lg)
        else:
            reste[k] -= lg + CAL.TRAIT / 10
    return len(reste)


def propres():
    """Les contrôles de ce meuble, en plus de ceux du moteur."""
    def juge(bon, titre, mauvais, detail, niveau="bloquant"):
        return Alerte("ok" if bon else niveau, titre if bon else mauvais, detail)
    B, h, r = bas(), cale(), RAINURE
    dits = {o["texte"].split("chevalet de ")[1].split(" posé")[0] for _, _, ops, _ in etapes_montage() for o in ops if "chevalet de " in o["texte"]}
    portes = [b for b in PIECES if b.rep == "K6"]
    haute = max(b.z1 - b.z0 for b in portes) + PATIN + 2 * CHANT_EP
    place, tenue = _hi_h + r["haut"], max(b.z1 for b in portes) + CHANT_EP - _hz1
    entame = vis_dans_rainure()
    libres = [b.nom for b in PIECES if b.rep in ("K4", "K5") for x in TAQUETS_X if not b.x0 + 0.25 <= x <= b.x1 - 0.25]
    libres += [x for x in TAQUETS_X if not _pc["ch_montant"].x0 + 1 <= x <= _pc["ch_montant"].x1 - 1]
    stock = PANNEAUX["G"][0]["lot"] - 1
    sortie = [
        juge(h > 0 and dits == {cm(h)}, f"Chevalet de pose : {cm(h)}, la hauteur entre les deux meubles",
             f"Chevalet de pose : {cm(h)}, le montage dit {', '.join(sorted(dits)) or 'autre chose'}",
             f"Dessus du plateau à {cm(B.Z_DESSUS)}, lu dans la fiche du meuble bas ; dessous du caisson à {cm(Z_HAUT)}. Le couper "
             "sur l'écart mesuré, une fois le meuble bas posé et de niveau."),
        juge(B.PX0 <= CHEVALET_X[0] and CHEVALET_X[1] <= B.PX1, "Chevalet de pose : il pose sur le plateau", "Chevalet de pose : il dépasse du plateau",
             f"Ses pieds vont de {cm(CHEVALET_X[0] - CH['x0'])} à {cm(CHEVALET_X[1] - CH['x0'])} derrière l'avant du caisson."),
        juge(barres_chevalet() <= stock, f"Chevalet de pose : {barres_chevalet()} barres, prises dans le lot de tasseaux", "Chevalet de pose : le lot de tasseaux ne suffit pas",
             f"Il reste {stock} barres du lot après le tasseau de joint. Rien à acheter."),
        juge(CHEVILLES_Z[0] < CHEVILLES_Z[1] - 10, "Fixation : deux rangées au-dessus du carrelage", "Fixation : pas la place de deux rangées au-dessus du carrelage",
             f"À {cm(CHEVILLES_Z[0])} et {cm(CHEVILLES_Z[1])} du sol, carrelage jusqu'à {P.CARRELAGE}."),
        juge(VIS_MUR["L"] >= VIS_MUR["L_min"], f"Vis au mur, si le mur est plein : {VIS_MUR['L']} mm suffisent", f"Vis au mur : {VIS_MUR['L']} mm, trop courtes",
             f"Il en faut {VIS_MUR['L_min']:.0f} : cheville de {VIS_MUR['cheville']}, fond, cale du carrelage et un diamètre de vis (règle Fischer)."),
        juge(place - haute >= 0.1 - 1e-9, "Portes : elles se posent et se retirent", "Portes : trop hautes pour entrer",
             f"{cm(haute)} avec le patin et les deux chants, pour {cm(place)} entre le dessous et le fond de la rainure du haut."),
        juge(tenue >= 0.4 - 1e-9, f"Portes : {cm(tenue * 10)} mm de prise en haut", f"Portes : {cm(tenue * 10)} mm de prise en haut, elles peuvent sortir",
             "Porte posée sur ses patins, 4 mm au moins. En bas, le patin remplit la rainure : c'est lui qui guide la porte."),
        juge(not entame, "Vis : aucune ne traverse une rainure des portes", "Vis : une au moins traverse une rainure des portes",
             "Toutes les vis 4 × 40, longueur comprise." if not entame else
             " ; ".join(sorted({f"{rep}, à {cm(x)} du chant avant" for rep, x in entame})) + "."),
        juge(not libres, "Taquets : tous sous leur étagère", "Taquets : une étagère n'est pas portée",
             f"À {cm(TAQUETS_X[0] - CH['x0'])} et {cm(TAQUETS_X[1] - CH['x0'])} du chant avant du caisson, étagères de "
             f"{cm(CH['retrait'] + 0.5)} à {cm(_hx - 0.3 - CH['x0'])}."),
        juge(TH - r["haut"] >= 0.4 - 1e-9 and TH - r["bas"] >= 0.4 - 1e-9, "Rainures : il reste assez de bois derrière", "Rainures : trop profondes",
             f"{cm((TH - max(r['haut'], r['bas'])) * 10)} mm au plus fin ; 4 au moins."),
        juge(r["x"][1] + r["l"] < CH["x0"] + CH["retrait"], "Rainures : devant le montant central", "Rainures : elles entament le montant central",
             f"Elles finissent à {cm(r['x'][1] + r['l'] - CH['x0'])} du chant avant, le montant commence à {cm(CH['retrait'])}."),
        juge(P.H - Z_HAUT1 >= 1, "Pose : la place de présenter le caisson sous le plafond", "Pose : le caisson touche presque le plafond",
             f"{cm(P.H - Z_HAUT1)} entre le caisson et le plafond, si le plafond est bien à {cm(P.H)}."),
    ]
    coupe = Counter(p.fmt["ref"] for c in plan_de_coupe().values() for p in c["retenu"]["panneaux"])
    achats = {li["ref"]: li["q"] for li in chiffre()["lignes"] if li["panneau"]}
    barres = coupe[PANNEAUX["G"][0]["ref"]]
    sortie.append(juge(coupe == achats and barres <= PANNEAUX["G"][0]["lot"], "Plan de découpe : les mêmes panneaux que la liste d'achats",
                       "Plan de découpe : il ne correspond pas à la liste d'achats", f"{sum(coupe.values()) - barres} tablettes et {barres} barre de tasseau."))
    masse, pose, contenu, cheville = masses()
    sortie.append(Alerte("verifier", f"Masse : ≈ {masse:.0f} kg caisson vide, ≈ {cheville:.0f} kg par vis une fois rempli",
                       f"Calculée sur les panneaux du débit. ≈ {pose:.0f} kg à soulever à deux, sans les étagères, les portes ni le fileur. "
                       f"Avec ≈ {contenu:.0f} kg de contenu supposé, une vis du haut travaille à ≈ {effort():.0f} daN. "
                       f"Il faut une fixation dont la fiche donne {FIXATION_MIN} daN au moins par point, pour le mur trouvé au trou d'essai. Tant que "
                       "le mur n'est pas connu, le caisson ne se pose pas."))
    return sortie


def alertes():
    return sorted(controler(meuble(), obstacles(), chiffre()) + propres(), key=lambda a: list(NIVEAUX).index(a.niveau))


# ================================================================== ⑥ les dessins
# ------------------------------------------------------------------ iso du caisson, et vue éclatée
def iso_meuble(label="Caisson haut, vue iso") -> str:
    return iso.dessin(blocs(), reperes=False, titre=label)


DIAM = {"vis40": (0.4, 0.25), "cheville": (0.6, None)}   # Ø passage, Ø avant-trou (cm)
FACE_NOM = {(0, -1): "face avant", (0, 1): "face arrière", (1, -1): "côté nord", (1, 1): "côté sud",
            (2, -1): "dessous", (2, 1): "dessus"}


def eclate(bl, k=0.7):
    """Écarte chaque pièce du centre du sous-ensemble ; renvoie les pièces déplacées et leur décalage par nom."""
    if len(bl) < 2:
        return bl, {b.nom: (0, 0, 0) for b in bl}
    cx = sum((b.x0 + b.x1) / 2 for b in bl) / len(bl)
    cy = sum((b.y0 + b.y1) / 2 for b in bl) / len(bl)
    cz = sum((b.z0 + b.z1) / 2 for b in bl) / len(bl)
    r, d = [], {}
    for b in bl:
        dx, dy, dz = (((b.x0 + b.x1) / 2 - cx) * k, ((b.y0 + b.y1) / 2 - cy) * k, ((b.z0 + b.z1) / 2 - cz) * k)
        d[b.nom] = (dx, dy, dz)
        r.append(replace(b, x0=b.x0 + dx, x1=b.x1 + dx, y0=b.y0 + dy, y1=b.y1 + dy, z0=b.z0 + dz, z1=b.z1 + dz))
    return r, d


def _sous_ensemble():
    return list(PIECES)


def vue_eclatee(label="Caisson haut, vue éclatée") -> str:
    bl, dec = eclate(_sous_ensemble())
    trs = []
    for t in TROUS:
        if t["a"] in dec:
            dx, dy, dz = dec[t["a"]]
            trs.append(dict(t, x=t["x"] + dx, y=t["y"] + dy, z=t["z"] + dz))
    return iso.dessin(bl, {b.nom for b in bl}, titre=label, trous=trs)


# ------------------------------------------------------------------ pièces seules (cartes)
def piece_seule(rep: str, label: str) -> str:
    b = next(b for b in PIECES if b.rep == rep)
    bb = replace(b, x0=0, x1=b.x1 - b.x0, y0=0, y1=b.y1 - b.y0, z0=0, z1=b.z1 - b.z0)
    return iso.dessin([bb], {bb.nom}, reperes=False, marge=3, titre=label)


# ------------------------------------------------------------------ schémas des étapes
def _cales(xs, ys):
    """Le chevalet de la hauteur de la niche, sous le caisson : deux cadres dans la profondeur, reliés en haut et en bas. Du plus
    loin au plus près de l'œil."""
    r, (x0, x1), (y0, y1), z0, z1 = [], CHEVALET_X, CHEVALET_Y, bas().Z_DESSUS, Z_HAUT
    barres = []
    for y in (y0, y1 - DE):
        barres += [(x0, x1, y, y + DE, z0, z0 + DE)] + [(x, x + DE, y, y + DE, z0 + DE, z1 - DE) for x in (x1 - DE, x0)] + [(x0, x1, y, y + DE, z1 - DE, z1)]
        if y == y0:
            barres += [(x1 - DE, x1, y0 + DE, y1 - DE, z0, z0 + DE), (x1 - DE, x1, y0 + DE, y1 - DE, z1 - DE, z1)]
    for b in (Bloc("cale", "chevalet", *q) for q in barres):
        for fc, nn in iso.faces(b):
            if sum(a * c for a, c in zip(nn, iso.VUE)) > 0:
                r.append(f'<polygon class="ical" points="{iso.pts_svg([iso.proj(*q) for q in fc])}"/>')
    return r


def trous_etape(n, bl):
    noms = {b.nom for b in bl}
    return [t for t in TROUS if t["etape"] == n and t["a"] in noms]


def dessin_etape(n: int) -> str:
    """Le résultat de l'étape n : la première, le caisson seul ; les deux autres avec les murs, le vrai meuble bas (sans
    ce qui se pose après le caisson : colonne de prises, porte, bacs et machine) et les pièces du haut posées jusque-là."""
    ici = [b for b in blocs() if b.etape <= n]
    neuves = {b.nom for b in ici if b.etape == n or n == POSE}
    if n == 1:
        return iso.dessin(ici, neuves, titre=f"Étape {n}", trous=trous_etape(n, ici))
    bl = [b for b in bas().blocs() if b.groupe not in ("colonne", "porte", "bacs", "machine")] + ici
    if n == POSE:
        return iso.dessin(bl, neuves, murs=True, reperes=False, extra=_cales, titre=f"Étape {n}")
    return iso.dessin(bl, neuves, murs=True, titre=f"Étape {n}", trous=trous_etape(n, bl))


def pieces_etape(n):
    """Repères et nombre de pièces de l'étape."""
    return sorted(Counter(b.rep for b in PIECES if b.etape == n).items())


def percages(n):
    """Perçages de l'étape, regroupés par assemblage : (assemblage, trous, pièce traversée, pièce reçue, vis, position)."""
    grp = {}
    for t in TROUS:
        if t["etape"] == n:
            g = grp.setdefault((t["ra"], t["rb"], t["vis"]), dict(q=0, pos=t["pos"]))
            g["q"] += 1
    lignes = []
    for (ra, rb, vis), g in grp.items():
        ou = f"{ra} {NOMS.get(ra, '')}" + (f", vers {rb} {NOMS.get(rb, '')}" if rb else "")
        passage, avant = PERCAGE[vis]
        lignes.append((ou, g["q"], passage, avant, VIS[vis], g["pos"]))
    return lignes


# ------------------------------------------------------------------ faces percées (fiches de pièce)
def trous_de(nom, role):
    """Trous d'une pièce : role "a" (on la traverse) ou "b" (elle reçoit la vis)."""
    return [t for t in TROUS if t[role] == nom]


def face_svg(b, k, s, trous_a, trous_b, label="") -> str:
    """Une face de la pièce à plat : normale k (0 x, 1 y, 2 z), sens s ; trous et entailles cotés depuis le coin bas gauche.
    Dessin schématique : la longueur est ramenée à 100, l'épaisseur des pièces très fines est agrandie pour rester
    lisible ; les cotes, elles, sont vraies (mm)."""
    bornes = [(b.x0, b.x1), (b.y0, b.y1), (b.z0, b.z1)]
    autres = [i for i in range(3) if i != k]
    h = max(autres, key=lambda i: bornes[i][1] - bornes[i][0])
    v = autres[0] if autres[1] == h else autres[1]
    W, H = bornes[h][1] - bornes[h][0], bornes[v][1] - bornes[v][0]
    u0, v0 = bornes[h][0], bornes[v][0]
    sx = 100 / W if W > 25 else 4
    sy = min(max(sx, 9 / H), 90 / H)
    w_, h_ = W * sx, H * sy
    fs = 3.4
    X = lambda u: u * sx                # noqa: E731
    Y = lambda w: h_ - w * sy           # noqa: E731
    o = [f'<rect class="fpc haut" x="0" y="0" width="{w_:.2f}" height="{h_:.2f}"/>']
    for e in b.entailles if k == 2 else ():
        x0, x1, y0, y1 = e
        r_ = {0: (x0, x1), 1: (y0, y1)}
        a0, a1 = r_[h]
        c0, c1 = r_[v]
        o.append(f'<rect class="fent" x="{X(a0 - u0):.2f}" y="{Y(c1 - v0):.2f}" width="{(a1 - a0) * sx:.2f}" '
                 f'height="{(c1 - c0) * sy:.2f}"/>')
    us, vs = set(), set()
    for t, cls in [(t, "fta") for t in trous_a] + [(t, "ftb") for t in trous_b]:
        c = (t["x"], t["y"], t["z"])
        u, w = c[h] - u0, c[v] - v0
        dp, da = DIAM.get(t["vis"], (0.4, 0.25))
        rr = (dp if cls == "fta" else (da or dp)) / 2 * min(sx, sy)
        o.append(f'<circle class="{cls}" cx="{X(u):.2f}" cy="{Y(w):.2f}" r="{min(max(rr, 0.9), 6):.2f}"/>')
        us.add(round(u, 1))
        vs.add(round(w, 1))
    rangs, der = [], []
    for u in sorted(us):                # cotes en bas, sur plusieurs rangs si elles se touchent
        k_ = next((i for i, x in enumerate(der) if X(u) - x > 9), len(der))
        if k_ == len(der):
            der.append(-99)
        der[k_] = X(u)
        y = h_ + (k_ + 1) * (fs + 0.8)
        o.append(f'<line class="fdim" x1="{X(u):.2f}" y1="{h_:.2f}" x2="{X(u):.2f}" y2="{y - fs + .4:.2f}"/>'
                 f'<text class="ftx" x="{X(u):.2f}" y="{y:.2f}" text-anchor="middle" style="font-size:{fs}px">{u * 10:.0f}</text>')
    nb = len(der)
    gauche, der = [], []
    for w in sorted(vs):                # cotes à gauche, décalées si elles se touchent
        k_ = next((i for i, x in enumerate(der) if Y(w) < x - fs), len(der))
        if k_ == len(der):
            der.append(999)
        der[k_] = Y(w)
        o.append(f'<text class="ftx" x="{-1 - k_ * 9:.2f}" y="{Y(w) + fs * .35:.2f}" style="font-size:{fs}px" '
                 f'text-anchor="end">{w * 10:.0f}</text>')
    o.append(f'<text class="ftx muted" x="{w_:.2f}" y="{-1.2:.2f}" text-anchor="end" style="font-size:{fs}px">'
             f'{W * 10:.0f} × {H * 10:.0f}</text>')
    gx = 3 + 9 * max(1, len(der))
    vw, vh = w_ + gx + 2, h_ + fs + 2.5 + nb * (fs + 0.8)
    return (f'<svg class="face" viewBox="{-gx:.2f} {-fs - 2:.2f} {vw:.2f} {vh:.2f}" '
            f'style="max-width:{vw * 2.6:.0f}px" role="img" aria-label="{escape(label or b.rep)}">{"".join(o)}</svg>')


def signature(b):
    """Motif de perçage d'une pièce (coordonnées locales) : deux pièces de même repère et même motif ne font qu'une fiche."""
    m = []
    for role in ("a", "b"):
        for t in trous_de(b.nom, role):
            m.append((role, t["vis"], t["n"], round(t["x"] - b.x0, 1), round(t["y"] - b.y0, 1), round(t["z"] - b.z0, 1)))
    return tuple(sorted(m))


def fiche(b, q) -> str:
    """La fiche d'une pièce : son repère, son nom, sa quantité, ses cotes, ses faces percées et avec quoi elle s'assemble."""
    faces = {}
    for role in ("a", "b"):
        for t in trous_de(b.nom, role):
            k = next(i for i, c in enumerate(t["n"]) if c)
            faces.setdefault((k, t["n"][k]), {"a": [], "b": []})[role].append(t)
    if b.entailles and (2, 1) not in faces:
        faces[(2, 1)] = {"a": [], "b": []}
    dims = sorted((b.x1 - b.x0, b.y1 - b.y0, b.z1 - b.z0), reverse=True)
    lien = Counter()
    for t in trous_de(b.nom, "a"):
        lien[(t["rb"] or "", t["vis"], "dans")] += 1
    for t in trous_de(b.nom, "b"):
        lien[(t["ra"], t["vis"], "depuis")] += 1
    liens = "".join(f'<li>{n} × {escape(VIS[v])} ' + (f'{"dans" if d == "dans" else "venant de"} <b>{r}</b> '
                    f'{escape(NOMS.get(r, ""))}' if r else f'({escape(PERCAGE[v][0])})') + '</li>'
                    for (r, v, d), n in lien.items())
    nom = NOMS.get(b.rep, b.nom)
    figs = "".join(f'<div class="fface"><div class="fnom">{FACE_NOM[(k, s)]}</div>'
                   f'{face_svg(b, k, s, f_["a"], f_["b"], f"{b.rep} {nom}, {FACE_NOM[(k, s)]}")}</div>'
                   for (k, s), f_ in sorted(faces.items()))
    if not figs:
        figs = '<p class="remarque">Aucun perçage.</p>'
    return (f'<div class="fpiece"><div class="ftete"><b class="crep">{b.rep}</b> {escape(nom)}'
            f'<span class="cq">× {q}</span><span class="dims">{" × ".join(f"{d * 10:.0f}" for d in dims)}</span></div>'
            f'{figs}<ul class="fliens">{liens}</ul></div>')


def fiches() -> str:
    """Une fiche par repère et par motif de perçage."""
    tout = _sous_ensemble()
    groupes = {}
    for b in tout:
        if b.rep:
            groupes.setdefault((b.rep, signature(b)), []).append(b)
    return "".join(fiche(v[0], len(v)) for _, v in sorted(groupes.items(), key=lambda t: (t[0][0][0], int(t[0][0][1:]))))


# ------------------------------------------------------------------ calepinage
def tablette_svg(p, k: int) -> tuple[str, str]:
    """(titre, svg) d'un panneau du calepinage : « B » pour la barre de tasseau, « T » pour une tablette."""
    L, l = p.fmt["L"], p.fmt["l"]
    barre = l < 100
    o = [f'<rect class="tb" x="0" y="0" width="{L}" height="{l}"/>']
    for rep, x, y, a, b in p.poses():
        o.append(f'<rect class="pc m{rep[0]} haut" x="{x}" y="{y}" width="{a}" height="{b}"/>')
        if barre:               # tasseau : repère et longueur sur une ligne
            o.append(f'<text class="pt ps" x="{x + a / 2}" y="{y + b / 2 + 13}" style="font-size:36px">{rep}, {a}</text>')
        elif b >= 60 and a >= 140:
            o.append(f'<text class="pt" x="{x + a / 2}" y="{y + b / 2 - 8}">{rep}</text>'
                     f'<text class="pd" x="{x + a / 2}" y="{y + b / 2 + 42}">{a} × {b}</text>')
        elif b >= 40:
            o.append(f'<text class="pt ps" x="{x + a / 2}" y="{y + b / 2 + 12}">{rep}</text>')
    nom = f'{"Barre" if barre else "Tablette"} {k}'
    titre = f'{"B" if barre else "T"}{k}, {L} × {l}, {p.taux() * 100:.0f} % utilisés'
    return titre, (f'<svg viewBox="-4 -4 {L + 8} {l + 8}" role="img" aria-label="{nom}, {L} × {l}">{"".join(o)}</svg>')


# ------------------------------------------------------------------ perçage type
def percage_type() -> str:
    """Coupe d'un vissage type de l'ossature : tasseau traversé (passage + fraisure), tasseau reçu (avant-trou), vis
    5 × 60. Cotes en mm, lues dans PERCAGE."""
    passage, avant = PERCAGE["vis60"]
    ep = DE * 10
    o = [f'<rect class="dg" x="0" y="0" width="60" height="{ep:g}"/>',
         f'<rect class="dg" x="0" y="{ep:g}" width="60" height="40" style="filter:brightness(.92)"/>',
         f'<path class="pvide" d="M27.5 0 L32.5 0 L32.5 {ep:g} L27.5 {ep:g} Z M25 0 L35 0 L32.5 3 L27.5 3 Z"/>',
         f'<path class="pvide" d="M28.5 {ep:g} L31.5 {ep:g} L31.5 {ep + 30:g} L28.5 {ep + 30:g} Z"/>',
         '<path class="pvis" d="M25.2 0 L34.8 0 L32 2.8 L32 56 L30 60 L28 56 L28 2.8 Z"/>']
    for y in range(6, 56, 4):
        o.append(f'<line class="pfil" x1="27.6" y1="{y}" x2="32.4" y2="{y + 2}"/>')
    for y, t in ((ep / 2, f"pièce traversée : {passage}"), (ep + 15, f"pièce reçue : avant-trou {avant}")):
        o.append(f'<text class="ptx" x="64" y="{y:g}">{escape(t)}</text>')
    o.append(f'<text class="ptx muted" x="64" y="{ep + 36:g}">ruban adhésif sur le foret = butée de profondeur</text>')
    return f'<svg viewBox="-4 -6 240 {ep + 50:g}" role="img" aria-label="Perçage type">{"".join(o)}</svg>'


# ------------------------------------------------------------------ pose au mur
def rect(x0, y0, x1, y1, cls, extra=""):
    return f'<rect class="{cls}" x="{f(x0)}" y="{f(y0)}" width="{f(x1 - x0)}" height="{f(y1 - y0)}"{extra}/>'


def cote_h(x0, x1, y, label=None, t=2):
    label = label or cm(abs(x1 - x0))
    return "".join([
        f'<line class="dim" x1="{f(x0)}" y1="{f(y)}" x2="{f(x1)}" y2="{f(y)}"/>',
        f'<line class="dim" x1="{f(x0)}" y1="{f(y - t)}" x2="{f(x0)}" y2="{f(y + t)}"/>',
        f'<line class="dim" x1="{f(x1)}" y1="{f(y - t)}" x2="{f(x1)}" y2="{f(y + t)}"/>',
        text((x0 + x1) / 2, y - 1.6, label, "dimt"),
    ])


def cote_v(y0, y1, x, label=None, t=2):
    label = label or cm(abs(y1 - y0))
    ym = (y0 + y1) / 2
    return "".join([
        f'<line class="dim" x1="{f(x)}" y1="{f(y0)}" x2="{f(x)}" y2="{f(y1)}"/>',
        f'<line class="dim" x1="{f(x - t)}" y1="{f(y0)}" x2="{f(x + t)}" y2="{f(y0)}"/>',
        f'<line class="dim" x1="{f(x - t)}" y1="{f(y1)}" x2="{f(x + t)}" y2="{f(y1)}"/>',
        text(x - 1.6, ym, label, "dimt", extra=f' transform="rotate(-90 {f(x - 1.6)} {f(ym)})"'),
    ])


def _motif(ident):
    return (f'<defs><pattern id="{ident}" width="6" height="6" patternUnits="userSpaceOnUse">'
            '<path d="M0 6 L6 0" style="stroke:var(--muted);stroke-width:.3"/></pattern></defs>')


def _cheville_z():
    return sorted({round(t["z"], 1) for t in TROUS if t["vis"] == "cheville"})


_CAISSON = ' style="fill:var(--cab);fill-opacity:.55;stroke:var(--ink);stroke-width:.5"'


def pose_de_face(label="Pose du caisson haut, de face") -> str:
    """Le mur du fond vu de la salle de bain : carrelage, points de fixation, chevalet sur le plan. Cotes en cm."""
    ch, cr = CH, P.CARRELAGE
    tr = [t for t in TROUS if t["vis"] == "cheville"]
    zs, B = _cheville_z(), bas()
    c0, c1 = CHEVALET_Y
    cal = [(c0, c0 + DE, B.Z_DESSUS, Z_HAUT), (c1 - DE, c1, B.Z_DESSUS, Z_HAUT), (c0 + DE, c1 - DE, Z_HAUT - DE, Z_HAUT),
           (c0 + DE, c1 - DE, B.Z_DESSUS, B.Z_DESSUS + DE)]
    o = [_motif("carreau-face"), rect(0, -P.H, P.Y1, 0, "", ' style="fill:var(--panel);stroke:var(--ink);stroke-width:.4"'),
         rect(0, -cr, P.Y1, 0, "", ' style="fill:url(#carreau-face);stroke:none"'),
         f'<line x1="0" y1="{-cr}" x2="{P.Y1}" y2="{-cr}" style="stroke:var(--ink);stroke-width:.4;stroke-dasharray:2 1.5"/>',
         text(P.Y1 - 2, -cr + 4, f"fin du carrelage {cr}", "lblx", "end"),
         rect(B.PY0, -B.Z_DESSUS, B.PY1, -B.Z_DESSOUS, "top"),
         text(P.Y1 / 2, -B.Z_DESSOUS + 5, "plan de travail", "lblx"),
         rect(ch["y0"], -ch["z1"], ch["y1"], -ch["z0"], "", _CAISSON),
         f'<line x1="{CENTRE}" y1="{-ch["z1"]}" x2="{CENTRE}" y2="{-ch["z0"]}" style="stroke:var(--ink);stroke-width:.3;stroke-dasharray:1 1"/>',
         text(P.Y1 / 2, -(ch["z0"] + 8), "caisson haut (vu à travers)", "lblx")]
    for y0, y1, z0, z1 in cal:
        o.append(rect(y0, -z1, y1, -z0, "dg"))
    o.append(text(c0 + DE + 2, -(B.Z_DESSUS + Z_HAUT) / 2, f"chevalet {cm(cale())}", "lblx", "start"))
    for t in tr:
        o.append(f'<circle cx="{t["y"]:.1f}" cy="{-t["z"]:.1f}" r="1.6" style="fill:var(--ink)"/>')
    o.append(cote_v(-cr, -zs[0], P.Y1 + 5, cm(zs[0] - cr)))
    o.append(cote_v(-zs[0], -zs[-1], P.Y1 + 5, cm(zs[-1] - zs[0])))
    o.append(cote_v(0, -cr, P.Y1 + 12, str(cr)))
    o.append(cote_v(-B.Z_DESSUS, -Z_HAUT, -6, cm(cale())))
    o.append(cote_h(0, 10, -zs[-1] - 4, "10"))
    o.append(cote_h(P.Y1 - 10, P.Y1, -zs[-1] - 4, "10"))
    o.append(text(1, 6, "nord", "lblx muted", "start"))
    o.append(text(P.Y1 - 1, 6, "sud", "lblx muted", "end"))
    return (f'<svg viewBox="-16 {-P.H - 6} {P.Y1 + 34} {P.H + 16}" role="img" aria-label="{escape(label)}">'
            f'{"".join(o)}</svg>')


def pose_en_coupe(label="Pose du caisson haut, en coupe") -> str:
    """Coupe par une cheville : la vis, la cale de l'épaisseur du carrelage, le chevalet sur le plan. Cotes en cm."""
    ch, cr = CH, P.CARRELAGE
    zs, B = _cheville_z(), bas()
    x0 = B.PX0 - 6
    hx = P.X1 - TH
    ep = P.EP_CARRELAGE
    # X1 = surface du carreau ; au-dessus du carrelage, le mur nu est ep plus loin
    o = [_motif("carreau-coupe"), rect(P.X1 + ep, -P.H, P.X1 + 8, 0, "w"),
         rect(P.X1, -cr, P.X1 + ep, 0, "", ' style="fill:url(#carreau-coupe);stroke:var(--ink);stroke-width:.3"'),
         text(P.X1 - 2, -cr + 6, "carrelage", "lblx", "end"),
         rect(B.PX0, -B.Z_DESSUS, B.PX1, -B.Z_DESSOUS, "top"),
         rect(ch["x0"], -ch["z1"], P.X1, -ch["z0"], "", _CAISSON),
         rect(hx, -ch["z1"], P.X1, -ch["z0"], "cab"),
         *(rect(x, -Z_HAUT + DE, x + DE, -B.Z_DESSUS - DE, "dg") for x in (CHEVALET_X[0], CHEVALET_X[1] - DE)),
         *(rect(CHEVALET_X[0], -z - DE, CHEVALET_X[1], -z, "dg") for z in (B.Z_DESSUS, Z_HAUT - DE)),
         text(CHEVALET_X[0] - 1, -(B.Z_DESSUS + Z_HAUT) / 2, "chevalet", "lblx", "end")]
    for z in zs:
        o.append(rect(P.X1, -(z + 2), P.X1 + ep, -(z - 2), "dg"))     # cale de l'épaisseur du carrelage
        o.append(f'<line x1="{hx - 1.5}" y1="{-z}" x2="{P.X1 + ep + 6}" y2="{-z}" style="stroke:var(--ink);stroke-width:.6"/>')
        o.append(rect(P.X1 + ep, -(z + 0.6), P.X1 + ep + 6, -(z - 0.6), "", ' style="fill:var(--tri);fill-opacity:.7"'))
    # étiquettes hors du caisson, à sa gauche, reliées par un trait fin à ce qu'elles nomment
    for y, t, cible in ((-zs[-1] - 3, "vis à travers le fond", hx - 2),
                        (-zs[-1] + 8, f"cale de {cm(ep)} (épaisseur du carrelage)", P.X1 + ep / 2),
                        (-zs[0] + 5, "fixation dans le mur nu", P.X1 + ep + 3)):
        o.append(f'<line class="dim" x1="{f(ch["x0"] - 1.5)}" y1="{f(y - 1.2)}" x2="{f(cible)}" y2="{f(y - 1.2)}"/>')
        o.append(text(ch["x0"] - 2, y, t, "lblx", "end"))
    o.append(cote_h(ch["x0"], P.X1, -P.H - 3, "45"))
    o.append(cote_v(0, -cr, P.X1 + 13, str(cr)))
    o.append(cote_v(-cr, -zs[0], P.X1 + 13, cm(zs[0] - cr)))
    o.append(text(x0, 6, "pièce ←   → mur du fond", "lblx muted", "start"))
    # 2 de plus en haut que l'ancien dessin : la cote « 45 » y sortait du cadre
    # 40 de plus à gauche : les étiquettes sont à la gauche du caisson
    return (f'<svg viewBox="{x0 - 42} {-P.H - 10} {P.X1 + 62 - x0} {P.H + 20}" role="img" '
            f'aria-label="{escape(label)}">{"".join(o)}</svg>')


# ------------------------------------------------------------------ icônes de quincaillerie
ICONES = {
    "vis": '<path d="M4 12h10M14 9v6h3v-6z M6 10l1 4M8 10l1 4M10 10l1 4M12 10l1 4" />',
    "cheville": '<path d="M3 10h14l3 2-3 2H3zM6 10v4M9 10v4M12 10v4"/>',
    "taquet": '<path d="M6 10h6v4H6zM12 9h6v6h-6z"/>',
    "led": '<path d="M2 11h20v3H2zM6 12.5h0M10 12.5h0M14 12.5h0M18 12.5h0"/>',
    "silicone": '<path d="M4 8h12v8H4zM16 10h4l2 2-2 2h-4"/>',
    "chant": '<path d="M4 14a5 5 0 1 1 10 0a5 5 0 1 1-10 0M14 14h7M9 14h0"/>',
}
ICONE = {"vis40": "vis", "patins": "taquet", "colle": "silicone"}      # les autres portent leur nom


def icone(code: str) -> str:
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{ICONES[ICONE.get(code, code)]}</svg>'


# ------------------------------------------------------------------ CSS
# Les règles dont toutes les classes figurent dans un dessin ou dans le HTML d'une vue sont gardées par
# commun/css_dessins.py, préfixées par la pièce. Couleurs en valeur : --dg #D29A68, --haut #9EC9E6, --tile #E9EEF0.
CSS = """
.tb{fill:#E9EEF0;stroke:var(--ink);stroke-width:3}
.pc{stroke:var(--ink);stroke-width:2;fill:var(--cab)}
.pc.mK{fill:var(--tall)}
.pc.mG{fill:#D29A68}
.pc.haut{fill:#9EC9E6}
.pt{font:700 64px var(--ui);fill:var(--ink);text-anchor:middle}
.pt.ps{font-size:40px}
.pd{font:400 40px var(--ui);fill:var(--muted);text-anchor:middle}
svg.face{display:block;width:100%;height:auto}
.fpc{fill:#9EC9E6;stroke:var(--ink);stroke-width:.12}
.fent{fill:var(--panel);stroke:var(--ink);stroke-width:.1;stroke-dasharray:.4 .3}
.fta{fill:var(--ink)}
.ftb{fill:var(--panel);stroke:var(--ink);stroke-width:.12}
.fdim{stroke:var(--muted);stroke-width:.06}
.ftx{fill:var(--ink);font-family:var(--ui);font-variant-numeric:tabular-nums}
.ftx.muted{fill:var(--muted)}
.dg{fill:#D29A68;fill-opacity:.75;stroke:var(--ink);stroke-width:.35}
.pvide{fill:var(--panel);stroke:var(--ink);stroke-width:.3}
.pvis{fill:#B9C2C8;stroke:var(--ink);stroke-width:.35}
.pfil{stroke:var(--ink);stroke-width:.3}
.ptx{font-size:5px;fill:var(--ink)}
.ptx.muted{fill:var(--muted)}
.cab{fill:var(--cab);stroke:var(--ink);stroke-width:.35}
.top{fill:var(--wood);fill-opacity:.55;stroke:var(--ink);stroke-width:.5}
.w{fill:var(--muted);fill-opacity:.55;stroke:var(--ink);stroke-width:.3}
.dim{stroke:var(--muted);stroke-width:.4;fill:none}
.dimt{fill:var(--muted);font-size:4.6px}
.lblx{font-size:3.5px}
.muted{fill:var(--muted)}
.percage svg{display:block;width:100%;max-width:640px;height:auto}
.vignettes{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:8px 0}
.vignette{border:1px solid var(--line);border-radius:4px;background:var(--panel);padding:8px;display:flex;flex-direction:column}
.vignette .cdes{height:96px;display:flex;align-items:center;justify-content:center}
.vignette .cdes svg{max-width:100%;max-height:96px;width:auto;height:96px}
.cpied{display:flex;justify-content:space-between;align-items:baseline;margin-top:6px}
.crep{font:700 18px var(--ui)}
.cq{font:600 15px var(--ui);font-variant-numeric:tabular-nums}
.cnom{font-size:14px;line-height:1.3}
.cdim{font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.besoin{margin:6px 0 4px}
.pieces,.quinc{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.besoin .piece{border:1px solid var(--line);border-radius:999px;padding:1px 10px;background:var(--panel);font-size:14px}
.hw{display:flex;align-items:center;gap:6px;font-size:14px;border:1px solid var(--line);border-radius:4px;padding:3px 10px 3px 4px;background:var(--panel)}
.hw .ico{width:26px;height:26px}
.hw b{white-space:nowrap}
.hw span{color:var(--muted)}
div.ops{margin:8px 0 0}
div.op{display:grid;grid-template-columns:40px minmax(0,1fr);gap:8px;padding:8px 0;border-top:1px solid var(--line)}
div.op:first-child{border-top:none}
.opn{font:700 15px var(--ui);color:var(--muted);font-variant-numeric:tabular-nums}
.opc p{margin:0 0 6px}
.ctrl{border-left:4px solid var(--water);padding:3px 10px;background:var(--panel)}
.att{border-left:4px solid var(--tri);padding:3px 10px;background:var(--panel)}
.ctrl b,.att b{font:700 14px var(--ui);margin-right:6px}
details.perc{margin:10px 0 0}
details.perc summary{cursor:pointer;font-weight:600}
.fiches{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin:8px 0}
.fpiece{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:8px 10px}
.ftete{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline;font-size:15px}
.ftete .cq{margin-left:auto}
.ftete .dims{font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.fface{margin:6px 0}
.fnom{font-size:13px;color:var(--muted)}
.fliens{margin:4px 0 0;padding-left:18px;font-size:14px;color:var(--muted)}
.lg{display:inline-block;width:10px;height:10px;border-radius:50%;vertical-align:-1px;border:1px solid var(--ink)}
.lg.fta{background:var(--ink)}
.lg.ftb{background:var(--panel)}
.lg.fent{border-radius:2px;border-style:dashed}
.pistes{padding-left:20px}
.pistes li{margin:6px 0}
"""
CSS_DOCUMENT = "\n".join((DC.CSS, iso.CSS, CSS))


# ================================================================== ⑦ la page : découpe, montage, achats
def O(texte, ctrl=None, att=None, voir=None):
    return dict(texte=texte, ctrl=ctrl, att=att, voir=voir)


POSE = 2                # l'étape où le caisson monte sur ses cales : pas de nouvelle pièce


@functools.cache
def etapes_montage():
    """Les étapes : (titre, résultat, opérations, quincaillerie {code: quantité})."""
    return [
        ("Caisson haut", "Le caisson assemblé, ses rainures prêtes à recevoir les portes.", [
            O("Percer le mur avec les deux moitiés du fond K8 seules, avant tout assemblage : dessous à "
              f"{cm(Z_HAUT)} du sol sur un trait de niveau. Marquer les six trous, poser les fixations dans le mur nu.", voir="fixer-haut",
              att="Trou d'essai d'abord, et passer le détecteur : les fils des prises de la niche et le tuyau du robinet montent souvent à la "
              "verticale au-dessus d'eux. Sans mur identifié et sans fixation faite pour lui, le caisson ne se pose pas."),
            O(f"Avant l'assemblage, rainurer le dessous du dessus et le dessus du dessous K2 à la défonceuse : deux rainures "
              f"de {RAINURE['l'] * 10:.0f} de large, {RAINURE['haut'] * 10:.0f} de profondeur en haut, "
              f"{RAINURE['bas'] * 10:.0f} en bas (règle de guidage, deux passes). La première est à {RAINURE['bord'] * 10:.0f} du chant avant."),
            O("Au fer à repasser, plaquer le chant blanc sur les chants coupés visibles ; araser au cutter. Enduire de colle MS les chants "
              "cachés, et passer le reste du vernis du meuble bas sur l'aggloméré à nu des rainures : l'air humide le fait gonfler.",
              ctrl="Vernis sec et lisse dans les rainures. Pas de colle : elle freinerait les patins."),
            O("Assembler les côtés K1, le dessus et le dessous K2, le montant K3 et, derrière lui, le tasseau de joint G12 "
              "(sapin, peint avant l'assemblage), vissés en bout à travers le dessus et le dessous."),
            O("Visser les deux moitiés du fond K8, jointes au milieu du tasseau : chacune s'y visse sur toute la hauteur "
              f"(vis 4 × 40, avant-trou Ø 2,5 dans les chants de {TH * 10:.0f}, Ø 3 dans le tasseau).",
              ctrl="Le caisson est d'équerre : ses deux diagonales sont égales."),
         ], {"vis40": N_VIS40, "chant": chants()["par_etape"].get(1, 0), "colle": 1}),
        ("Pose du caisson haut", "Le caisson fixé au mur du fond, au-dessus du carrelage.", [
            O(f"À deux, poser le caisson, vide, sur un chevalet de {cm(cale())} posé sur le plan. La machine n'est pas encore rentrée.",
              voir="fixer-haut"),
            O("Caler plein, de l'épaisseur du carrelage, derrière chacun des six trous.",
              att="Une vis serrée sur un vide plie le fond et ne tient plus la charge."),
            O("Visser le caisson, les deux trous du haut aux coins d'abord, puis les quatre autres ; retirer le chevalet.",
              ctrl="Le dessus du caisson est de niveau."),
         ], {"cheville": N_CHEVILLES}),
        ("Finitions", "Le caisson haut équipé : étagères, portes coulissantes, fileur, lumière.", [
            O(f"Poser les étagères K4 et K5 sur leurs taquets, à {cm(TAQUETS_X[0] - CH['x0'])} du chant avant du caisson et à "
              f"{cm(_hx - 0.3 - TAQUETS_X[1])} du bord arrière de l'étagère, l'entaille du coin arrière autour du tasseau de joint."),
            O("Portes K6 : plaquer le chant sur leurs quatre chants coupés, coller les patins sous leur chant bas, puis les "
              "soulever dans la rainure du haut et les laisser descendre dans celle du bas. Essayer la première avant de couper la seconde.",
              ctrl=f"Porte, patin et chants font {PORTE_FINIE * 10:.0f} mm. Chaque porte glisse sans frotter et ne sort pas de sa rainure basse."),
            O("Mesurer du caisson au plafond, couper le fileur K7 à cette mesure et le coller à la colle MS, sans vis : la rainure des portes passe "
              "dessous. Couper le profil LED et le poser sous le caisson."),
         ], {"taquet": N_TAQUETS, "led": 1, "silicone": 1, "patins": N_PORTES, "chant": chants()["par_etape"].get(3, 0)}),
    ]


def quantites(n: int) -> dict:
    """Quincaillerie de l'étape n ; le chant en rouleaux, compté sur les chants visibles des pièces de l'étape."""
    return {k: q for k, q in etapes_montage()[n - 1][3].items() if q}


def quincaillerie_totale() -> dict:
    """Quincaillerie du montage : somme des étapes ; un rouleau de chant sert à plusieurs étapes, on compte l'achat."""
    q = sum((Counter(quantites(n + 1)) for n in range(len(etapes_montage()))), Counter())
    if "chant" in q:
        q["chant"] = min(q["chant"], chants()["rouleaux"])
    return dict(q)


VUES_PLANS = {"iso": "Vue iso", "eclate": "Vue éclatée", "elevation": "Pose, de face", "coupe": "Pose, en coupe"}
# texte alternatif : l'aria-label de l'ancienne page, puis le texte qui était sous le dessin (figcaption)
ALTS = {
    "iso": "Caisson haut, vue iso",
    "eclate": "Caisson haut, vue éclatée : les pièces écartées du centre, leurs trous marqués",
    "elevation": lambda: f"Pose du caisson haut, de face. Points de fixation (points noirs) tous au-dessus du carrelage, un "
                         f"chevalet de {cm(cale())} sur le plan pour porter le caisson pendant qu'on visse.",
    "coupe": "Pose du caisson haut, en coupe. La fixation traverse le fond du caisson et entre dans le mur nu, au-dessus du "
             "carrelage ; le chevalet tient le caisson à la bonne hauteur.",
}


def alt(k: str) -> str:
    a = ALTS[k]
    return a() if callable(a) else a


# ------------------------------------------------------------------ Plans
def _plans() -> dict[str, Vue]:
    ch = CH
    scenes = {"iso": iso_meuble(alt("iso")), "eclate": vue_eclatee(alt("eclate")),
              "elevation": pose_de_face(alt("elevation")), "coupe": pose_en_coupe(alt("coupe"))}
    dessins = [DessinMeuble(k, VUES_PLANS[k], scenes[k], mesure=k in ("elevation", "coupe"),
                            iso=k in ("iso", "eclate")) for k in VUES_PLANS]
    return vues_plans(dessins, "Meuble haut",
                     formule=f"{cm(ch['y1'] - ch['y0'])} × {cm(ch['x1'] - ch['x0'])}, de {cm(ch['z0'])} à {cm(ch['z1'])} du sol")


# ------------------------------------------------------------------ Découpe
def _debit() -> str:
    cols = (Colonne("Rep.", "repere"), Colonne("Pièce"), Colonne("Qté", "nombre"), Colonne("Longueur", "cote"),
            Colonne("Largeur", "cote"), Colonne("Usinages, remarques", "note"))
    lignes = lignes_debit()
    tab = tableau_debit(cols, [(p["rep"], p["nom"], p["q"], p["L"], section(p), p["u"]) for p in lignes], titre="Pièces")
    mats = []
    for m in sorted({p["mat"] for p in lignes}):
        nom, usage = MATERIAUX[m]
        mats.append(f"<li><b>{m}</b>, {escape(nom)} : {escape(usage)}</li>")
    surf = {}
    for p in lignes:
        if p["mat"] not in "EG":
            surf[p["mat"]] = surf.get(p["mat"], 0) + p["q"] * p["L"] * p["l"] / 1e6
    tot = ", ".join(f"{m} {virg(v, 2)} m²" for m, v in sorted(surf.items()))
    ml = sum(p["q"] * p["L"] for p in lignes if p["mat"] == "G") / 1000
    if ml:
        tot += f", G {virg(ml, 2)} m linéaires"
    return (tab + f"<ul>{''.join(mats)}</ul>"
            + f'<p class="remarque">Cotes en mm, pièces finies. Surfaces nettes : {tot}.</p>')


def _calepinage() -> str:
    seul = plan_de_coupe()
    tas, tab = seul[STOCK["G"]], seul[STOCK["K"]]
    g12 = next(p for p in lignes_debit() if p["rep"] == "G12")
    barres = [Calepin(*tablette_svg(p, k + 1)) for k, p in enumerate(tas["retenu"]["panneaux"])]
    tablettes = [Calepin(*tablette_svg(p, k + 1)) for k, p in enumerate(tab["retenu"]["panneaux"])]
    n = rouleaux_chant()
    lot = lettres(PANNEAUX["G"][0]["lot"])
    return (calepinage(barres, "Barre de tasseau")
            + f"<p>Tasseau de joint du fond G12 ({g12['L']} mm) : tronçonné dans une barre de {PANNEAUX['G'][0]['L']} "
              f"(lot de {lot} au magasin). Trait de scie de {CAL.TRAIT} mm compté.</p>"
            + calepinage(tablettes, "Tablettes mélaminées")
            + f"<p>Tablettes mélaminées du caisson haut : refente en bandes sur la longueur, puis tronçonnage (trait de "
              f"scie de {CAL.TRAIT} mm compté). Chants coupés visibles plaqués de chant thermocollant : "
              f"{virg(metres_chant(), 2)} m, chants d'usine des tablettes tournés vers l'extérieur ; "
              f"{lettres(n)} rouleau{'x' if n > 1 else ''} de {cm(CHANT['rouleau'] / 1000)} m.</p>"
            + '<p class="remarque">Faire débiter au magasin (service « découpe bois », tarif à demander) ou à la scie '
              "circulaire sur rail.</p>")


def _percages() -> str:
    return ("<h2>Perçages pièce par pièce</h2>"
            "<p>Chaque pièce à plat, face par face, cotes en mm depuis le coin en bas à gauche ; la vue éclatée du caisson "
            'est dans <a href="#iso?k=eclate">Iso</a>. <span class="lg fta"></span> on perce à travers (passage, '
            'fraisure ou lamage) ; <span class="lg ftb"></span> avant-trou de la vis qui arrive ; '
            '<span class="lg fent"></span> entaille.</p>'
            f'<div class="fiches">{fiches()}</div>')


def _decoupe() -> str:
    return _debit() + _calepinage() + _percages()


# ------------------------------------------------------------------ Montage
def _outils() -> str:
    r = RAINURE
    lst = [
        "perceuse-visseuse et embouts cruciformes PZ2",
        "forets bois Ø 2,5 et 4 ; fraise à noyer",
        "défonceuse et règle de guidage : rainures des portes",
        f"fraise droite Ø {r['l'] * 10:.0f} (ou Ø {r['l'] * 5:.0f} en deux passes) : la vôtre",
        "scie circulaire et règle de guidage pour les tablettes mélaminées (ou découpe en magasin)",
        "fer à repasser (chant thermocollant) et cutter",
        "gabarit à taquets et foret Ø 5 avec butée (trous des étagères)",
        "perceuse à percussion ou perforateur, et le foret que demande la fixation choisie",
        "détecteur de câbles et de tuyaux (les prises de la niche et le robinet sont juste en dessous)",
        "niveau à bulle de 60 ou plus, mètre, crayon",
        f"un chevalet de {cm(cale())}, fait avec {barres_chevalet()} barres du lot de tasseaux et des chutes de mélaminé vissées aux angles ; escabeau",
        "deux personnes pour présenter le fond, puis le caisson",
    ]
    return "<ul>" + "".join(f"<li>{escape(o)}</li>" for o in lst) + "</ul>"


def _pieces() -> str:
    cartes = "".join(
        f'<div class="vignette"><div class="cdes">{piece_seule(p["rep"], p["nom"])}</div><div class="cpied">'
        f'<b class="crep">{p["rep"]}</b><span class="cq">{p["q"]} ×</span></div><div class="cnom">{escape(p["nom"])}</div>'
        f'<div class="cdim">{p["L"]} × {p["l"]} × {p["e"]}</div></div>' for p in lignes_debit())
    return (f'<h2>Pièces</h2><div class="vignettes">{cartes}</div>'
            '<p class="remarque">Cotes en mm (longueur × largeur × épaisseur) ; usinages dans la <a href="#decoupe">découpe</a>.</p>')


def _puces_quinc(q: dict) -> str:
    return "".join(f'<span class="hw">{icone(k)}<b>{n} ×</b><span>{escape(QUINCAILLERIE[k])}</span></span>'
                   for k, n in q.items())


def _quincaillerie() -> str:
    return f'<h2>Quincaillerie</h2><div class="quinc">{_puces_quinc(quincaillerie_totale())}</div>'


def _comment_percer() -> str:
    return ('<h2>Comment percer</h2>'
            f'<div class="percage">{percage_type()}</div><ul class="pistes">'
            '<li><b>Toujours deux forets</b> : dans la pièce qu’on traverse, un trou du diamètre de la vis (la vis serre '
            'les pièces au lieu de les écarter), fraisé pour noyer la tête ; dans la pièce reçue, un avant-trou plus fin '
            '(le bois massif ne fend pas, l’aggloméré n’éclate pas). Les diamètres de chaque vissage sont dans le tableau '
            'Perçages de l’étape.</li>'
            '<li><b>Où</b> : chaque étape dessine les trous (points noirs sur la face par où on perce). En bout de pièce, '
            'les trous sont dans l’axe, répartis sur la section ; le long d’une pièce, un trou près de chaque bout puis '
            f'au plus tous les {PAS} cm.</li>'
            '<li><b>Percer droit</b> : serrer les deux pièces en place (serre-joint, équerre), percer à travers la '
            'première jusque dans la seconde avec le foret fin, puis repercer la première au diamètre de la vis, fraiser, '
            'visser (sans colle).</li>'
            '<li><b>Profondeur</b> : un ruban adhésif sur le foret, à la profondeur donnée dans le tableau Perçages '
            'de l’étape.</li></ul>')


def _operation(n: int, k: int, o: dict) -> str:
    voir = " Voir « Fixer le caisson haut au mur », plus bas." if o["voir"] == "fixer-haut" else ""
    ctrl = f'<p class="ctrl"><b>Contrôle</b> {escape(o["ctrl"])}</p>' if o["ctrl"] else ""
    att = f'<p class="att"><b>Attention</b> {escape(o["att"])}</p>' if o["att"] else ""
    return (f'<div class="op"><span class="opn">{n}.{k}</span><div class="opc"><p>{escape(o["texte"])}{voir}</p>'
            f'{ctrl}{att}</div></div>')


def _table_percages(n: int) -> str:
    lignes = percages(n)
    if not lignes:
        return ""
    corps = "".join(f'<tr><td>{escape(ou)}</td><td class="num">{q}</td><td>{escape(pas)}</td><td>{escape(avant)}</td>'
                    f'<td>{escape(vis)}</td><td>{escape(pos)}</td></tr>' for ou, q, pas, avant, vis, pos in lignes)
    return ('<details class="perc" open><summary>Perçages</summary><div class="defile"><table><thead><tr>'
            '<th>Assemblage (on perce la première pièce)</th><th class="num">Trous</th><th>Pièce traversée</th>'
            '<th>Pièce reçue</th><th>Vis</th><th>Position</th></tr></thead>'
            f'<tbody>{corps}</tbody></table></div></details>')


def _etape(n: int) -> Etape:
    titre, but, ops, _ = etapes_montage()[n - 1]
    pieces = "".join(f'<span class="piece"><b>{r}</b> × {q}</span>' for r, q in pieces_etape(n))
    quinc = _puces_quinc(quantites(n))
    besoin = ""
    if pieces or quinc:
        besoin = ('<div class="besoin">' + (f'<div class="pieces">{pieces}</div>' if pieces else "")
                  + (f'<div class="quinc">{quinc}</div>' if quinc else "") + "</div>")
    lis = "".join(_operation(n, k + 1, o) for k, o in enumerate(ops))
    corps = f'<p><b>Résultat</b> {escape(but)}</p>{besoin}<div class="ops">{lis}</div>{_table_percages(n)}'
    return Etape(titre, corps, dessin_etape(n))


def _fixation() -> str:
    vide, pose, contenu, cheville = masses()
    zf = sorted({round(t["z"]) for t in TROUS if t["vis"] == "cheville"})
    etapes_ = [
        f"<b>Où</b> : six vis à travers le fond K8, toutes au-dessus du carrelage (il s'arrête à {P.CARRELAGE}) : deux "
        f"rangées de trois, à {zf[0]} et {zf[-1]} du sol, à 10 des côtés et de part et d'autre du montant central. Le "
        "carreau n'est jamais percé.",
        "<b>Le mur</b> : faire un trou d'essai dans la zone cachée par le caisson, puis choisir la fixation dans le tableau plus bas, sur sa fiche : "
        f"{FIXATION_MIN} daN au moins par point. Rien n'est acheté d'avance. En cas de doute sur le mur, ne pas poser.",
        f"<b>L'épaisseur du carrelage</b> : le relevé est pris sur le carreau ; au-dessus de {P.CARRELAGE}, le mur nu est "
        f"en retrait d'environ {cm(P.EP_CARRELAGE)} (carreau + colle, à mesurer au bord du carrelage). Le fond du "
        "caisson s'appuie sur le carreau en bas ; derrière chaque point de fixation, empiler des cales jusqu'à cette épaisseur, sans "
        "vide, pour que le caisson reste d'aplomb et ne se tord pas "
        "en serrant. Longueur des vis dans un mur plein (règle du fabricant Fischer : cheville + épaisseur fixée + un "
        f"diamètre de vis) : {VIS_MUR['cheville']} + {TH * 10:.0f} de fond + {P.EP_CARRELAGE * 10:.0f} de cale + "
        f"{VIS_MUR['d']} = {VIS_MUR['L_min']:.0f} au moins, d'où des vis de {VIS_MUR['L']} et des trous de "
        f"{VIS_MUR['trou']} dans le mur.",
        "<b>Les réseaux</b> : passer le détecteur sur toute la zone avant de percer ; les fils des prises de la niche "
        "et le tuyau du robinet montent souvent à la verticale au-dessus d'eux.",
        f"<b>Marquer et percer, avant l'assemblage</b> : à deux, tenir les deux moitiés du fond K8 contre le mur, dessous à {cm(Z_HAUT)} du sol sur un "
        "trait de niveau, à 0,5 de chaque mur, 2 mm entre elles. Marquer à travers les six trous Ø 6, fraisés côté intérieur, retirer le fond, "
        "percer (percussion seulement dans un mur plein) et poser les fixations. Le caisson ne se lève ainsi qu'une fois.",
        f"<b>Présenter</b> : une fois le meuble bas posé, mesurer du plan au trait, et faire à cette mesure un chevalet de {cm(cale())} : deux cadres "
        f"en tasseau de {cm(CHEVALET_X[1] - CHEVALET_X[0])} de profond, reliés par deux traverses. À deux, y poser le caisson et le plaquer au mur du fond.",
        "<b>Visser</b> : caler, visser d'abord les deux trous du haut aux coins, contrôler le "
        "niveau, puis les quatre autres. Retirer le chevalet.",
        f"<b>Charge</b> : caisson vide ≈ {vide:.0f} kg, dont ≈ {pose:.0f} à soulever à deux (étagères, portes et fileur posés après). "
        f"Avec ≈ {contenu:.0f} kg de contenu supposé, ≈ {cheville:.0f} kg par vis en moyenne ; une vis du haut travaille à ≈ {effort():.0f} daN, arrachement compris. "
        "Fixation à choisir après le trou d'essai.",
    ]
    murs = "".join(f'<tr><td>{escape(m)}</td><td class="num">{escape(c)}</td><td>{escape(q)}</td></tr>' for m, c, q in MURS)
    return ("<h2>Fixer le caisson haut au mur</h2>"
            '<p class="actions"><a class="btn" href="#plans?k=elevation">Pose, de face</a>'
            '<a class="btn" href="#plans?k=coupe">Pose, en coupe</a></p>'
            '<ol class="pistes">' + "".join(f"<li>{e}</li>" for e in etapes_) + "</ol>"
            '<div class="defile"><table><thead><tr><th>Mur trouvé</th><th class="num">Repère, traction</th><th>Ce qu\'on fait</th></tr></thead>'
            f"<tbody>{murs}</tbody></table></div>"
            + note_source(f'Repère : cheville nylon <a href="{SX}">Fischer SX 8 × 40</a>, fiche de 2017, vis Ø 6. Ce n\'est pas la fixation à acheter : '
                          "seulement ce que chaque mur change."))


def _montage() -> str:
    n = len(etapes_montage())
    intro = (f"<p>{n} étapes, dans l'ordre. Chacune dit d'abord ce qu'on obtient et ce qu'il faut sous la main, puis "
             "donne les opérations une à une avec leurs cotes ; <b>Contrôle</b> : ce qu'on vérifie avant de passer à la "
             "suite ; <b>Attention</b> : le piège. Dessous, le dessin du résultat de l'étape : les pièces de l'étape en "
             "orange, les trous à percer en points noirs.</p>")
    return (intro + ordre_conseille() + _pieces() + _quincaillerie() + _comment_percer()
            + etapes([_etape(i) for i in range(1, n + 1)], titre="Étapes", outils=_outils())
            + _fixation())


# ------------------------------------------------------------------ Achats
def _achats() -> str:
    return ("<h2>Meuble haut</h2>"
            f"<p>Le caisson haut, acheté seul, coûte <b>{prix(total())}</b>. Sa liste est celle que suit la découpe de "
            "cette page : tout le caisson, K1 et G12 compris. Pour les deux meubles ensemble, voir le total plus bas.</p>"
            "<p><b>La fixation au mur n'est pas comptée</b> : elle se choisit après le trou d'essai. Le chevalet se fait avec les tasseaux du lot.</p>"
            + tableau_achats([Achat(nom, ref, q, pu, note_article(q, pu, st)) for nom, ref, q, pu, st in articles()],
                             "Total du meuble haut", arrondi=False)
            + note_source("À vérifier en magasin : le profil blanc, compté au prix de la version noire (14,90 €, lu en ligne le 22/12/2026), et les "
                          "cales, dont la fiche ne donne pas les épaisseurs. Leroy Merlin et Castorama : stock non lu.")
            + deux_meubles({"bas": "../meuble-bas/#achats", "haut": ""}))


# ================================================================== ⑧ l'explication
def _chapo() -> str:
    return (f"Le caisson de {cm(Z_HAUT)} à {cm(Z_HAUT1)}, au-dessus de la niche : serviettes au nord, pharmacie au "
            f"sud, {lettres(N_PORTES)} portes coulissantes, fileur jusqu'au plafond. Fixé au mur du fond, "
            'au-dessus du carrelage. <a href="../../archives/sdb-meuble-v4-haut.html">La version précédente</a> reste dans '
            "les archives.")


def _alcove() -> str:
    return ("<h2>Alcôve</h2>"
            f"<p>Salle de bain, alcôve de {P.Y1} de large au mur du fond, entre un mur de retour de {P.ALCOVE['nord']} "
            f"au nord et un de {P.ALCOVE['sud']} au sud (cm). Le meuble haut est le seul meuble de cette page ; le "
            'meuble bas a la sienne, et leurs achats se lisent ensemble dans <a href="#achats">Achats</a>.</p>')


def _materiaux() -> str:
    mm = lambda v: f"{v * 10:.0f}"          # noqa: E731
    corps = "".join(
        f'<tr><td><b>{escape(m["nom"])}</b>{" (retenu)" if m["retenu"] else ""}</td><td class="num">{mm(m["ep"])}</td>'
        f'<td>{escape(m["format"])}</td><td>{escape(m["qualites"])}</td><td>{escape(m["defauts"])}</td>'
        f'<td>{escape(m["finition"])}</td><td class="num">{prix(m["prix"])}</td>'
        f'<td>{escape(m["magasin"])}{" réf. " + m["ref"] if m["ref"] else ""}</td></tr>' for m in MATERIAUX_HAUT)
    r = next(m for m in MATERIAUX_HAUT if m["retenu"])
    return ("<h2>Matériaux possibles</h2>"
            "<p>Le caisson haut est au-dessus de la niche, loin des projections : il ne prend presque pas d'eau. Pas "
            "besoin de vernis marin ni de bois massif ; un panneau de "
            f'{mm(min(m["ep"] for m in MATERIAUX_HAUT))} ou {mm(max(m["ep"] for m in MATERIAUX_HAUT))} mm suffit. '
            "Un panneau brut se peint (sous-couche, puis deux couches).</p>"
            '<div class="defile"><table><thead><tr><th>Panneau</th><th class="num">Ép. (mm)</th><th>Format</th>'
            "<th>Qualités</th><th>Défauts</th><th>Finition</th><th class=\"num\">Prix</th><th>Magasin</th></tr></thead>"
            f"<tbody>{corps}</tbody></table></div>"
            f'<p><b>Retenu : {escape(r["nom"].lower())}</b>. Le moins cher qui convient : {escape(r["qualites"])}, rien à '
            f'peindre. Son défaut ({escape(r["defauts"])}) compte peu à cette hauteur : {escape(r["finition"])}. '
            "Choix laissé au constructeur.</p>"
            + note_source(f"Prix TTC du panneau entier relevés en ligne le {RELEVE_V6}, stock non lu."))


def _portes() -> str:
    ecart = RAINURE["entre"] + RAINURE["l"] - TH
    return ("<h2>Portes</h2>"
            f"<p>Portes sans prise de main pour l'instant, choix du client. Des cuvettes encastrées peuvent s'ajouter plus tard : il y a {cm(ecart * 10)} mm "
            f"entre les deux portes et {TH * 10:.0f} mm de bois, donc une cuvette qui affleure et ne traverse pas la porte. Les poser au bord extérieur "
            "de chaque porte, hors du recouvrement.</p>")


def vue_explication() -> Vue:
    pieces = lignes_debit()
    stats = [(prix(total()), "Meuble haut entier"),
             (f"{cm(Z_HAUT)} à {cm(Z_HAUT1)}", "Hauteur du caisson (cm)"),
             (str(len(etapes_montage())), "Étapes de montage"),
             (f"{sum(p['q'] for p in pieces)}", f"Pièces, en {len(pieces)} repères")]
    return vue_lecture("explication", tete(_chapo()) + chiffres(stats) + _alcove() + _portes() + _materiaux()
                       + note_source("Repère : origine à l'angle nord-ouest intérieur, x vers l'est, y vers le sud, z "
                                     "depuis le sol, cotes en cm (débit en mm)."))

# ================================================================== ⑨ les changements et le document
CHANGEMENTS = [
    ("V6.10", "22/12/2026", "Achats : sur téléphone, les prix des deux meubles se voient sans faire glisser le tableau. Meuble, cotes et prix inchangés."),
    ("V6.9", "22/12/2026", "Corrections de la relecture de faisabilité, aspect inchangé. Portes coupées à 86,8 au lieu de 87,5 : le patin et les chants n'étaient pas comptés, elles n'entraient pas. Vis des côtés sorties des rainures, rainures à 10 mm du bord au lieu de 5, taquets sous les étagères, fileur collé. Fixation au mur choisie après le trou d'essai : le conseil pour mur creux est retiré, chevilles et vis au mur sortent des achats. Le mur se perce avec le fond seul et le caisson se lève une fois, sur un chevalet. Profil LED, cales et colle ajoutés aux achats."),
    ("V6.8", "22/12/2026", "Montage : la masse du caisson est calculée (≈ 62 kg vide, ≈ 36 à soulever à deux, ≈ 20 par cheville une fois rempli) au lieu de 25 estimés ; chevilles à choisir après le trou d'essai. Panneau de droite sans cadre blanc ; sur téléphone, les perçages pièce par pièce se lisent de nouveau (les fiches s'empilaient en bas de l'écran). Meuble, cotes et prix inchangés."),
    ("V6.7", "22/12/2026", "Deux onglets de plus : 3D (tourner le meuble, ouvrir ses portes, choisir une pièce) et Contrôles (ce qui est vérifié, ce qui reste à mesurer sur place, le plafond d'abord). Dessin, cotes, débit, achats et prix inchangés."),
    ("V6.6", "22/12/2026", "Cales de pose corrigées : 66 au lieu de 70,7. La notice se réglait encore sur l'ancien meuble bas (plan à 87,3) ; elle lit maintenant le vrai (plan à 92). Dessins de pose et des étapes refaits avec le vrai meuble bas, étapes numérotées de 1 à 3, conseil de perçage du plan retiré. Ni les pièces ni les achats ne changent."),
    ("V6.5", "17/11/2026", "Plans séparés en deux onglets : Plans (dessins cotés, avec Mesurer) et Iso (vues axonométriques : iso et éclatée)."),
    ("V6.4", "04/11/2026", "Liste d'achats sortie dans une page à part, pour les deux meubles."),
    ("V6.3", "04/11/2026", "Meuble haut sorti en page autonome, avec sa propre découpe et ses propres achats ; les autres documents du meuble linge sont archivés."),
]

# version figée du meuble haut (archives/), puis celles des deux meubles ; libellé : texte du lien de l'historique
FIGEES = (("V6.2", "archives/sdb-meuble-v4-haut.html"),) + FIGEES_COMMUNES


def vues(variante: str) -> dict[str, Vue]:
    if variante != "":
        raise ValueError(f"meuble haut : variante « {variante} » inconnue (une seule, d'id vide)")
    return {**_plans(), "3d": vue_3d(meuble(), "Meuble haut", prix(total()), ("porte des serviettes",)),
            "decoupe": vue_lecture("decoupe", _decoupe()), "montage": vue_lecture("montage", _montage()),
            "achats": vue_lecture("achats", _achats()), "controles": vue_controles(meuble(), alertes()), "explication": vue_explication()}


def _document():
    from commun.modele import Changement, Document, Variante
    variante = Variante("", "Meuble haut", VERSION, tuple(Changement(*c) for c in CHANGEMENTS), FIGEES)
    return Document("sdb", "meuble-haut", "Meuble haut", "construction", (variante,), vues, css=CSS_DOCUMENT)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
