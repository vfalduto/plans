"""Les étagères du mur ouest du salon, au-dessus de l'enfilade : tout ce qui est propre au meuble est ici, une seule fois.

Dans l'ordre : ① les cotes, avec leur origine, et les bruts achetés ; ② les tablettes et les quatre dispositions ;
③ l'accroche (entaille, chevilles, rainure, vis au mur) : tout ce qui tient les tablettes, à remplacer d'un bloc ; ④ la
fiche : planches, débit, achats, contrôles ; ⑤ les dessins ; ⑥ les vues ; ⑦ l'explication ; ⑧ les rendus, les
changements et le document du site.

Changer une cote ici met à jour les plans, la 3D, le débit, les achats, les contrôles, le plan du salon et les volumes
des rendus. La place et les cotes de l'enfilade viennent de meubles/enfilade.py. Guide : docs/meubles.md.

Cotes en cm, repère du salon : x depuis le mur ouest, y vers le sud depuis le mur nord, z depuis le sol.
"""
import copy
import functools
import math
import re
from dataclasses import replace
from html import escape
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Sequence

from commun.blocs import (Achat, SectionAchats, a_verifier, achats, chiffres, euros, materiaux, note_source, tete, total_achats,
                          vue_lecture)
from commun.blocs_construction import (Calepin, Colonne, DessinMeuble, Etape, calepinage, etapes, rendus_meuble,
                                       tableau_debit, vues_plans)
from commun.dessin import f, rect, text
from commun.meuble import MATIERES, Charge, Cotes, Meuble, Piece, Planche, calepiner, cote, prix, volumes
from commun.meuble_controles import NIVEAUX as GRAVITES, Alerte, Obstacle, controler
from commun.meuble_dessins import cote_h, cote_v, en_cm, iso_svg
from commun.meuble_pages import vue_3d, vue_controles
from commun.modele import Camera, Vue
from commun.rendu_cache import CacheRendu
from meubles import enfilade
from meubles.enfilade import ENFILADE as EN
from pieces.salon.piece import PASSAGE, Bloc, H, L as L_SALON, P as P_SALON

VERSION = "V1.12"
DATE = "29/10/2026"          # relevé des prix (WebSearch, fiches en ligne ; stock non vérifié)
NATURE = "fabriqué"
ETAT = "à construire, accroche à revoir"
RENDUS_SITE = Path(__file__).resolve().parents[1] / "site" / "salon" / "etageres" / "rendus"

# ================================================================== ① les cotes et les bruts achetés
# Montants verticaux en bois massif peint en noir, vissés au mur, qui ne touchent ni le sol ni l'enfilade ; tablettes en
# chêne massif posées sur deux montants ou plus. Cinq montants centrés sur l'enfilade.
FICHE_TASSEAU = "https://www.weldom.fr/p/tasseau-sapin-nord-240x69x44-9000489"
FICHE_PLAN = "https://www.castorama.fr/plan-de-travail-en-chene-massif-l-250-x-l-65-x-ep-2-6-cm/3428350070417_CAFR.prd"

COTES = Cotes()   # COTES(nom, valeur, origine : mesurée, fiche, supposée ou choisie, détail) note la cote et rend sa valeur
COTES("Hauteur sous plafond", H, "mesurée", "relevé du propriétaire")
COTES("Cloison ouest", "nature inconnue", "supposée",
      "plaque de plâtre, carreau ou brique : percer un trou d'essai avant d'acheter les chevilles", critique=True)
PAS = COTES("Écart entre deux montants", 55, "choisie", "d'axe en axe ; 60 si la cloison est une plaque sur ossature")
MONTANTS = dict(n=5, pas=PAS, l=COTES("Largeur d'un montant", 4.5, "choisie"), p=COTES("Profondeur d'un montant", 7, "choisie"),
                z0=COTES("Bas des montants", 110, "choisie", "au-dessus du sol ; ils ne touchent pas l'enfilade"),
                z1=COTES("Haut des montants", 229, "choisie", "ils ne touchent pas le plafond"),
                bois="pin massif raboté, peint en noir mat")
_c = (EN["y0"] + EN["y1"]) / 2
MONTANTS["axes"] = [_c + (i - (MONTANTS["n"] - 1) / 2) * PAS for i in range(MONTANTS["n"])]
ETAGERES = dict(p=COTES("Profondeur des tablettes", 32, "choisie", "deux bandes par plan de travail de 65"),
                ep=COTES("Épaisseur des tablettes", 2.7, "choisie", "celle du dessin ; le plan de chêne acheté fait moins"),
                debord=COTES("Débord des tablettes", 12, "choisie", "au-delà de l'axe du dernier montant"), x0=0)
ETAGERES["x1"] = ETAGERES["x0"] + ETAGERES["p"]
MO, ET = MONTANTS, ETAGERES
L_MONTANT = MONTANTS["z1"] - MONTANTS["z0"]
CHARGE_LIVRES = COTES("Livres, en kg par mètre de tablette", 25, "supposée", "tablette pleine, ordre de grandeur")

# bruts achetés (sections du commerce) et traits de scie
PANNEAU = dict(l=250, p=65, ep=COTES("Épaisseur du plan de chêne acheté", 2.6, "fiche", "plan de travail Castorama", url=FICHE_PLAN),
               nom="plan de travail chêne massif lamellé-collé abouté 250 × 65 × 2,6")
TASSEAU = dict(l=COTES("Longueur réelle d'un tasseau", 239, "fiche", "tasseau Weldom : deux montants y tiennent à 7 mm près", url=FICHE_TASSEAU),
               s=(4.4, 6.9), nom="tasseau sapin du Nord raboté 240 × 69 × 44 (longueur réelle 2,39)")
KERF, KERF_METAL, DRESSAGE = 0.3, 0.15, 0.5   # scie circulaire, scie à métaux, recoupe d'équerre des bouts de panneau
COTES("Trait de scie", KERF, "supposée", "à lire sur la lame")
BANDE = PANNEAU["l"] - DRESSAGE                  # longueur utile d'une bande refendue

# charges : part de chaque tablette reprise par chaque montant (poutre continue sur appuis égaux, charge uniforme ;
# coefficients des réactions × pas, plus le débord aux deux bouts)
COEF = {1: (0.5, 0.5), 2: (0.375, 1.25, 0.375), 3: (0.4, 1.1, 1.1, 0.4), 4: (0.393, 1.143, 0.929, 1.143, 0.393)}
KG_M = CHARGE_LIVRES + ETAGERES["p"] / 100 * ETAGERES["ep"] / 100 * 700   # kg par mètre de tablette pleine, chêne compris
KG_MONTANT = L_MONTANT / 100 * MONTANTS["l"] / 100 * MONTANTS["p"] / 100 * 450

# achats (prix TTC, DATE) : statut « relevé » (prix lu sur la fiche en ligne) ou « estimé » ; magasins dans l'ordre
# Weldom, Leroy Merlin, Castorama ; stock non vérifié (à faire en magasin). La liste des articles, dont les quantités
# dépendent de la disposition, est dans achats() de l'ancien générateur.
MAGASINS = {
    "weldom": dict(nom="Weldom Marseille Saint-Barnabé", adresse="90 rue François Scaramelli, 13012 Marseille",
                   url="https://www.weldom.fr/m/weldom-marseille-saint-barnabe"),
    "leroy": dict(nom="Leroy Merlin", adresse="", url="https://www.leroymerlin.fr/"),
    "castorama": dict(nom="Castorama", adresse="", url="https://www.castorama.fr/"),
}
SURF_PEINT = MONTANTS["n"] * L_MONTANT * 2 * (MONTANTS["l"] + MONTANTS["p"]) / 1e4                       # m²


def barres(longueur, l_piece, n, kerf):
    """Pièces identiques dans des barres : nombre par barre, nombre de barres."""
    par = max(1, int((longueur + kerf) // (l_piece + kerf)))   # pièce trop longue : comptée, et dite par les Contrôles
    return par, -(-n // par)


PAR_TASSEAU, N_TASSEAUX = barres(TASSEAU["l"], L_MONTANT, MO["n"], KERF)

# ================================================================== ② les tablettes et les dispositions
# composition (dessus de la tablette, premier montant, dernier montant), montants numérotés 0 → 4 du nord au sud ;
# niveaux à 35 l'un de l'autre (pas des trous), tablette du haut à 32 du plafond pour des objets
TABLETTES = [(122, 0, 4), (157, 1, 4), (192, 0, 2), (192, 3, 4), (222, 1, 3)]
ETAGERES["zs"] = sorted({z for z, _, _ in TABLETTES})
# dessus possibles, sur toute la hauteur percée : de 122 (la lampe de l'enfilade passe dessous) à 222 (cheville
# arrière sous le haut du montant), de 5 en 5 ; toutes les dispositions ci-dessous tiennent sur les mêmes montants
NIVEAUX = (122, 222)
# Dispositions étudiées (page Étagères) : (dessus, premier, dernier montant), comme TABLETTES. La première est
# celle du plan (TABLETTES) ; les autres n'utilisent que deux longueurs : 134 (deux travées) et 79 (une travée).
# Seules les tablettes distinguent les dispositions : montants, trous, chevilles et bruts sont communs.
DISPOSITIONS = [
    dict(cle="actuelle", nom="Actuelle", tablettes=list(TABLETTES),
         idee="La composition du plan du salon : cinq tablettes de quatre longueurs (244, 189, 134, 79)."),
    dict(cle="rangs", nom="Rangs", tablettes=[(122, 0, 2), (122, 3, 4), (157, 0, 1), (157, 2, 4),
                                              (192, 0, 2), (192, 3, 4), (222, 0, 1), (222, 2, 4)],
         idee="Quatre rangs à 35, 35 et 30 ; chacun d'une longue et d'une courte, le vide change de travée d'un rang "
              "à l'autre, comme un appareil de briques."),
    dict(cle="decalee", nom="Décalée", tablettes=[(122, 0, 2), (137, 2, 4), (152, 0, 1), (167, 3, 4),
                                                  (182, 0, 2), (197, 2, 4), (212, 0, 1), (222, 3, 4)],
         idee="Deux demi-murs décalés de 15 en hauteur : les longues montent en zigzag autour du montant du milieu, "
              "les courtes aux bouts libèrent deux niches de 57 pour les grands formats."),
    dict(cle="escalier", nom="Escalier", tablettes=[(122, 3, 4), (137, 2, 3), (152, 1, 2), (167, 0, 1),
                                                    (162, 3, 4), (177, 2, 3), (192, 1, 2), (207, 0, 1),
                                                    (122, 0, 2), (207, 2, 4)],
         idee="Deux volées de courtes qui montent de 15 par travée vers le nord, une longue en bas au nord et une en "
              "haut au sud ; tout le mur à moins de 210."),
]
CLES = tuple(d["cle"] for d in DISPOSITIONS)


def longueur(travees):
    """Longueur d'une tablette de tant de travées, débords compris."""
    return cote(travees * PAS + 2 * ET["debord"])


def disposition(cle=None):
    """Copie de la disposition de clé `cle` (DISPOSITIONS), par défaut celle du plan du salon."""
    if cle is None:
        return copy.deepcopy(DISPOSITIONS[0])
    return copy.deepcopy(next(d for d in DISPOSITIONS if d["cle"] == cle))


def tablettes(dispo):
    """Tablettes d'une disposition, repérées T1… du bas vers le haut (puis du sud au nord)."""
    ts = []
    for z, a, b in dispo["tablettes"]:
        zs = [z] * (b - a + 1)
        y0, y1 = MO["axes"][a] - ET["debord"], MO["axes"][b] + ET["debord"]
        t = dict(z=z, a=a, b=b, zs=zs, y0=y0, y1=y1, lh=y1 - y0, l=y1 - y0, n=b - a + 1, type=cote(y1 - y0))
        t["entailles"] = [y1 - MO["axes"][k] for k in range(b, a - 1, -1)]   # depuis le bout sud
        ts.append(t)
    ts.sort(key=lambda t: (min(t["zs"]), -t["y1"]))
    for i, t in enumerate(ts):
        t["rep"] = f"T{i + 1}"
    return ts


def zm(t, k):
    """Dessus moyen de t sur la travée k (entre les montants k et k + 1)."""
    return (t["zs"][k - t["a"]] + t["zs"][k + 1 - t["a"]]) / 2


def controle(ts):
    """Règles de composition : même travée → 25 au moins d'un dessus à l'autre (≈ 21 de libre) ; même montant
    seulement (débords l'un au-dessus de l'autre) → 15 ; sinon même hauteur possible (bouts à 31). Un dessus tombe sur
    un trou. Ce qui ne les suit pas devient une alerte bloquante : la page se construit et le dit."""
    sortie = [Alerte("bloquant", f'Tablette {t["rep"]} à {cote(t["z"])} : pas de trou à cette hauteur',
                     f'Trous de {NIVEAUX[0]} à {NIVEAUX[1]}, de {MO["pas_trous"]} en {MO["pas_trous"]}.')
              for t in ts if not NIVEAUX[0] <= t["z"] <= NIVEAUX[1] or (t["z"] - NIVEAUX[0]) % MO["pas_trous"]]
    for i, s in enumerate(ts):
        for t in ts[i + 1:]:
            tr = set(range(s["a"], s["b"])) & set(range(t["a"], t["b"]))
            mo = set(range(s["a"], s["b"] + 1)) & set(range(t["a"], t["b"] + 1))
            if tr:
                dz = min(abs(s["zs"][j - s["a"]] - t["zs"][j - t["a"]]) for k in tr for j in (k, k + 1))
                if dz < 25:
                    sortie.append(Alerte("bloquant", f"Tablettes {s['rep']} et {t['rep']} : {cote(dz)} d'un dessus à l'autre",
                                         "Sur la même travée, il en faut 25 : environ 21 de libre."))
            elif mo:
                j = mo.pop()
                dz = abs(s["zs"][j - s["a"]] - t["zs"][j - t["a"]])
                if dz < 15:
                    sortie.append(Alerte("bloquant", f"Tablettes {s['rep']} et {t['rep']} : {cote(dz)} d'écart sur le montant M{j + 1}",
                                         "Leurs débords sont l'un au-dessus de l'autre : il en faut 15."))
    return sortie or [Alerte("ok", "Les tablettes suivent les règles de composition", "Hauteurs sur les trous, écarts suffisants.")]


def libres(ts):
    """Hauteur libre au-dessus de chaque tablette, travée par travée (jusqu'à la tablette du dessus ou au plafond)."""
    for t in ts:
        t["libres"] = []
        for k in range(t["a"], t["b"]):
            dessus = [zm(u, k) for u in ts if u is not t and u["a"] <= k < u["b"] and zm(u, k) > zm(t, k)]
            t["libres"].append((min(dessus) - zm(t, k) - ET["ep"], False) if dessus else (H - zm(t, k), True))


# emprise sur le plan et les coupes du salon (disposition du plan, TABLETTES) : montants, puis tablettes
BLOCS = [Bloc("montant", f"montant_{_i + 1}", 0, MONTANTS["p"], _y - MONTANTS["l"] / 2, _y + MONTANTS["l"] / 2,
              MONTANTS["z0"], MONTANTS["z1"]) for _i, _y in enumerate(MONTANTS["axes"])]
ETAGERES["tablettes"] = []
for _i, (_z, _a, _b) in enumerate(TABLETTES):
    _y0, _y1 = MONTANTS["axes"][_a] - ETAGERES["debord"], MONTANTS["axes"][_b] + ETAGERES["debord"]
    ETAGERES["tablettes"].append((_z, _y0, _y1, _b - _a + 1))
    BLOCS.append(Bloc("etagere", f"etagere_{_i + 1}", ETAGERES["x0"], ETAGERES["x1"], _y0, _y1,
                      _z - ETAGERES["ep"], _z, etiq="②" if _i == 0 else ""))
METRES_ETAGERES = sum(y1 - y0 for _, y0, y1, _ in ETAGERES["tablettes"]) / 100

# ================================================================== ③ l'accroche : ce qui tient les tablettes
# Tout ce qui dépend du système d'accroche est entre cette ligne et le ④ : le remplacer, c'est réécrire ce bloc. Le reste du
# fichier n'en lit que : MONTANTS et ETAGERES complétés ci-dessous (trous, entaille, cheville), morceaux_tablette, chevilles,
# chevilles_face et chevilles_dessus (dessins), achats_accroche, lignes_accroche (débit), MATERIAU_ACCROCHE, DESSINS_ACCROCHE,
# legendes_accroche, etapes_montage et OUTILS, alertes_accroche, mecanisme, presentoir, tenue.
#
# Tablette ENTAILLÉE autour de chaque montant : elle touche le mur et le montant la traverse. Elle est pincée par deux
# chevilles en acier Ø 10 qui traversent le montant d'un flanc à l'autre et dépassent de 1,5 de chaque côté sous les joues
# de l'entaille : une devant, dessous (elle porte), une derrière, dessus (elle empêche la tablette de basculer vers
# l'avant). Deux colonnes de trous, décalées de l'épaisseur de la tablette plus une cheville, moins la rainure.
#
# ACCROCHE À REVOIR (relecture de menuiserie du 22/12/2026) : la tablette, tenue à l'arrière seulement, plie en travers du
# fil du chêne. Rien n'est à percer, fabriquer ni acheter pour elle avant que le propriétaire ait choisi une solution.
A_REVOIR = ("<p><b>L'accroche est à revoir : ne rien percer, fabriquer ni acheter pour elle.</b> Une relecture de menuiserie du "
            "22/12/2026 calcule que la tablette, tenue seulement à l'arrière, plie en travers du fil du chêne, bien au-delà de "
            "ce que la norme admet. C'est un calcul, sans essai. "
            '<a href="#explication">Voir les trois solutions et choisir</a>.</p>')
A_REVOIR_ICI = A_REVOIR.replace('<a href="#explication">Voir les trois solutions et choisir</a>', "Les trois solutions sont en tête de cet onglet")
# résultats de cette relecture, repris tels quels (éléments finis, montant le plus chargé, livres à 25 kg/m) : contrainte dans
# le chêne en travers du fil, valeur de calcul de la norme (MPa), dépassement coefficient de sécurité compris, rupture moyenne
# d'un petit échantillon sans défaut, contrainte avec 40 kg de plus au bord devant un seul montant
RELECTURE = dict(contrainte=2.0, norme=0.32, fois=9, rupture=5.5, appui=9)
MONTANTS.update(trou=1.0, pas_trous=5, x_av=5, x_ar=2)
ETAGERES.update(entaille=(MONTANTS["l"] + 0.2, MONTANTS["p"] + 0.1), cheville=MONTANTS["l"] + 3, cheville_ext=1.5)
# rainure à la défonceuse sous chaque tablette, au droit de la cheville avant, sur 9 centrés sur chaque entaille :
# la cheville avant y est prise (ni la tablette vers la pièce, ni la cheville en long ne bougent) ; largeur, profondeur
ETAGERES["rainure"] = dict(l=1.1, prof=0.5, long=9.0)
RA = ETAGERES["rainure"]
# trous : colonne avant sous les tablettes (axe à une demi-cheville sous le dessous), colonne arrière au-dessus
_r = MONTANTS["trou"] / 2
_zz = range(NIVEAUX[0], NIVEAUX[1] + 1, MONTANTS["pas_trous"])
MONTANTS["trous_av"] = [z - ETAGERES["ep"] - _r + ETAGERES["rainure"]["prof"] for z in _zz]
MONTANTS["trous_ar"] = [z + _r for z in _zz]
MONTANTS["decalage"] = ETAGERES["ep"] + MONTANTS["trou"] - ETAGERES["rainure"]["prof"]
RA_COTE = (ETAGERES["rainure"]["long"] - ETAGERES["entaille"][0]) / 2   # rainure de chaque côté d'une entaille
ROND = dict(l=100, d=1.0, nom="rond plein acier Ø 10 × 1 m")
RECHANGE_CHEVILLES = 4                           # chevilles de rechange au moins (une se perd)
VIS = 3                                          # vis par montant
N_VIS = MONTANTS["n"] * VIS


def morceaux_tablette(t):
    """Le bois d'une tablette, en boîtes sans chevauchement : une bande avant sur toute la longueur, puis, entre les
    entailles, ce qui touche le mur, ce qui est devant la rainure, et le dessus de la rainure."""
    z0, z1, demi_e, prof_e = t["z"] - ET["ep"], t["z"], ET["entaille"][0] / 2, ET["entaille"][1]
    sortie = [((ET["x0"] + prof_e, ET["x1"]), (t["y0"], t["y1"]), (z0, z1))]
    axes = MO["axes"][t["a"]:t["b"] + 1]
    bords = [t["y0"]] + [v for y in axes for v in (y - demi_e, y + demi_e)] + [t["y1"]]
    rx0, rx1 = MO["x_av"] - RA["l"] / 2, MO["x_av"] + RA["l"] / 2
    for k in range(0, len(bords), 2):
        u0, u1 = bords[k], bords[k + 1]
        sortie += [((ET["x0"], rx0), (u0, u1), (z0, z1)), ((rx1, ET["x0"] + prof_e), (u0, u1), (z0, z1))]
        # au droit de la rainure : creusé sur (long − entaille) / 2 contre chaque entaille voisine
        c0 = u0 + RA_COTE if k > 0 else u0
        c1 = u1 - RA_COTE if k + 2 < len(bords) else u1
        sortie += [((rx0, rx1), (v0, v1), (zb, z1)) for v0, v1, zb in
                   ((u0, c0, z0 + RA["prof"]), (c0, c1, z0), (c1, u1, z0 + RA["prof"])) if v1 - v0 > 1e-6]
    return tuple(sortie)


def chevilles(t):
    """Les deux chevilles de chaque montant, réduites aux bouts qui dépassent : le milieu est dans le bois du montant."""
    r, demi_c, demi_m, sortie = MO["trou"] / 2, ET["cheville"] / 2, MO["l"] / 2, []
    for j, y in enumerate(MO["axes"][t["a"]:t["b"] + 1]):
        for pos, x, zc in (("avant", MO["x_av"], t["z"] + r - MO["decalage"]), ("arrière", MO["x_ar"], t["z"] + r)):
            bx, bz = (x - r, x + r), (zc - r, zc + r)
            sortie.append(Planche("Cheville", f'cheville {pos}, {t["rep"]} sur M{t["a"] + j + 1}', t["rep"], bx, (y - demi_c, y + demi_c), bz,
                                  "y", "cheville", "rond", forme="cyl_y", repere="C",
                                  morceaux=((bx, (y - demi_c, y - demi_m), bz), (bx, (y + demi_m, y + demi_c), bz))))
    return sortie


def chevilles_face(t, U, V):
    """Les bouts de chevilles d'une tablette, vus de face."""
    l, ce, r, o = MO["l"], ET["cheville_ext"], MO["trou"] / 2, []
    for kk in range(t["a"], t["b"] + 1):
        y, zj = MO["axes"][kk], t["zs"][kk - t["a"]]
        for ya in (y + l / 2 + ce, y - l / 2):
            o += [rect(U(ya), V(zj + 2 * r), U(ya - ce), V(zj), "acier"),
                  rect(U(ya), V(zj - ET["ep"]), U(ya - ce), V(zj - MO["decalage"]), "acier")]
    return o


def chevilles_dessus(t, U, V):
    """Les chevilles d'une tablette, vues de dessus : l'avant, dessous, en tireté."""
    l, ce, r, o = MO["l"], ET["cheville_ext"], MO["trou"] / 2, []
    for y in MO["axes"][t["a"]:t["b"] + 1]:
        a, b = U(y + l / 2 + ce), U(y - l / 2 - ce)
        o += [rect(a, V(MO["x_av"] - r), b, V(MO["x_av"] + r), "acierh"), rect(a, V(MO["x_ar"] - r), b, V(MO["x_ar"] + r), "acier")]
    return o


# ------------------------------------------------------------------ l'accroche : efforts et résistances
# vérifications de l'étude (ordres de grandeur, g = 9,81) : un montant reprend 55 de tablette pleine ; la charge
# est au milieu de la partie devant le montant ; la tablette pivote sur la cheville avant, la cheville arrière la
# retient (couple sur l'écart des deux colonnes)
_q = KG_M * MONTANTS["pas"] / 100 * 9.81                               # N par montant et par tablette, chêne compris
_xq = (MONTANTS["p"] + ETAGERES["x1"]) / 2                             # cm, centre de la charge depuis le mur
_m = _q * (_xq - MONTANTS["x_av"]) / 100                               # N·m autour de la cheville avant
_ar = _m / ((MONTANTS["x_av"] - MONTANTS["x_ar"]) / 100)               # N, cheville arrière (vers le haut)
_av = _ar + _q                                                         # N, cheville avant (vers le bas)
ETUDE_MONTANTS = dict(effort=_q, moment=_m, arriere=_ar, avant=_av, vis=VIS)
EU = ETUDE_MONTANTS

# tenue du mécanisme (Eurocode 5, EN 338) : vérification simplifiée, résistance caractéristique × kmod / γM, comparée
# à l'effort × 1,5 (charge d'exploitation). kmod = 0,7 (stockage, longue durée, intérieur sec), γM = 1,3 (bois
# massif) : de mémoire (repris tel quel de l'ancienne page).
TN = dict(d=10, kmod=0.7, gm=1.3, gq=1.5, rho=320, fc90=5.3, fy=235, f_contact=15,   # fc90 : EN 338:2016 (8,0 avant)
          e=(MONTANTS["p"] + ETAGERES["x1"]) / 2, vis_h=(5, L_MONTANT / 2 + 0.5, L_MONTANT - 4))
TN["fh0"] = 0.082 * (1 - 0.01 * TN["d"]) * TN["rho"]                   # MPa, portance d'une broche, parallèle au fil
_bout = ETAGERES["cheville_ext"] * 10                                      # mm
_wc = math.pi * TN["d"] ** 3 / 32                                          # mm³
R_ACIER = 2 * TN["fy"] * _wc / (_bout / 2)                                 # N, deux bouts chargés en leur milieu
R_MONTANT = TN["fh0"] * TN["d"] * MONTANTS["l"] * 10                       # N (caractéristique)
A_JOUE = 2 * TN["d"] * (_bout + TN["f_contact"])                           # mm², deux bouts, diffusion de 15 d'un côté
R_JOUE = TN["fc90"] * A_JOUE                                               # N (caractéristique)
ARR = (MONTANTS["x_av"] - MONTANTS["x_ar"])                                # bras de levier de la cheville arrière
COTES("Acier des ronds", "S235", "supposée", "nuance non donnée par le magasin")
COTES("Classe du sapin", "C18", "supposée", "tasseau non classé")

# une vis de plus, proposée en haut de chaque montant pour un carreau de plâtre (hauteur depuis le bas)
VIS_EN_PLUS = 100
D_VIS = 0.6

SOURCES_TENUE = [
    ("https://roymech.org/Related/Construction/Timber_connections.html", "RoyMech, assemblages bois selon l'Eurocode 5 (portance des broches, pinces et entraxes)"),
    ("https://roymech.org/Related/Construction/Timber", "RoyMech, classes de résistance EN 338 (chêne D30)"),
    ("https://www.lawson-his.co.uk/fischer-535980-duopower-big-pack-8-x-40mm-pack-of-120", "fischer DuoPower 8 × 40 : charges recommandées (béton, brique pleine, plaque de plâtre)"),
    ("https://www.bouwkampioen.be/fr/mwdownloads/download/link/id/3871", "fiche technique fischer DuoPower : carreau de plâtre, coefficient de sécurité 7"),
    ("https://forums.futura-sciences.com/attachments/physique/104861d1268375997-coefficient-de-frottement-beton-humide-polyurethane-coefficients-de-frottement.pdf", "tableau de coefficients de frottement (bois sur métal 0,2 à 0,6)"),
    ("https://github.com/Blueprints-org/blueprints", "EN 338:2016 repris en code, chêne D30 en travers du fil : 0,6 MPa en traction, 5,3 en compression (cité par la relecture du 22/12/2026)"),
    ("https://www.cedengineering.com/userfiles/S04-019%20-%20Wood%20as%20An%20Engineering%20Material%20-%20Mechanical%20Properties%20of%20Wood%20-%20US.pdf", "Wood Handbook, propriétés mécaniques du chêne (cité par la relecture du 22/12/2026)"),
]


def kn(newtons):
    return f"{newtons / 1000:.2f}".replace(".", ",")


def taux(effort, r_k, bois=True, kmod=None):
    r_d = r_k * (kmod or TN["kmod"]) / TN["gm"] if bois else r_k
    return TN["gq"] * effort / r_d


def fixation(e):
    """Efforts sur les vis du montant le plus chargé : cisaillement partagé, arrachement du haut par le moment."""
    w = e.ch["max"] * 9.81
    m = w * TN["e"] / 100
    hs = [h / 100 for h in TN["vis_h"]]
    t_haut = m * hs[-1] / sum(h * h for h in hs)
    v = w / EU["vis"]
    return dict(w=w, m=m, t=t_haut, v=v, r=math.hypot(t_haut, v))


def facteur():
    """Part du montant le plus chargé d'une tablette, en travées : le milieu d'une longue."""
    return max(etat(c).ch["facteur"] for c in CLES)


def bilan():
    """Ce qui peut s'écraser ou plier dans l'accroche : une ligne par mode, lue par l'Explication et par les Contrôles. Le
    chêne plié en travers du fil n'est pas calculé ici : voir RELECTURE."""
    av, ar, k = EU["avant"], EU["arriere"], facteur()
    lignes = [
        ("Cheville d'acier", "pli d'un bout (Ø 10, porte-à-faux de " + cote(ET["cheville_ext"]) + ")",
         av * k, R_ACIER, taux(av * k, R_ACIER, bois=False), f"acier courant S235, {TN['fy']} MPa"),
        ("Montant (sapin)", "écrasement du bois sous la cheville avant, dans le sens du fil",
         av * k, R_MONTANT, taux(av * k, R_MONTANT),
         f"portance Eurocode 5 : 0,082 (1 − 0,01 d) ρk = {cote(TN['fh0'])} MPa, ρk {TN['rho']} (bois non classé, pris en C18)"),
        ("Tablette (chêne) sur la cheville avant", "écrasement de la joue, en travers du fil",
         av * k, R_JOUE, taux(av * k, R_JOUE),
         f"compression transversale D30 : {cote(TN['fc90'])} MPa sur 1 × 3 par bout (contact de 1,5 et diffusion de 1,5)"),
        ("Tablette (chêne) sous la cheville arrière", "même chose, sur le dessus",
         ar * k, R_JOUE, taux(ar * k, R_JOUE), "idem"),
    ]
    return [SimpleNamespace(piece=a, mode=b, effort=F, resistance=R, taux=u, base=n) for a, b, F, R, u, n in lignes]


def _effet_epaisseur(ecart):
    """Ce que fait une tablette plus mince (ou plus épaisse) que le dessin entre ses deux chevilles."""
    if ecart < 0:
        return "Percés comme sur le dessin, les trous ne laissent pas passer la tablette entre ses deux chevilles."
    bord = ecart * 10 * (ET["x1"] - MO["x_av"]) / ARR
    return (f"Percés comme sur le dessin, les trous lui laissent {cote(ecart * 10)} mm de jeu : sur {cote(ARR)} de levier, elle pique "
            f"d'environ {cote(bord)} mm au bord. L'étape 3 du montage règle le perçage sur la tablette mesurée ; le plan de "
            "perçage, lui, suit le dessin.")


def vis_sur_trou():
    """Les vis au mur qui recoupent un trou de cheville : (hauteur de la vis, colonne, niveau, recouvrement en mm, en plus)."""
    sortie = []
    for h in (*TN["vis_h"], VIS_EN_PLUS):
        for colonne, trous in (("avant", MO["trous_av"]), ("arrière", MO["trous_ar"])):
            for niveau, z in zip(_zz, trous):
                prise = (D_VIS + MO["trou"]) / 2 - abs(MO["z0"] + h - z)
                if prise > 1e-6:
                    sortie.append((MO["z0"] + h, colonne, niveau, prise * 10, h == VIS_EN_PLUS))
    return sortie


def alertes_accroche(e):
    """Ce que la relecture et le chapitre « Tenue » trouvent, lu dans leurs résultats."""
    R, fx, d = RELECTURE, fixation(e), MO["trou"] * 10
    bord = min(MO["x_ar"], MO["p"] - MO["x_av"]) * 10
    src = {i: (t, u) for i, (u, t) in enumerate(SOURCES_TENUE)}
    sortie = [
        Alerte("bloquant", "Accroche à revoir : tablette pliée en travers du fil",
               f"Tenue à {cote(MO['x_ar'])} et {cote(MO['x_av'])} du mur seulement, elle plie là où le chêne se fend : environ "
               f"{cote(R['contrainte'])} MPa pour {cote(R['norme'], 2)} admis, {R['fois']} fois trop, sécurité comprise. Calcul de la relecture du "
               "22/12/2026, sans essai. Ne rien percer, fabriquer ni acheter pour l'accroche avant un choix.", (src[5], src[6]))]
    sortie += [Alerte("bloquant", f"{b.piece} : {round(b.taux * 100)} %", f"{b.mode[0].upper()}{b.mode[1:]}, chapitre « Tenue ».", (src[5],))
               for b in bilan() if b.taux > 1]
    sortie += [Alerte("bloquant", f"Vis à {cote(z)} du sol : recoupe le trou {colonne} du niveau {niveau}",
                      f"D'environ {cote(prise, 0)} mm, dans le bois de chaque montant."
                      + (" C'est la vis de plus proposée pour un carreau de plâtre." if en_plus else "")
                      + (" Une tablette est à ce niveau." if niveau in e.niveaux else ""))
               for z, colonne, niveau, prise, en_plus in vis_sur_trou()]
    sortie += [
        Alerte("verifier", f"Vis du haut : environ {fx['r'] / 9.81:.0f} kg sur le montant M{e.ch['m'] + 1}",
               "À comparer à la cheville, donc à la cloison : 25 kg conseillés en brique creuse (à la limite), 62 en brique pleine, 15 "
               "dans une plaque de plâtre. Avec des livres ; bien plus avec des vinyles.", (src[2], src[3])),
        Alerte("conseil", "Flèche des tablettes : contrôlée dans la longueur seulement",
               "Le calcul commun prend la tablette d'un montant à l'autre, dans le sens du fil : là, elle est bonne. Il ne contrôle pas "
               "le porte-à-faux, du mur vers la pièce : c'est l'alerte sur le travers du fil.")]
    if bord < 3 * d:
        sortie.append(Alerte("verifier", f"Trous à {cote(bord)} mm du bord du montant",
                             f"L'Eurocode 5 en demande {cote(3 * d)} (3 fois le diamètre) : risque de fente le long de la colonne de trous.",
                             (src[0],)))
    return sortie


# présentoir : une tablette penchée vers la pièce, sur les mêmes trous, la cheville avant dans une rainure plus profonde
PR = dict(deg=15, l=RA["l"])
_th = math.radians(PR["deg"])
PR.update(t=math.tan(_th), c=math.cos(_th), s=math.sin(_th))


def _pr_geo():
    """Profil du présentoir (x depuis le mur, z depuis le dessous de la cheville arrière) : dessus, dessous, centre de
    la cheville avant, profondeur de la rainure (perpendiculaire à la tablette), position de son axe sur le dessous."""
    t, c, sn, r, ep = PR["t"], PR["c"], PR["s"], MO["trou"] / 2, ET["ep"]
    top = lambda x: -(x - MO["x_ar"]) * t                     # noqa: E731 ; le dessus touche la cheville arrière
    bas = lambda x: top(x) - ep / c                           # noqa: E731
    zc = r - MO["decalage"]                                    # mêmes trous qu'à plat
    u = lambda x, z: x * c - z * sn                            # noqa: E731 ; abscisse le long de la pente
    prof = (zc - bas(MO["x_av"])) * c + r                      # la cheville touche le fond de la rainure
    return dict(top=top, bas=bas, zc=zc, u=u, prof=prof, uc=u(MO["x_av"], zc), axe=u(MO["x_av"], zc) - u(0, bas(0)),
                kb=MO["x_ar"] * t - ep / c)


PR.update(_pr_geo())


def coincement(x):
    """Frottement minimal pour que le présentoir ne glisse pas, chargé à x du mur (arc-boutement) : le glissement est
    poussé par W sin θ ; les chevilles serrent la tablette de N_av + N_ar = W cos θ (2 d / e + 1), d = x − x_av."""
    return PR["t"] / (2 * (x - MO["x_av"]) / (MO["x_av"] - MO["x_ar"]) + 1)


# ------------------------------------------------------------------ l'accroche : débit, achats, matière
def lignes_accroche(e):
    return [dict(rep="C", nom="Cheville", n=e.chevilles, dims=f'Ø {cote(MO["trou"] * 10)} mm × {cote(ET["cheville"])}',
                    matiere="acier, peint en noir mat",
                    de=f'{e.n_ronds} ronds de 1 m, {e.par_rond} par rond ({e.n_ronds * e.par_rond - e.chevilles} de '
                       f'rechange), bouts chanfreinés')]


def achats_accroche(e):
    """Ce que l'accroche achète : la quincaillerie, puis sa finition."""
    return [
        dict(poste="Chevilles", article="Rond plein acier brut Ø 10, 1 m", ref="9143366", magasin="weldom",
             qte=e.n_ronds, pu=9.00, statut="relevé",
             url="https://www.weldom.fr/p/rond-plein-acier-brut-l-1-m-x-diam-10-mm-9143366",
             note="rond plein, pas le tube creux de même diamètre"),
        dict(poste="Fixation", article="Lot de 75 vis acier tête fraisée Torx Spax 6 × 120", ref="9157887",
             magasin="weldom", qte=1, pu=27.90, statut="relevé",
             url="https://www.weldom.fr/p/lot-de-75-vis-acier-tete-fraisee-torx-spax-diam-6-mm-x-l-120-mm-9157887",
             note=f"{N_VIS} utiles ; pour un mur plein ou en carreaux de plâtre"),
        dict(poste="Fixation", article="Cheville nylon multimatériaux Standers 8 × 50, sachet de 8", ref="5589927",
             magasin="weldom", qte=-(-N_VIS // 8), pu=4.19, statut="relevé", url=None,
             note="prix relevé le 26/10/2026 pour le meuble SDB ; à remplacer selon la cloison"),
    ], [
        dict(poste="Finition", article="Apprêt antirouille noir en bombe (chevilles)", ref="—", magasin="weldom",
             qte=1, pu=12.00, statut="estimé", url=None),
        dict(poste="Finition", article="Pâte à bois (bouchage des lamages) et abrasifs grains 120 et 180", ref="—",
             magasin="weldom", qte=1, pu=16.00, statut="estimé", url=None),
    ]


MATERIAU_ACCROCHE = (
"Chevilles",
     "Rond plein acier Ø 10 (Weldom, 1 m), coupé à la scie à métaux, bouts chanfreinés à la lime, peint en noir.",
     "L'acier travaille en dessous de sa limite pour des livres ; c'est le chêne qui ne suit pas (voir la tenue).",
     "Acier étiré poli Ø 10 (Brico Dépôt, 8,99 € le mètre : diamètre plus régulier, ajustement plus net dans le "
     "trou) ; inox Ø 10 (pas de peinture, plus cher) ; laiton (visible, autre style). Pas de tube creux : il s'écrase.")


# ------------------------------------------------------------------ l'accroche : dessins
def rogne(ps, x0, x1, y0, y1, z0, z1):
    """Pièces rognées à une boîte (pour une vue de détail) ; les pièces hors de la boîte disparaissent."""
    out = []
    for p in ps:
        b = (max(p.x0, x0), min(p.x1, x1), max(p.y0, y0), min(p.y1, y1), max(p.z0, z0), min(p.z1, z1))
        if b[0] < b[1] and b[2] < b[3] and b[4] < b[5]:
            out.append(Piece(p.nom, *b, p.matiere, p.groupe, p.forme))
    return out


def pieces_detail():
    """Un montant (M2) avec la tablette T1 de la disposition actuelle et ses deux chevilles, en coupe : la tablette
    est rognée à 12 au nord de l'axe, à 20 du mur et, côté sud, au ras du bout des chevilles, pour montrer la cheville
    avant sous la joue."""
    y, z = MO["axes"][1], etat(CLES[0]).ts[0]["z"]
    return rogne(pieces_3d(), -1, 20, y - 12, y + ET["cheville"] / 2, z - 14, z + 12)


def poly(cls, pts):
    return f'<polygon class="{cls}" points="{" ".join(f"{f(u)},{f(v)}" for u, v in pts)}"/>'


def detail_svg(e, aria=""):
    return iso_svg(pieces_detail(), _label(aria, "Étagères, détail d'une entaille en vue iso"), echelle=11,
                   style="max-width:420px;display:block;margin:0 auto")


def profil_svg(e, aria=""):
    """Coupe de profil juste à côté d'un montant, au droit des bouts de chevilles."""
    k = ECHELLES["profil"]
    ep, r, dec = ET["ep"], MO["trou"] / 2, MO["decalage"]
    X = lambda x: f(x * k)  # noqa: E731
    Z = lambda z: f(-z * k)  # noqa: E731
    o = [f'<rect class="mur-h" x="{X(-3)}" y="{Z(14)}" width="{X(3)}" height="{f(28 * k)}"/>',
         text(-1.5 * k, -15 * k, "mur", "lbl muted"),
         f'<rect class="mont" x="0" y="{Z(14)}" width="{X(MO["p"])}" height="{f(28 * k)}"/>']
    zf = r - dec                    # centre de la cheville avant
    for dz in (-10, -5, 5, 10):     # trous libres : colonne avant sous les tablettes, arrière au-dessus
        o += [f'<circle class="trou" cx="{X(MO["x_av"])}" cy="{Z(dz + zf)}" r="{f(r * k)}"/>',
              f'<circle class="trou" cx="{X(MO["x_ar"])}" cy="{Z(dz + r)}" r="{f(r * k)}"/>']
    g0, g1 = MO["x_av"] - RA["l"] / 2, MO["x_av"] + RA["l"] / 2
    o += [f'<path class="shelfc" d="M0 {Z(0)} H{X(ET["p"])} V{Z(-ep)} H{X(g1)} V{Z(-ep + RA["prof"])} H{X(g0)} '
          f'V{Z(-ep)} H0 Z"/>',
          f'<circle class="acier" cx="{X(MO["x_av"])}" cy="{Z(zf)}" r="{f(r * k)}"/>',
          f'<circle class="acier" cx="{X(MO["x_ar"])}" cy="{Z(r)}" r="{f(r * k)}"/>',
          cote_h(0, MO["p"] * k, -14 * k - 10, f'montant {f(MO["p"])}'),
          cote_h(0, ET["p"] * k, -14 * k - 26, f'tablette {ET["p"]}, jusqu\'au mur'),
          cote_h(MO["x_ar"] * k, MO["x_av"] * k, 4.5 * k, f(MO["x_av"] - MO["x_ar"])),
          cote_v(0, ep * k, ET["p"] * k + 12, cote(ep)),
          cote_v(-r * k, -zf * k, -3 * k - 14, cote(dec)),
          cote_v(-(5 + r) * k, -r * k, -3 * k - 30, f(MO["pas_trous"])),
          text((MO["p"] + 3) * k, -2.5 * k, "cheville arrière, dessus : retient le basculement", "lbls", "start"),
          text((MO["p"] + 3) * k, (ep + 2.2) * k, "cheville avant, dessous : porte la tablette", "lbls", "start"),
          rappel(g1 * k, (ep - RA["prof"] / 2) * k, (MO["p"] + 3) * k, (ep + 4.4) * k,
                 f"dans une rainure de {cote(RA['l'] * 10)} × {cote(RA['prof'] * 10)} mm : elle ne peut ni avancer ni glisser en long",
                 "start", "lbls"),
          text((MO["p"] + 3) * k, 9 * k, "trous libres sur le flanc : la tablette monte ou descend de 5 en 5",
               "lbls muted", "start")]
    label = _label(aria, "Profil d'une tablette entaillée et de ses deux chevilles")
    return (f'<svg style="max-width:620px" viewBox="{f(-8 * k)} {f(-18.5 * k)} {f(46 * k)} {f(33 * k)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def travee_svg(e, aria=""):
    """Une travée vue de face : deux montants, la tablette passe devant eux, bouts de chevilles."""
    k = ECHELLES["travee"]
    X = lambda y: f(y * k)  # noqa: E731
    Z = lambda z: f(-z * k)  # noqa: E731
    l, ce, r = MO["l"], ET["cheville_ext"], MO["trou"] / 2
    o = [f'<rect class="mont" x="{X(y - l / 2)}" y="{Z(40)}" width="{X(l)}" height="{f(50 * k)}"/>'
         for y in (0, PAS)]
    for z in (0, 35):
        o.append(f'<rect class="shelfc" x="{X(-ET["debord"])}" y="{Z(z)}" '
                 f'width="{X(PAS + 2 * ET["debord"])}" height="{X(ET["ep"])}"/>')
        for y in (0, PAS):
            for y0 in (y - l / 2 - ce, y + l / 2):
                o += [f'<rect class="acier" x="{X(y0)}" y="{Z(z + 2 * r)}" width="{X(ce)}" height="{X(2 * r)}"/>',
                      f'<rect class="acier" x="{X(y0)}" y="{Z(z - ET["ep"])}" width="{X(ce)}" '
                      f'height="{X(MO["decalage"] - ET["ep"])}"/>']     # le haut de la cheville avant est dans la rainure
    o += [cote_h(-ET["debord"] * k, 0, -41 * k - 6, f'{ET["debord"]}'),
          cote_h(0, PAS * k, -41 * k - 6, f'{PAS} d\'axe en axe'),
          cote_h(PAS * k, (PAS + ET["debord"]) * k, -41 * k - 6, f'{ET["debord"]}'),
          cote_v(0, -35 * k, (PAS + ET["debord"]) * k + 10, "35"),
          text(PAS / 2 * k, -17 * k, "livres ≤ 30", "lbls muted")]
    label = _label(aria, "Une travée vue de face")
    return (f'<svg style="max-width:660px" viewBox="{f(-20 * k)} {f(-46 * k)} {f((PAS + 40) * k)} {f(58 * k)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def fleche(x0, y0, x1, y1):
    """Flèche d'effort (SVG), pointe en (x1, y1)."""
    d = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    a, b = (x1 - 7 * ux - 3.5 * uy, y1 - 7 * uy + 3.5 * ux), (x1 - 7 * ux + 3.5 * uy, y1 - 7 * uy - 3.5 * ux)
    return (f'<line class="fl" x1="{f(x0)}" y1="{f(y0)}" x2="{f(x1 - 6 * ux)}" y2="{f(y1 - 6 * uy)}"/>'
            + poly("flh", [(x1, y1), a, b]))


def rappel(x0, y0, x1, y1, txt, anc, cls="lbl"):
    """Étiquette reportée par un trait de rappel (coordonnées SVG)."""
    return (f'<line x1="{f(x0)}" y1="{f(y0)}" x2="{f(x1)}" y2="{f(y1)}" stroke="var(--muted)" stroke-width=".7"/>'
            + text(x1 + (4 if anc == "start" else -4), y1 + 3, txt, cls, anc))


def presentoir_svg(e, aria=""):
    """Présentoir : tablette penchée vers la pièce, profil à côté d'un montant (échelle × 9) : pincée entre la
    cheville arrière (dessus) et la cheville avant (dessous, dans sa rainure), efforts en rouge."""
    k, c, sn, r = 9, PR["c"], PR["s"], MO["trou"] / 2
    top, bas, zc, prof = PR["top"], PR["bas"], PR["zc"], PR["prof"]
    X = lambda x: x * k  # noqa: E731
    Z = lambda z: -z * k  # noqa: E731
    x_u = lambda v: (v + sn * PR["kb"]) * c  # noqa: E731 ; point du dessous d'abscisse v (le long de la pente)
    g0, g1 = x_u(PR["uc"] - PR["l"] / 2), x_u(PR["uc"] + PR["l"] / 2)
    n = (sn * prof, c * prof)                                   # vers le haut, perpendiculaire à la tablette
    pts = [(0, top(0)), (ET["p"], top(ET["p"])), (ET["p"], bas(ET["p"])), (g1, bas(g1)),
           (g1 + n[0], bas(g1) + n[1]), (g0 + n[0], bas(g0) + n[1]), (g0, bas(g0)), (0, bas(0))]
    xp = (MO["p"] + ET["p"]) / 2
    x_g0, x_g1 = 21, 28                                        # flèche du glissement, au-dessus de la tablette
    o = [rect(X(-3), Z(12), 0, Z(-14), "mur-h"), text(X(-1.5), Z(12) - 6, "mur", "lbl muted"),
         rect(0, Z(12), X(MO["p"]), Z(-14), "mont"),
         text(X(MO["p"] / 2), Z(12) - 6, "montant", "lbl"),
         poly("shelfc", [(X(x), Z(z)) for x, z in pts]),
         rect(X(ET["p"] - 2), Z(top(ET["p"]) + 2), X(ET["p"]), Z(top(ET["p"])), "shelfc"),
         f'<circle class="acier" cx="{f(X(MO["x_ar"]))}" cy="{f(Z(r))}" r="{f(r * k)}"/>',
         f'<circle class="acier" cx="{f(X(MO["x_av"]))}" cy="{f(Z(zc))}" r="{f(r * k)}"/>',
         fleche(X(xp), Z(top(xp) + 7), X(xp), Z(top(xp))),
         text(X(xp) + 6, Z(top(xp) + 5), "ce qui est posé", "lbl", "start"),
         fleche(X(MO["x_av"]), Z(zc - 7), X(MO["x_av"]), Z(zc - r)),
         fleche(X(MO["x_ar"]), Z(2 * r + 6), X(MO["x_ar"]), Z(2 * r)),
         f'<g class="glis">{fleche(X(x_g0), Z(top(x_g0) + 4), X(x_g1), Z(top(x_g1) + 4))}</g>',
         text(X(x_g1) + 5, Z(top(x_g1) + 4) + 3, "pousse à glisser", "lbls", "start"),
         rappel(X(MO["x_ar"]) + r * k, Z(r) - r * k, X(14), Z(9), "cheville arrière, dessus : retient l'arrière, qui veut se soulever", "start"),
         rappel(X(g1 + n[0] / 2), Z(bas(g1) + n[1] / 2), X(14), Z(-12.3),
                f"rainure {cote(PR['l'] * 10)} × {cote(PR['prof'] * 10)} mm à la défonceuse : la cheville avant y est prise, la tablette ne peut plus avancer", "start"),
         rappel(X(MO["x_av"]), Z(zc - 5), X(14), Z(-14.8), "cheville avant, dessous : porte la tablette", "start"),
         text(X(ET["p"]) + 6, Z(top(ET["p"]) + 1) + 3, "rebord 2 × 2 collé", "lbls", "start"),
         cote_v(Z(top(0)), Z(top(ET["p"])), X(ET["p"]) + 90, cote(top(0) - top(ET["p"])))]
    label = _label(aria, "Présentoir penché vers la pièce, profil")
    return (f'<svg style="max-width:720px" viewBox="{f(-6 * k)} {f(-15.5 * k)} {f(62 * k)} {f(31 * k)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def percage_svg(e, aria=""):
    """Un montant couché, bas à gauche : flanc (deux colonnes de trous traversants) et face avant (vis de fixation
    dans leurs lamages), échelle × 6."""
    k, L = 6, L_MONTANT
    r = MO["trou"] / 2
    av = [z - MO["z0"] for z in MO["trous_av"]]
    ar = [z - MO["z0"] for z in MO["trous_ar"]]
    vis = list(TN["vis_h"])                # hauteurs des vis depuis le bas
    X = lambda z: z * k  # noqa: E731
    o = []
    # flanc : x = 0 (mur) en haut, x = p (pièce) en bas
    yf = 40
    W = lambda x: yf + x * k  # noqa: E731
    o += [rect(0, W(0), X(L), W(MO["p"]), "mont"),
          text(0, yf - 30, "flanc (les deux flancs sont percés de part en part)", "lbl", "start"),
          text(X(L), yf - 30, "côté mur en haut", "lbls muted", "end")]
    o += [f'<circle class="trou" cx="{f(X(z))}" cy="{f(W(MO["x_av"]))}" r="{f(r * k)}"/>' for z in av]
    o += [f'<circle class="trou" cx="{f(X(z))}" cy="{f(W(MO["x_ar"]))}" r="{f(r * k)}"/>' for z in ar]
    o += [cote_h(0, X(ar[0]), yf - 8, cote(ar[0])),
          cote_h(X(ar[0]), X(ar[-1]), yf - 8, f'arrière : {len(ar) - 1} × {MO["pas_trous"]} = {cote(ar[-1] - ar[0])}'),
          cote_h(X(ar[-1]), X(L), yf - 8, cote(L - ar[-1])),
          cote_h(0, X(av[0]), W(MO["p"]) + 16, cote(av[0])),
          cote_h(X(av[0]), X(av[-1]), W(MO["p"]) + 16, f'avant : {len(av) - 1} × {MO["pas_trous"]} = {cote(av[-1] - av[0])}'),
          cote_h(X(av[-1]), X(L), W(MO["p"]) + 16, cote(L - av[-1])),
          cote_v(W(0), W(MO["x_ar"]), -8, f(MO["x_ar"])),
          cote_v(W(MO["x_ar"]), W(MO["x_av"]), -8, f(MO["x_av"] - MO["x_ar"])),
          cote_v(W(MO["x_av"]), W(MO["p"]), -8, f(MO["p"] - MO["x_av"])),
          cote_v(W(0), W(MO["p"]), X(L) + 14, f(MO["p"]))]
    # face avant, sous le flanc
    ya = W(MO["p"]) + 60
    A = lambda y: ya + y * k  # noqa: E731
    o += [rect(0, A(0), X(L), A(MO["l"]), "mont"),
          text(0, ya - 8, "face avant, côté pièce (pas de trous de cheville)", "lbl", "start")]
    for z in vis:
        o += [f'<circle cx="{f(X(z))}" cy="{f(A(MO["l"] / 2))}" r="{f(0.75 * k)}" fill="none" stroke="#fff" stroke-width=".8"/>',
              f'<circle cx="{f(X(z))}" cy="{f(A(MO["l"] / 2))}" r="{f(0.3 * k)}" fill="#fff"/>']
    zs = [0] + vis + [L]
    o += [cote_h(X(a), X(b), A(MO["l"]) + 16, cote(b - a)) for a, b in zip(zs, zs[1:])]
    o += [cote_v(A(0), A(MO["l"]), X(L) + 14, cote(MO["l"])),
          text(0, A(MO["l"]) + 34, f"bas du montant (z {MO['z0']})", "lbls muted", "start"),
          text(X(L), A(MO["l"]) + 34, f"haut (z {MO['z1']})", "lbls muted", "end")]
    label = _label(aria, "Plan de perçage d'un montant")
    return (f'<svg viewBox="-30 0 {f(X(L) + 60)} {f(A(MO["l"]) + 42)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def entaille_svg(e, aria=""):
    """Bout nord d'une tablette vu de dessus (mur en haut) : entaille, montant, chevilles (échelle × 5)."""
    k, long = 5, ET["debord"] + 44
    e_l, e_p = ET["entaille"]
    l, ce, r = MO["l"], ET["cheville_ext"], MO["trou"] / 2
    a = ET["debord"]                        # axe du montant depuis le bout de la tablette
    X = lambda y: y * k  # noqa: E731
    Y = lambda x: 24 + x * k  # noqa: E731
    o = [rect(X(-3), Y(-3), X(long), Y(0), "mur-h"),
         text(X(long), Y(-3) - 4, "mur", "lbls muted", "end"),
         f'<path class="shelfc" d="M0 {f(Y(0))} H{f(X(a - e_l / 2))} V{f(Y(e_p))} H{f(X(a + e_l / 2))} '
         f'V{f(Y(0))} H{f(X(long))} V{f(Y(ET["p"]))} H0 Z"/>',
         rect(X(a - l / 2), Y(0), X(a + l / 2), Y(MO["p"]), "mont"),
         rect(X(a - l / 2 - ce), Y(MO["x_ar"] - r), X(a + l / 2 + ce), Y(MO["x_ar"] + r), "acier"),
         rect(X(a - l / 2 - ce), Y(MO["x_av"] - r), X(a + l / 2 + ce), Y(MO["x_av"] + r), "acierh"),
         rect(X(a - RA["long"] / 2), Y(MO["x_av"] - RA["l"] / 2), X(a + RA["long"] / 2), Y(MO["x_av"] + RA["l"] / 2), "rain"),
         text(X(a + RA["long"] / 2) + 4, Y(MO["x_av"]) + 3, f"rainure dessous, {f(RA['long'])} de long", "lbls", "start"),
         cote_h(0, X(a - e_l / 2), Y(ET["p"]) + 14, cote(a - e_l / 2)),
         cote_h(X(a - e_l / 2), X(a + e_l / 2), Y(ET["p"]) + 14, cote(e_l)),
         cote_h(0, X(a), Y(ET["p"]) + 32, f"{f(a)} : axe"),
         cote_h(X(a), X(a + PAS) if a + PAS < long else X(long), Y(ET["p"]) + 32,
                f'puis {PAS} d\'axe en axe →'),
         cote_v(Y(0), Y(e_p), -12, cote(e_p)),
         cote_v(Y(0), Y(ET["p"]), X(long) + 14, f(ET["p"])),
         text(X(long / 2 + 6), Y(ET["p"] / 2), "tablette (dessus)", "lbls"),
         text(X(long / 2 + 6), Y(ET["p"]) - 6, "chant arrondi d'usine, devant", "lbls muted")]
    label = _label(aria, "Entaille d'une tablette")
    return (f'<svg style="max-width:560px" viewBox="-34 0 {f(X(long) + 60)} {f(Y(ET["p"]) + 42)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


DESSINS_ACCROCHE = {"detail": detail_svg, "travee": travee_svg, "profil": profil_svg, "presentoir": presentoir_svg, "percage": percage_svg, "entaille": entaille_svg}


def legendes_accroche(e) -> dict[str, str]:
    arr = MO["x_av"] - MO["x_ar"]
    t1 = etat(CLES[0]).ts[0]
    pos = ", ".join(cote(x) for x in t1["entailles"])
    return {
        "detail": (
            "Détail agrandi, en coupe (le même dans toutes les dispositions) : un montant et une tablette, coupée à 20 "
            "du mur et, côté sud (devant à gauche), au ras du bout des chevilles. Le montant passe dans l'entaille de "
            f"{cote(ET['entaille'][0])} × {cote(ET['entaille'][1])} ; la cheville avant (à {MO['x_av']} du mur) dépasse "
            f"sous la tablette, la cheville arrière (à {MO['x_ar']}) dessus, de {cote(ET['cheville_ext'])} de chaque "
            "côté du montant."),
        "profil": (
            f"Profil juste à côté d'un montant. La tablette va jusqu'au mur ({ET['p']} de profondeur) et le montant "
            f"passe dans une entaille de {cote(ET['entaille'][0])} × {cote(ET['entaille'][1])}. Deux chevilles en acier "
            f"Ø 10 × {cote(ET['cheville'])}, peintes en noir, traversent le montant d'un flanc à l'autre et dépassent de "
            f"{cote(ET['cheville_ext'])} de chaque côté sous les joues de l'entaille. La cheville avant (à {MO['x_av']} "
            f"du mur), sous la tablette, la porte ; la cheville arrière (à {MO['x_ar']}), sur la tablette, l'empêche "
            f"de basculer vers l'avant. Les deux colonnes de trous sont décalées de {cote(MO['decalage'])} : "
            "l'épaisseur de la tablette plus une cheville, moins la rainure."),
        "travee": (
            f"Une travée vue de face : la tablette passe devant les montants et déborde de {ET['debord']} au-delà de "
            f"l'axe du dernier (≈ {cote(ET['debord'] - MO['l'] / 2)} au-delà du bois), ce qui permet deux tablettes au "
            f"même niveau sur des montants voisins sans se toucher ({cote(PAS - 2 * ET['debord'])} d'écart). Niveaux à "
            "35 : sept pas de trous, des livres jusqu'à 30."),
        "presentoir": (
            "Profil juste à côté d'un montant (comme le profil à plat de la section Le meuble). La tablette est "
            "pincée : le poids posé devant la fait pivoter sur la cheville avant, qui la porte par-dessous ; "
            "l'arrière veut alors se soulever et la cheville arrière, par-dessus, l'en empêche. Comme à plat, la "
            "cheville avant est prise dans une rainure sous la tablette, plus profonde ici "
            f"({cote(PR['prof'] * 10)} mm au lieu de {cote(RA['prof'] * 10)}) parce que la tablette penchée descend de "
            f"{cote(arr * PR['t'])} d'une cheville à l'autre. Le dessus reste plein ; entailles de 7,7 de profondeur au "
            f"lieu de {cote(ET['entaille'][1])} (le montant traverse la tablette de biais). Un rebord de 2 × 2 collé "
            f"devant retient ce qui est posé ; le devant descend de {cote(ET['p'] * PR['t'])}."),
        "percage": (
            f"Le même pour toutes les dispositions. Les cotes partent du bas du montant (z {MO['z0']}). Colonne "
            f"arrière à {MO['x_ar']} du mur, colonne avant à {MO['x_av']} : {len(MO['trous_av'])} trous Ø 10 par "
            f"colonne, tous les {MO['pas_trous']}, traversants (les deux flancs). Les deux colonnes sont décalées de "
            f"{cote(MO['decalage'])} en hauteur, l'épaisseur de la tablette plus une cheville moins la rainure "
            f"({cote(RA['prof'] * 10)} mm) : avec une tablette de {cote(PANNEAU['ep'])}, ce décalage devient "
            f"{cote(PANNEAU['ep'] + MO['trou'] - RA['prof'])}. Face avant : {EU['vis']} vis 6 × 120 dans des lamages Ø 15 "
            "de 1 de profondeur, rebouchés et peints. À corriger : la vis du milieu recoupe un trou de la colonne avant "
            "(voir les Contrôles)."),
        "entaille": (
            f"Les entailles se taillent dans le chant arrière : deux traits de scie sauteuse (ou scie à main) de "
            f"{cote(ET['entaille'][1])}, puis le fond au ciseau à bois ; {cote(ET['entaille'][0] - MO['l'])} de jeu en "
            f"largeur, {cote(ET['entaille'][1] - MO['p'])} en profondeur. Elles sont à {ET['debord']} de chaque bout "
            f"puis à {PAS} l'une de l'autre (sur une 244, à {pos} du bout sud)."),
    }


# ------------------------------------------------------------------ l'accroche : montage
def _etapes():
    return [
        ("Sonder la cloison ouest", "Percer un trou d'essai Ø 6 à l'emplacement d'une vis, derrière l'enfilade : poussière blanche et "
         "résistance franche = carreau de plâtre ; rouge = brique ; vide après 1,3 = plaque sur ossature (pas à 60, voir les points à valider). "
         "Passer le détecteur de réseaux sur toute la zone."),
        ("Débiter", "Refendre les plans en bandes de 32, puis couper les tablettes à longueur ; couper les montants à "
         f"{cote(L_MONTANT)} et les chevilles à {cote(ET['cheville'])}, bouts chanfreinés à la lime."),
        ("Faire le gabarit de perçage", "Dans la chute du dernier tasseau, percer à la perceuse à colonne deux trous Ø 10 "
         f"traversants aux cotes du plan de perçage (à {MO['x_ar']} et {MO['x_av']} du dos, décalés de l'épaisseur mesurée de la "
         f"tablette plus 1, moins {cote(RA['prof'] * 10)} mm de rainure). Vérifier avec une vraie tablette rainurée et deux chevilles : elle doit entrer sans forcer et ne pas jouer."),
        ("Percer les montants", "Pointer les trous sur un montant avec le gabarit, puis percer à la colonne avec une butée de "
         "profondeur et une cale de bout : les cinq montants identiques, bout bas contre la cale. Mèche à pointe de centrage, "
         "martyr dessous (le bois éclate à la sortie). Lamages Ø 15 et avant-trous des vis sur la face avant."),
        ("Entailler les tablettes", f"Tracer les axes depuis un bout ({ET['debord']}, puis tous les {PAS}), présenter chaque "
         f"tablette sur les montants couchés côte à côte pour vérifier, puis scier et ciseler les entailles {cote(ET['entaille'][0])} × "
         f"{cote(ET['entaille'][1])}. Puis les rainures, dessous : défonceuse, fraise droite Ø 10, guide parallèle contre le "
         f"chant arrière (axe à {f(MO['x_av'])}), deux largeurs décalées de 1 mm, deux passes en profondeur jusqu'à "
         f"{cote(RA['prof'] * 10)} mm ; {f(RA['long'])} de long centrés sur chaque entaille, bouts tracés au crayon et "
         "équarris au ciseau. Essayer d'abord sur la chute : la tablette doit se pincer entre les chevilles sans jeu."),
        ("Finir", "Poncer (120 puis 180). Tablettes : trois couches d'huile sur toutes les faces, entailles comprises. Montants : "
         "deux couches de laque noire mate. Chevilles : dégraisser, apprêt antirouille, une couche de laque."),
        ("Essai de charge", "Une chute de tablette entaillée sur la chute de montant, deux chevilles, 15 kg de livres pendant une "
         "semaine : la tablette ne doit ni pencher ni tasser le bois autour de la cheville avant."),
        ("Poser les montants", f"Tracer au laser l'horizontale du bas des montants (z {MO['z0']}) et les verticales des axes "
         f"(à {cote(MO['axes'][0])} du coin nord puis tous les {PAS}). Présenter chaque montant, pointer, percer le mur, "
         "cheviller, visser ; contrôler l'aplomb au niveau sur deux faces avant de serrer. Un écart de 2 mm de hauteur entre "
         "deux montants se voit sur une tablette de 134 : contrôler au laser les trous d'un même niveau."),
        ("Monter les tablettes", "Pour chaque tablette, du bas vers le haut : chevilles avant dans les trous voulus, tablette "
         "posée dessus (les montants dans les entailles, les chevilles avant dans les rainures), chevilles arrière "
         "glissées par-dessus. Reboucher les lamages, retoucher la laque."),
    ]


def etapes_montage() -> list[Etape]:
    """Les neuf étapes de l'ancienne page (ET:1045-1074), titre et texte tels quels."""
    return [Etape(t, f"<p>{escape(c)}</p>") for t, c in _etapes()]


OUTILS = ("<p>scie circulaire et rail de guidage (ou découpe en magasin si le service existe, à vérifier), scie sauteuse, "
          "ciseau à bois de 20, défonceuse et fraise droite Ø 10 (celle de la SDB), perceuse à colonne (ou support de "
          f"perceuse ; à main, les trous ne traversent pas {cote(MO['l'])} d'équerre), mèches bois Ø 10 et Forstner Ø 15, "
          "perceuse et mèche Ø 8 pour le mur, scie à métaux et étau, lime, ponceuse, laser croix, niveau, détecteur de "
          "réseaux, pinceaux.</p>")


# ------------------------------------------------------------------ l'accroche : textes de l'explication
FIXATIONS = "../../archives/salon-bibliotheque-fixation.html"


def _mecanisme():
    return (
        "<h2>Le mécanisme</h2>"
        f"<p>La <b>rainure</b> : sous chaque tablette, au droit de la cheville avant, {cote(RA['l'] * 10)} mm de large et "
        f"{cote(RA['prof'] * 10)} mm de profondeur (la moitié de la cheville), sur {f(RA['long'])} centrés sur chaque "
        f"entaille ({cote(RA_COTE)} de chaque côté). La cheville avant y est logée : la tablette ne peut plus avancer "
        "vers la pièce (il faudrait la faire passer de toute son épaisseur entre les deux chevilles, en levant le "
        "devant de plus de 10°, et le montant dans l'entaille l'en empêche), et la cheville ne peut plus glisser en "
        "long dans son trou, les deux bouts de la rainure l'arrêtent. Rien ne se voit de face ; de dessous, une fente "
        f"de {f(RA['long'])} autour de chaque montant, presque cachée par les bouts de cheville.</p>"
        f"<p>Une tablette se monte ou se descend de {MO['pas_trous']} en {MO['pas_trous']}, et peut glisser d'un "
        f"montant : toutes les entailles sont à {PAS} l'une de l'autre, seule sa longueur est fixée.</p>")


def _presentoir(e):
    arr = MO["x_av"] - MO["x_ar"]
    cas = [("au milieu de la tablette", ET["p"] / 2), ("contre le rebord", ET["p"] - 3),
           ("tout contre les montants", MO["p"] + 2)]
    lig = "".join(f'<tr><td>{a}</td><td class="num">{f(x)}</td><td class="num">{cote(round(2 * (x - MO["x_av"]) / arr + 1, 1))}</td>'
                  f'<td class="num">{f"{coincement(x):.2f}".replace(".", ",")}</td><td class="num">{cote(round(0.2 / coincement(x), 1))}</td></tr>'
                  for a, x in cas)
    entete = ('<th>Poids posé</th><th class="num">à … du mur</th><th class="num">serrage / poids</th>'
              '<th class="num">frottement minimal</th><th class="num">marge avec 0,2</th>')
    return (
        "<h2>Présentoir</h2>"
        f"<p>Possible à la place d'une courte, dans n'importe quelle disposition : une tablette dédiée, penchée de "
        f"{PR['deg']}° vers la pièce, pour une pochette de vinyle ou un livre d'art posé de face, sur les mêmes trous "
        "qu'une tablette à plat. Aucune disposition n'en a.</p>"
        f'<figure class="calepin">{DESSINS["presentoir"](e, aria=legendes(e)["presentoir"])}</figure>'
        "<h3>Ce qui l'empêche de glisser vers la pièce</h3>"
        f"<p>Penchée, la tablette est poussée le long de sa pente (flèche verte) par ≈ {round(PR['s'] * 100)} % du "
        "poids posé. Deux choses la retiennent.</p>"
        + _liste([
            "<b>La rainure</b>, qui l'arrête quoi qu'il arrive : chargée ou vide, cognée par-dessous, ou le devant "
            "soulevé pour glisser une pochette. Pour avancer, la tablette devrait passer de toute son épaisseur "
            f"({cote(ET['ep'])}) entre les deux chevilles : il faudrait lever le devant de plus de {PR['deg'] + 10}° (de "
            f"{PR['deg']}° penchée à 10° relevée), ce que le montant, dans l'entaille, ne laisse pas faire.",
            "<b>Le coincement (arc-boutement)</b>, comme un tiroir qu'on tire par un coin et qui se bloque : plus on "
            "charge le devant, plus les deux chevilles serrent la tablette, et le frottement grandit avec ce serrage. "
            f"Les chevilles n'étant qu'à {f(arr)} l'une de l'autre, ce serrage vaut plusieurs fois le poids posé ; la "
            "condition de non-glissement ne dépend alors pas du poids, seulement de la géométrie et du frottement. "
            "Chargée, la tablette ne pousse donc presque pas sur la rainure."])
        + _tableau(entete, lig)
        + note_source(
            f"Frottement minimal = tan {PR['deg']}° / (2 d / {f(arr)} + 1), d = distance du poids à la cheville avant. "
            "Acier sur bois : 0,2 à 0,6 selon les tableaux de frottement (voir les sources de la section Tenue). Le "
            "coincement disparaît dès qu'on soulève le devant : c'est la rainure qui tient alors.")
        + _liste([
            f"<b>Rainure du présentoir</b> : axe à {cote(PR['axe'])} du chant arrière (mesuré sur le dessous), "
            f"{cote(PR['l'] * 10)} × {cote(PR['prof'] * 10)} mm, sur {f(RA['long'])} centrés sur chaque entaille comme à "
            f"plat ; il reste {cote((ET['ep'] - PR['prof']) * 10)} mm de chêne au-dessus, "
            "tenue non vérifiée. Profondeur à ajuster à l'essai sur une chute : la tablette doit se pincer à "
            f"{PR['deg']}°, sans jeu.",
            "<b>Pose et retrait</b> : comme une tablette à plat (chevilles avant, tablette posée dessus, chevilles "
            "arrière glissées par-dessus) ; pour la retirer, on sort les chevilles arrière."]))


def tenue_dispo(e):
    ch, fx = e.ch, fixation(e)
    return (f'<p><b>Disposition {escape(e.nom)}</b> : ≈ {ch["poids"]:.0f} kg pleine ; le montant le plus chargé, '
            f'M{ch["m"] + 1}, porte ≈ {ch["max"]:.0f} kg. Sur ses vis : ≈ {fx["v"] / 9.81:.0f} kg de cisaillement chacune, '
            f'et ≈ {fx["t"] / 9.81:.0f} kg d\'arrachement sur celle du haut (la charge est à ≈ {cote(TN["e"])} du mur, le '
            f'montant bascule sur son pied), soit ≈ {kn(fx["r"])} kN sur la vis du haut.</p>')


def _tenue(e):
    R = RELECTURE
    verdict = lambda u: "correct pour des livres" if u < 0.8 else ("juste" if u <= 1 else "insuffisant")  # noqa: E731
    rows = "".join(f'<tr><td><b>{b.piece}</b> <small>{b.mode}</small></td><td class="num">{b.effort / 9.81:.0f} kg</td>'
                   f'<td class="num">{b.resistance / 9.81:.0f} kg</td><td class="num">{round(b.taux * 100)} %</td><td>{verdict(b.taux)}</td>'
                   f'<td>{escape(b.base)}</td></tr>' for b in bilan())
    rows = (f'<tr><td><b>Tablette (chêne), du mur vers la pièce</b> <small>pliée en travers du fil</small></td><td class="num">≈ {cote(R["contrainte"])} MPa</td>'
            f'<td class="num">{cote(R["norme"], 2)} MPa</td><td class="num">≈ {R["fois"]} fois</td><td>insuffisant</td>'
            "<td>relecture de menuiserie du 22/12/2026 : calcul en éléments finis, sans essai ; sécurité comprise</td></tr>") + rows
    entete = ('<th>Pièce</th><th class="num">Effort</th><th class="num">Résistance</th><th class="num">Taux</th>'
              '<th>Verdict</th><th>Base</th>')
    fx = fixation(max((etat(c) for c in CLES), key=lambda d: d.ch["max"]))
    src = [f'<a href="{u}">{escape(t)}</a>' for u, t in SOURCES_TENUE]
    return (
        "<h2>Tenue : poids et chute</h2>" + A_REVOIR_ICI +
        "<p>Recherche faite sur les règles de l'Eurocode 5 (assemblages par broches), les classes de bois EN 338 et les "
        "fiches de chevilles fischer (sources en bas de section). Le mécanisme est une <b>pince</b> : la tablette "
        f"pivote sur la cheville avant, et la cheville arrière, à {f(ARR)} seulement derrière, retient l'arrière qui "
        f"veut se soulever. Avec la charge à ≈ {cote(TN['e'])} du mur, la cheville arrière reprend ≈ "
        f"{cote(round(EU['arriere'] / EU['effort'], 1))} fois le poids posé, et la cheville avant ce poids plus ce "
        f"qu'elle retient. Cas étudié : {PAS} de tablette pleine de livres ({CHARGE_LIVRES} kg/m, et le poids du chêne) par montant, × "
        f"{cote(facteur())} au montant du milieu d'une longue (le plus chargé).</p>"
        "<h3>Ce qui peut céder</h3>"
        + _tableau(entete, rows)
        + note_source(
            f"Résistance caractéristique ; taux = effort × {cote(TN['gq'])} / (résistance × {cote(TN['kmod'])} / "
            f"{cote(TN['gm'])}) pour le bois, effort × {cote(TN['gq'])} / résistance pour l'acier (méthode de l'Eurocode 5, "
            "coefficients de mémoire). Calcul simplifié, charge au milieu de la partie devant le montant.")
        + _liste([
            "<b>Le chêne travaille dans son mauvais sens.</b> Le fil court le long du mur, et la tablette n'est tenue qu'à "
            f"l'arrière : elle plie en travers du fil, où le bois se fend. La relecture trouve environ {cote(R['contrainte'])} MPa avec des "
            f"livres ; la norme en admet {cote(R['norme'], 2)}, et un petit échantillon sans défaut casse vers {cote(R['rupture'])} en moyenne. Des "
            "livres ne la feraient sans doute pas tomber tout de suite, mais la réserve manque.",
            "<b>Jusqu'à la V1.9, cette page se trompait</b> : elle prenait la résistance dans le sens du fil. Son taux de 65 % et ses "
            "deux charges au bord d'une courte (55 et 100 kg) sont retirés. La relecture trouve environ "
            f"{R['appui']} MPa avec des livres et 40 kg appuyés au bord, devant un montant : rupture probable.",
            "<b>Ce que dit la flèche des Contrôles.</b> Elle mesure de combien la tablette plie d'un montant à l'autre, dans le sens "
            "du fil, bouts compris : presque rien. Elle ne contrôle ni la rupture, ni le porte-à-faux du mur vers la pièce, qui est le "
            "point faible.",
            "<b>Les chevilles peuvent-elles glisser de côté ?</b> La cheville avant, celle qui porte, non : elle est "
            "logée dans la rainure, dont les deux bouts l'arrêtent. La tablette ne peut pas non plus avancer vers la "
            "pièce. La cheville arrière, elle, n'est arrêtée par rien : chargée, le frottement la tient (≈ 0,2 à 0,6 "
            "fois l'effort, des dizaines de kilos) ; sur une tablette vide ou qu'on cogne, elle pourrait sortir de 1,5 "
            "et la tablette basculer de ce côté. Parade : un ajustement serré (la cheville entre au maillet, sortie "
            "avec un chasse-goupille), vérifié sur le gabarit ; ou un tour de gaine thermorétractable noire sur la "
            "partie dans le montant.",
            "<b>Les trous sont près des faces du montant.</b> L'Eurocode 5 demande au moins 3 d (30) entre une broche "
            f"et le bord du bois ; ici {f(MO['x_ar'] * 10)} côté mur et {f((MO['p'] - MO['x_av']) * 10)} côté pièce. "
            f"L'entraxe dans une colonne ({MO['pas_trous'] * 10} = 5 d) et entre les colonnes ({f(ARR * 10)} = 3 d) est "
            "juste conforme. Le risque est la fente du montant le long d'une colonne de "
            "trous, au perçage ou sur un nœud : percer à la mèche à pointe de centrage avec un martyr, refuser un "
            "tasseau à nœuds dans la zone percée. Un montant de 44 × 95 (Leroy Merlin) remettrait les pinces aux "
            "normes (trous à 3 et 6,5 du mur) ; il ne réglerait pas la tablette.",
            "<b>Des vis recoupent des trous.</b> " + " ; ".join(
                f"celle à {cote(z)} du sol{' (la vis de plus pour un carreau de plâtre)' if plus else ''}, le trou {col} du niveau {niv}"
                for z, col, niv, _, plus in vis_sur_trou()) + "."])
        + "<h3>Fixation au mur</h3>"
        + tenue_dispo(e)
        + "<p>C'est la cloison ouest (cellier et WC) qui porte tout, comme pour les variantes Vitsoe et fait maison de "
        f'la <a href="{FIXATIONS}">page Fixations</a> : sa nature décide de la quincaillerie. Repère : une cheville '
        "fischer DuoPower 8 × 40 est donnée pour 62 kg en brique pleine, 15 kg en plaque de plâtre de 12,5 et ≈ 0,25 kN "
        "en carreau de plâtre (fiche fischer, sécurité de 7 comprise ; la colonne du carreau de plâtre est lue dans "
        f"l'ordre des tailles, à confirmer). Au pire, la vis du haut reçoit ≈ {kn(fx['r'])} kN.</p>"
        + _liste([
            f"<b>Brique ou béton</b> : le dessin prévoit {EU['vis']} vis Ø 6 × 120 par montant (à 5, 60 et 115 du bas, par la face avant), "
            "chevilles nylon 8 × 50, têtes noyées dans un lamage Ø 15 bouché et peint. En brique creuse, c'est à la limite : 25 kg "
            "conseillés par cheville 8 × 40, d'après la relecture.",
            f"<b>Carreau de plâtre</b> : la vis du haut est à la charge recommandée. Passer à {EU['vis'] + 1} vis par "
            f"montant (une de plus en haut, à {VIS_EN_PLUS}, à déplacer : elle recoupe un trou), avec des chevilles de 10 (≈ 0,35 kN en carreau de plâtre chez "
            "fischer) ou des chevilles spéciales carreau de plâtre.",
            "<b>Plaque de plâtre sur ossature</b> : les rails sont à 60 ; passer le pas à 60 pour visser chaque "
            "montant dans un rail (débords ramenés à ≈ 9 aux deux bouts, tablettes plus longues), ou renforcer la "
            "cloison. Des chevilles dans la plaque seule : non.",
            "<b>Réseaux</b> : repérer les gaines du mur ouest avant de percer (détecteur), surtout côté WC."])
        + note_source("Sources consultées le 30/10/2026 :")
        + _liste(src)
        + note_source(
            "Non trouvé en ligne et pris de mémoire, à vérifier : kmod et γM de l'Eurocode 5, nuance de l'acier des "
            "ronds Weldom (supposé S235), classe du sapin Weldom (non classé, pris en C18). L'essai de charge du "
            "montage (chute de tablette, deux chevilles, 15 kg pendant une semaine) est trop léger pour trancher, d'après la relecture."))


# ------------------------------------------------------------------ le choix à faire : trois accroches possibles
# Des SCHÉMAS pour choisir, à l'échelle, qui n'entrent ni dans les planches, ni dans les achats, ni dans les contrôles : la
# solution retenue ira dans le meuble, et ce bloc partira. Cotes des solutions : relecture du 22/12/2026 et fiches ci-dessous.
SOURCES_CHOIX = dict(
    corniere=("https://www.bricodepot.fr/p/3232637109109/corniere-fer-lamine-a-chaud-l-2-5-m-l-3-x-p-3-cm", "Brico Dépôt, cornière d'acier 30 × 30 × 3, 2,50 m"),
    rail=("https://www.hubo.be/fr/p/element-system-classic-50-cremaillere-double-200cm-noir-2-pieces/584956/", "Hubo (Belgique), deux crémaillères doubles noires de 2 m, Element System"),
    console=("https://www.hubo.be/fr/p/element-system-classic-50-equerre-d-etagere-double-27cm-noir/584961/", "Hubo (Belgique), console double noire de 27, Element System"),
    royal=("https://dk3.dk/royal_system_collection", "DK3, Royal System : cotes et charge conseillée"),
    pira=("https://cdn.shopify.com/s/files/1/0543/5631/2259/files/pira.pdf", "String, guide de la Pira G2 : charge et pose"),
    pira_prix=("https://nordicnew.nl/en/go/product/143218995", "Nordic New (Pays-Bas), prix d'une Pira G2"),
    vitsoe=("https://www.vitsoe.com/site/download/495/606_Universal_Shelving_System_planning_guide.pdf", "Vitsœ, guide du système 606 (2013)"),
)
DATE_CHOIX = "22/12/2026"
C1 = dict(l=4.4, p=9.5, aile=3, ep=0.3, long=28, x1=30, boulons=(2.5, 7), barre=250, prix=24.50)      # cornières
C2 = dict(p=3, rail=(2.7, 1.4), console=27, haut=6.6, large=1.5, pas=5, lot=2, prix_lot=21.89, prix_console=4.69, kg=50)
C3 = dict(rail=(3.4, 1.9), l=80, p=30, ep=1.9, kg=15)                                                  # Royal System
EP_CHOIX = PANNEAU["ep"]                         # les solutions 1 et 2 sont dessinées à l'épaisseur du plan acheté
NOIR, BOIS = "mont", "shelfc"


def _svg_choix(boite, o, aria):
    x, y, l, h = boite
    return f'<svg viewBox="{f(x)} {f(y)} {f(l)} {f(h)}" role="img" aria-label="{escape(aria, quote=True)}">{"".join(o)}</svg>'


def _profil_choix(dessine, aria):
    """Le cadre commun des profils : le mur à gauche, le dessus de la tablette à z = 0, 38 cm sur 30."""
    k = 8
    X, Z = (lambda x: x * k), (lambda z: -z * k)
    o = [rect(X(-2.5), Z(12), 0, Z(-17), "mur-h"), text(X(-1.2), Z(12.8), "mur", "lbl")] + dessine(k, X, Z)
    return _svg_choix((X(-4), Z(14.5), 41 * k, 33 * k), o, aria)


def _face_choix(axes, l, z0, z1, tablette, dessine, aria, cls=NOIR):
    """Le cadre commun des vues de face : deux montants, deux tablettes à 35 l'une de l'autre."""
    k = 3.6
    X, Z = (lambda y: y * k), (lambda z: -z * k)
    o = [rect(X(y - l / 2), Z(z1), X(y + l / 2), Z(z0), cls) for y in axes]
    a, b, ep = tablette
    for z in (0, 35):
        o += [q for y in axes for q in dessine(X, Z, y, z)] + [rect(X(a), Z(z), X(b), Z(z - ep), BOIS)]
    return _svg_choix((X(-15), Z(53), 90 * k, 73 * k), o, aria)


def _dessins_probleme():
    ep, r = ET["ep"], MO["trou"] / 2

    def profil(k, X, Z):
        chute = lambda x: 0 if x < MO["x_av"] else -4.5 * ((x - MO["x_av"]) / (ET["x1"] - MO["x_av"])) ** 1.4  # noqa: E731
        xs = [0, MO["x_av"]] + [MO["x_av"] + (ET["x1"] - MO["x_av"]) * i / 12 for i in range(1, 13)]
        plie = [(X(x), Z(chute(x))) for x in xs] + [(X(x), Z(chute(x) - ep)) for x in reversed(xs)]
        xc, xp = MO["p"], TN["e"]
        return [rect(0, Z(12), X(MO["p"]), Z(-17), NOIR), poly(BOIS, plie),
                f'<circle class="acier" cx="{f(X(MO["x_av"]))}" cy="{f(Z(-ep - r))}" r="{f(r * k)}"/>',
                f'<circle class="acier" cx="{f(X(MO["x_ar"]))}" cy="{f(Z(r))}" r="{f(r * k)}"/>',
                f'<path class="fl" d="M{f(X(xc))} {f(Z(0.4))} l3 7 l-4 5 l3 5"/>',
                fleche(X(xp), Z(8), X(xp), Z(chute(xp) + 0.3)), text(X(xp), Z(8.8), "les livres", "lbl"),
                text(X(MO["p"] + 1.2), Z(3), "ça se fend ici", "lbl rouge", "start"),
                text(X(MO["p"] + 1.2), Z(-10), "tenue ici seulement,", "lbl", "start"),
                text(X(MO["p"] + 1.2), Z(-11.8), "par deux chevilles", "lbl", "start")]

    k = 3.6
    X, V = (lambda y: y * k), (lambda x: x * k)
    a, b, (ce, pe) = -ET["debord"], PAS + ET["debord"], ET["entaille"]
    o = [rect(X(a - 3), V(-3), X(b + 3), 0, "mur-h"), text(X(PAS / 2), V(-4.2), "mur", "lbl"), rect(X(a), 0, X(b), V(ET["p"]), BOIS)]
    o += [f'<line class="fil" x1="{f(X(a))}" y1="{f(V(x))}" x2="{f(X(b))}" y2="{f(V(x))}"/>' for x in range(2, ET["p"], 3)]
    o += [q for y in (0, PAS) for q in (rect(X(y - ce / 2), 0, X(y + ce / 2), V(pe), "vide"), rect(X(y - MO["l"] / 2), 0, X(y + MO["l"] / 2), V(MO["p"]), NOIR))]
    o += [f'<line class="fl" x1="{f(X(a))}" y1="{f(V(pe))}" x2="{f(X(b))}" y2="{f(V(pe))}" stroke-dasharray="6 4"/>',
          text(X(PAS / 2), V(pe + 6), "la fente suivrait le fil", "lbl"), text(X(PAS / 2), V(ET["p"] + 5), "côté pièce", "lbl")]
    return ((_profil_choix(profil, "Profil : la tablette, tenue près du mur par deux chevilles, plie vers le bas et se fend devant le montant"),
             "De profil. Le pli est très exagéré."),
            (_svg_choix((X(-20), V(-9), 95 * k, 49 * k), o, "Vue de dessus : les lignes du bois courent le long du mur, la fente les suit"),
             "De dessus. Les lignes sont le fil du bois : il court le long du mur."))


def _dessins_cornieres():
    def profil(k, X, Z):
        z, c = -EP_CHOIX, C1
        return [rect(0, Z(12), X(c["p"]), Z(-17), NOIR), rect(0, 0, X(ET["x1"]), Z(z), BOIS),
                rect(X(c["x1"] - c["long"]), Z(z), X(c["x1"]), Z(z - c["aile"]), "fer"),
                rect(X(c["x1"] - c["long"]), Z(z), X(c["x1"]), Z(z - c["ep"]), NOIR),
                *(f'<circle class="acier" cx="{f(X(x))}" cy="{f(Z(z - 1.6))}" r="{f(0.4 * k)}"/>' for x in c["boulons"]),
                cote_h(0, X(ET["x1"]), Z(6), str(ET["x1"])), cote_h(0, X(c["p"]), Z(12.6), cote(c["p"])),
                text(X(c["p"] + 1.2), Z(-8.5), f"cornière noire, jusqu'à {c['x1']} du mur", "lbl", "start"),
                text(X(c["p"] + 1.2), Z(-10.5), "deux boulons à travers le montant", "lbl", "start")]

    def face(X, Z, y, z):
        b, c = z - EP_CHOIX, C1
        m = c["l"] / 2
        return [q for s in (-1, 1) for q in (
            rect(X(min(y + s * m, y + s * (m + c["aile"]))), Z(b), X(max(y + s * m, y + s * (m + c["aile"]))), Z(b - c["ep"]), NOIR),
            rect(X(min(y + s * m, y + s * (m + c["ep"]))), Z(b), X(max(y + s * m, y + s * (m + c["ep"]))), Z(b - c["aile"]), NOIR))]
    return ((_profil_choix(profil, "Profil : une cornière d'acier noire, boulonnée au montant, avance sous la tablette"), "De profil, à l'échelle."),
            (_face_choix((0, PAS), C1["l"], -18, 50, (-ET["debord"], PAS + ET["debord"], EP_CHOIX), face,
                         "Face : un petit L noir sous la tablette, de chaque côté des montants"), "De face, à l'échelle."))


def _dessins_cremaillere():
    c = C2

    def profil(k, X, Z):
        z, x0 = -EP_CHOIX, c["p"]
        return [rect(0, Z(12), X(x0), Z(-17), NOIR), rect(X(x0 - c["rail"][1]), Z(12), X(x0), Z(-17), "fer"), rect(0, 0, X(ET["x1"]), Z(z), BOIS),
                poly("fer", [(X(x0), Z(z)), (X(x0 + c["console"]), Z(z)), (X(x0 + c["console"]), Z(z - 1.5)), (X(x0), Z(z - c["haut"]))]),
                cote_h(0, X(ET["x1"]), Z(6), str(ET["x1"])), cote_h(X(x0), X(x0 + c["console"]), Z(-11.5), str(c["console"])),
                text(X(x0 + 1.2), Z(9.5), "crémaillère dans le montant", "lbl", "start"),
                text(X(x0 + 1.2), Z(-14.5), "console accrochée à la crémaillère", "lbl", "start")]

    def face(X, Z, y, z):
        fentes = [rect(X(y + s - 0.2), Z(h + 1), X(y + s + 0.2), Z(h), "fente") for s in (-0.7, 0.7)
                  for h in range(z - 15, z + (35 if z == 0 else 14), c["pas"])]
        return fentes + [rect(X(y - c["large"] / 2), Z(z - EP_CHOIX), X(y + c["large"] / 2), Z(z - EP_CHOIX - c["haut"]), "fer")]
    return ((_profil_choix(profil, "Profil : une console noire, accrochée à une crémaillère encastrée dans le montant, porte la tablette"),
             "De profil, à l'échelle ; la forme de la console est de principe."),
            (_face_choix((0, PAS), MO["l"], -18, 50, (-ET["debord"], PAS + ET["debord"], EP_CHOIX), face,
                         "Face : deux rangées de fentes dans chaque montant noir, une console sous chaque appui"), "De face, à l'échelle."))


def _dessins_commerce():
    c = C3

    def profil(k, X, Z):
        x0 = c["rail"][1]
        return [rect(0, Z(12), X(x0), Z(-17), BOIS), rect(X(x0), 0, X(x0 + c["p"]), Z(-c["ep"]), BOIS),
                poly("fer", [(X(x0), Z(-c["ep"])), (X(x0 + 22), Z(-c["ep"])), (X(x0 + 22), Z(-c["ep"] - 0.6)), (X(x0), Z(-c["ep"] - 4))]),
                cote_h(X(x0), X(x0 + c["p"]), Z(6), str(c["p"])),
                text(X(x0 + 1.2), Z(9.5), "rail en bois vissé au mur", "lbl", "start"),
                text(X(x0 + 1.2), Z(-9.5), "attache en métal", "lbl", "start")]
    e = c["l"] + c["rail"][0]
    k = 3
    X, Z = (lambda y: y * k), (lambda z: -z * k)
    o = [rect(X(y - c["rail"][0] / 2), Z(50), X(y + c["rail"][0] / 2), Z(-18), BOIS) for y in (0, e)]
    for z in (0, 35):
        o += [rect(X(c["rail"][0] / 2), Z(z), X(e - c["rail"][0] / 2), Z(z - c["ep"]), BOIS)]
        o += [rect(X(min(y, y + s)), Z(z - c["ep"]), X(max(y, y + s)), Z(z - c["ep"] - 4), "fer") for y, s in ((c["rail"][0] / 2, 0.5), (e - c["rail"][0] / 2, -0.5))]
    o.append(cote_h(X(c["rail"][0] / 2), X(e - c["rail"][0] / 2), Z(16), str(c["l"])))
    return ((_profil_choix(profil, "Profil du Royal System : un rail de bois au mur, une attache de métal, une tablette de bois"),
             "Royal System de profil, à l'échelle ; la forme de l'attache est de principe."),
            (_svg_choix((X(-12), Z(53), 108 * k, 73 * k), o, "Face du Royal System : des tablettes de 80 entre des rails de bois"),
             "Royal System de face, à l'échelle."))


def _paire(dessins):
    return '<div class="choix">' + "".join(f"<figure>{svg}<figcaption>{legende}</figcaption></figure>" for svg, legende in dessins) + "</div>"


def _fiche_choix(voit, porte, difficulte, tarif, change):
    lignes = zip(("Ce qu'on voit", "Ce que ça porte", "Difficulté", "Prix", "Ce qui change"), (voit, porte, difficulte, tarif, change))
    return "<table><tbody>" + "".join(f'<tr><th scope="row">{a}</th><td>{b}</td></tr>' for a, b in lignes) + "</tbody></table>"


def le_choix(e):
    """Le chapitre « Accroche : le choix à faire », en tête de l'Explication."""
    src = {k: f'<a href="{u}">{escape(t)}</a>' for k, (u, t) in SOURCES_CHOIX.items()}
    appuis = sum(t["b"] - t["a"] + 1 for t in e.ts)                    # croisements d'une tablette et d'un montant
    kg = EU["effort"] * facteur() / 9.81
    par_barre = int(C1["barre"] // (C1["long"] + KERF_METAL))
    n_barres = math.ceil(2 * appuis / par_barre)
    p1 = n_barres * C1["prix"]
    lots = math.ceil(MO["n"] / C2["lot"])
    p2 = lots * C2["prix_lot"] + appuis * C2["prix_console"]
    longues = sorted({round(t["y1"] - t["y0"]) for t in e.ts if t["y1"] - t["y0"] > 134.5}, reverse=True)
    coupe = (f" Longueur conseillée : 134 au plus, pour que chaque tablette touche bien tous ses appuis ; ici, {' et '.join(map(str, longues))} "
             f"dépasse{'nt' if len(longues) > 1 else ''}." if longues else " Les longueurs de cette disposition conviennent (134 au plus).")
    livres_80 = CHARGE_LIVRES * C3["l"] / 100
    ligne = lambda *c: "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"  # noqa: E731
    return (
        "<h2>Accroche : le choix à faire</h2>"
        "<p>La tablette n'est tenue que tout près du mur, par deux chevilles, et les livres pèsent devant. Elle plie donc en travers "
        "du fil du chêne, le sens où le bois se fend comme une bûche. Il faut un support en métal qui avance sous elle.</p>"
        "<p><b>D'ici là, ne rien percer, fabriquer ni acheter pour l'accroche.</b> Les dessins ci-dessous servent à choisir : le meuble, "
        "ses plans et ses achats n'ont pas changé.</p>"
        + _paire(_dessins_probleme())
        + "<h3>Solution 1 : cornières noires sous les tablettes (conseillée)</h3>" + _paire(_dessins_cornieres())
        + _fiche_choix(
            f"Presque le dessin actuel. Un trait noir sous la tablette et une aile de {C1['aile']} contre chaque côté du montant ; surtout visible assis, "
            "par-dessous.",
            "<b>Calculé, pas essayé</b> : des livres lourds (40 kg par mètre), ou une personne qui appuie 40 kg au bord. Pour des vinyles partout, "
            "le calcul est à refaire.",
            "Moyenne : scier, percer et peindre l'acier. Plus de rainure sous les tablettes ni de perçage au dixième de millimètre.",
            f"<b>{prix(p1)}</b> de cornières : {n_barres} barres de 2,50 m à {prix(C1['prix'])}, pour {2 * appuis} morceaux de {C1['long']}. Boulons, "
            "peinture et montants plus profonds non compris, à chiffrer.",
            f"Montants plus profonds : {cote(C1['l'])} × {cote(C1['p'])} au lieu de {cote(MO['l'])} × {MO['p']}, et entailles assorties. Il reste "
            f"{cote(ET['x1'] - C1['p'])} devant eux pour les livres, au lieu de {ET['x1'] - MO['p']}.{coupe}")
        + "<h3>Solution 2 : crémaillère noire et consoles</h3>" + _paire(_dessins_cremaillere())
        + _fiche_choix(
            "Deux rangées de fentes noires dans chaque montant noir, et une console noire sous chaque appui. L'allure est plus « rayonnage ».",
            f"<b>Donné par le vendeur</b> : {C2['kg']} kg sur la fiche de la console, sans dire si c'est par pièce ou par paire. Les livres en demandent environ "
            f"{kg:.0f} à la plus chargée.",
            "La plus simple à régler : les consoles s'accrochent tous les 5 cm. Il reste une longue rainure à creuser dans chaque montant.",
            f"<b>{prix(p2)}</b> : {lots} lots de deux crémaillères à {prix(C2['prix_lot'])} et {appuis} consoles de {C2['console']} à {prix(C2['prix_console'])}. Prix "
            "hors promotion, lus en Belgique ; ni bois ni vis. À retrouver en France.",
            f"Montants moins profonds, environ {C2['p']} au lieu de {MO['p']} : {ET['x1'] - C2['p']} pour les livres. Plus aucun trou de cheville. Le "
            "réglage tous les 5 cm et les tablettes en chêne restent.")
        + "<h3>Solution 3 : un système du commerce</h3>" + _paire(_dessins_commerce())
        + _fiche_choix(
            "Un autre meuble. Le Royal System, dessiné ici, est tout en bois avec des attaches en métal. La Pira G2 et le Vitsœ 606 ont des tablettes en métal.",
            f"<b>Donné par les fabricants</b> : Royal System, {C3['kg']} kg conseillés par tablette de {C3['l']}, alors que des livres y pèsent environ "
            f"{livres_80:.0f} kg. Pira G2, 50 kg par tablette. Vitsœ 606 : pas de chiffre dans son guide, cela dépend du mur.",
            "La plus facile : rien à fabriquer. Il reste à bien fixer au mur.",
            "Royal System et Vitsœ : <b>inconnu</b>, sur demande. Repère pour la Pira G2 : 4&nbsp;392&nbsp;€ (3&nbsp;864&nbsp;€ en promotion) pour 6 tablettes, 2 petits meubles et "
            "2 serre-livres, chez un vendeur néerlandais.",
            f"Tout : les dispositions, les longueurs, le chêne massif. <b>La Pira G2 pose ses montants au sol, là où se trouve l'enfilade</b> : elle ne va "
            "pas telle quelle. Royal System et Vitsœ s'accrochent au mur.")
        + "<h3>En bref</h3>"
        + _tableau("<th>Solution</th><th>Aspect</th><th>Des livres ?</th><th>Travail</th><th>Prix connu</th>",
                   ligne("<b>1. Cornières</b>", "le plus proche du dessin", "oui, d'après le calcul", "moyen", f"{prix(p1)}, sans boulons ni montants")
                   + ligne("<b>2. Crémaillère</b>", "consoles visibles", "oui, d'après la fiche", "moyen", f"{prix(p2)}, sans bois ni vis")
                   + ligne("<b>3. Commerce</b>", "un autre meuble", "Royal : non ; Pira : oui, mais posée au sol ; Vitsœ : selon le mur", "faible", "Pira : 4&nbsp;392&nbsp;€ ; autres inconnus"))
        + "<p><b>Conseil : la solution 1.</b> L'acier plie à la place du chêne, et l'on garde ce qui fait ce meuble : les montants sombres, les tablettes en "
        "chêne et leurs entailles. Si le réglage facile compte plus que la discrétion, prendre la solution 2.</p>"
        "<h3>À savoir avant de commencer</h3>"
        + _liste([
            "<b>De quoi est fait le mur ouest.</b> Les trois solutions y accrochent tout le poids (sauf la Pira G2, posée au sol). Chercher d'abord les câbles et les "
            "tuyaux au détecteur, puis percer un petit trou d'essai. Brique pleine ou béton : bon. Brique creuse ou carreau de plâtre : plus de vis, ou un "
            "scellement. Plaque de plâtre : se visser dans les rails ou renforcer.",
            "<b>L'essai, pour les solutions 1 et 2.</b> Monter le support choisi sur un bout de montant, avec une chute de chêne de 30 de long, le fil le "
            "long du mur. Suspendre des sacs à 27 du dos du montant : 14 kg une heure, 28 kg une semaine, 57 kg dix minutes. Recommencer avec une "
            "seconde chute. Une fente ou un support qui bouge, sur l'une des deux : on ne construit pas. Garder les sacs à 5 du sol, et les pieds hors de dessous.",
            f"<b>L'épaisseur des tablettes.</b> Le dessin dit {cote(ET['ep'])}, le plan de chêne en vente fait {cote(PANNEAU['ep'])} : je conseille de tout dessiner à "
            f"{cote(PANNEAU['ep'])}, en même temps que la nouvelle accroche."])
        + note_source(f"Prix et charges lus le {DATE_CHOIX}, stock non vérifié. Sources : " + " ; ".join(src.values()) + ". La charge de la solution 1 et l'essai "
                      "viennent de la relecture de menuiserie du même jour. Les calculs sont plus bas, dans « Tenue »."))


# ================================================================== ④ la fiche : planches, débit, achats, contrôles
FORMATS = {   # ce qui se coupe, et dans quoi (une cote du dessin plus grande que le brut est dite par les Contrôles)
    "plan": dict(nom=PANNEAU["nom"], court="chêne massif", L=BANDE, l=PANNEAU["p"], ep=PANNEAU["ep"], matiere="chene", bois=True),
    "tasseau": dict(nom=TASSEAU["nom"], court="sapin peint en noir", L=TASSEAU["l"], l=TASSEAU["s"][1], ep=TASSEAU["s"][0],
                    matiere="pin_noir"),
    "rond": dict(nom=ROND["nom"], court="acier peint en noir", L=ROND["l"], l=ROND["d"], ep=ROND["d"], matiere="acier"),
}
GROUPES = {"montant": ("M", "Montants"), "tablette": ("T", "Tablettes"), "cheville": ("C", "Chevilles")}


def planches(ts):
    """Toutes les pièces à leur place : montants, puis chaque tablette avec ce qui la tient."""
    ps = [Planche("Montant", f"montant M{i + 1}", "", (0, MO["p"]), (y - MO["l"] / 2, y + MO["l"] / 2), (MO["z0"], MO["z1"]),
                  "z", "montant", "tasseau", repere="M") for i, y in enumerate(MO["axes"])]
    for t in ts:
        ps.append(Planche("Tablette", f'tablette {t["rep"]}', f'M{t["a"] + 1} à M{t["b"] + 1}', (ET["x0"], ET["x1"]), (t["y0"], t["y1"]),
                          (t["z"] - ET["ep"], t["z"]), "y", "tablette", "plan", repere=t["type"], morceaux=morceaux_tablette(t)))
        ps += chevilles(t)
    return ps


def meuble(dispo, ts):
    return Meuble(f"Étagères, disposition {dispo['nom']}", NATURE, planches(ts), etat=ETAT, cotes=COTES, panneaux=FORMATS,
                  groupes=GROUPES, trait=KERF,
                  charges=[Charge("Tablette", KG_M * PAS / 100, f"{CHARGE_LIVRES} kg de livres par mètre, chêne compris", portee=PAS)])


def pieces_3d(dispo=None):
    """Les volumes d'une disposition (sa clé ; celle du plan du salon par défaut) : vue iso et rendus Blender."""
    return volumes(etat(dispo or CLES[0]).m)


def bandes(ts):
    """Refente des plans de chêne en bandes, tablettes rangées dedans (commun/meuble.py) : plans, bandes, tablettes."""
    par = {t["rep"]: t for t in ts}
    pans = calepiner([(t["rep"], t["l"], ET["p"]) for t in ts], dict(L=BANDE, l=PANNEAU["p"]), KERF)
    return [[[par[rep] for rep, *_ in b["poses"]] for b in pa["bandes"]] for pa in pans]


def charges(ts):
    par, tmax = [0.0] * MO["n"], 0
    for t in ts:
        cs = COEF[t["n"] - 1]
        for i, k in enumerate(range(t["a"], t["b"] + 1)):
            trib = cs[i] * PAS + (ET["debord"] if i in (0, t["n"] - 1) else 0)
            par[k] += trib / 100 * KG_M
            tmax = max(tmax, trib)
    par = [v + KG_MONTANT for v in par]
    k = max(range(MO["n"]), key=lambda i: par[i])
    return dict(par=par, max=par[k], m=k, poids=sum(par), trib=tmax, facteur=tmax / PAS)


def lignes_achat(e) -> list[dict]:
    accroche, finition = achats_accroche(e)
    lst = [
        dict(poste="Montants", article="Tasseau sapin du Nord raboté 240 × 69 × 44, petits nœuds (2,39 m)",
             ref="9000489", magasin="weldom", qte=N_TASSEAUX, pu=14.10, statut="relevé",
             url="https://www.weldom.fr/p/tasseau-sapin-nord-240x69x44-9000489"),
        dict(poste="Tablettes", article="Plan de travail chêne massif lamellé-collé abouté 250 × 65 × 2,6 (≈ 30,8 kg)",
             ref="3428350070417", magasin="castorama", qte=len(e.panneaux), pu=99.00, statut="relevé",
             url="https://www.castorama.fr/plan-de-travail-en-chene-massif-l-250-x-l-65-x-ep-2-6-cm/3428350070417_CAFR.prd",
             note="éco-participation de 2,30 € peut-être en sus ; plan absent chez Weldom en 2,6"),
        *accroche,
        dict(poste="Finition", article="Laque boiserie Valénite Dulux Valentine noir mat 0,5 L (glycéro)", ref="5592757",
             magasin="weldom", qte=1, pu=27.70, statut="relevé",
             url="https://www.weldom.fr/p/peinture-laque-boiserie-valenite-dulux-valentine-noir-mat-0-5-l-5592757",
             note=f"montants ≈ {cote(SURF_PEINT)} m², deux couches, et chevilles ; 25,90 € sur la liste du rayon"),
        dict(poste="Finition", article="Huile plan de travail Resist'Activ V33 incolore mat 1 L", ref="5566676",
             magasin="weldom", qte=1, pu=34.00, statut="relevé",
             url="https://www.weldom.fr/p/huile-plan-de-travail-resist-activ-v33-incolore-mat-1-l-5566676",
             note=f"tablettes ≈ {cote(e.surf_huile)} m², trois couches toutes faces"),
        *finition,
    ]
    for a in lst:
        a["total"] = round(a["qte"] * a["pu"], 2)
    return lst


def nom_magasin(a) -> str:
    """Nom court du magasin d'un achat (ET:768-770, sans le lien)."""
    return MAGASINS[a["magasin"]]["nom"].split(" Marseille")[0]


@functools.cache
def etat(cle: str) -> SimpleNamespace:
    """Tout ce qui se calcule d'une disposition, une fois."""
    if cle not in CLES:
        raise ValueError(f"salon/etageres : disposition « {cle} » inconnue ; connues : {', '.join(CLES)}")
    dispo = disposition(cle)
    ts = tablettes(dispo)
    ecarts = controle(ts)
    libres(ts)
    e = SimpleNamespace(cle=dispo["cle"], nom=dispo["nom"], idee=dispo["idee"], ts=ts, ecarts=ecarts, m=meuble(dispo, ts))
    e.types = {}
    for t in sorted(ts, key=lambda t: -t["lh"]):
        d = e.types.setdefault(t["type"], dict(type=t["type"], nb=0, l=t["l"], lh=t["lh"], n=t["n"]))
        d["nb"] += 1
    e.kit = " + ".join(f'{d["nb"]} × {d["type"]}' for d in e.types.values())
    e.n_tailles = len({d["lh"] for d in e.types.values()})
    e.refusees = [t for t in ts if t["l"] > BANDE or ET["p"] > PANNEAU["p"]]
    e.panneaux = bandes([t for t in ts if t not in e.refusees])
    e.complet = not e.refusees and L_MONTANT <= TASSEAU["l"]
    e.entailles = sum(t["n"] for t in ts)
    e.chevilles = 2 * e.entailles
    e.par_rond, e.n_ronds = barres(ROND["l"], ET["cheville"], e.chevilles + RECHANGE_CHEVILLES, KERF_METAL)
    e.metres = sum(t["lh"] for t in ts) / 100
    e.niveaux = sorted({z for t in ts for z in t["zs"]})
    e.ch = charges(ts)
    e.surf_huile = sum(t["l"] * (2 * ET["p"] + 2 * ET["ep"]) + 2 * ET["p"] * ET["ep"] for t in ts) / 1e4   # m²
    e.achats = lignes_achat(e)
    e.total = round(sum(a["total"] for a in e.achats), 2)
    e.releve = round(sum(a["total"] for a in e.achats if a["statut"] == "relevé"), 2)
    e.estime = round(e.total - e.releve, 2)
    libs = [v for t in ts for v, plafond in t["libres"] if not plafond]
    e.libre_min, e.libre_max = min(libs, default=0), max(libs, default=0)
    return e


def lignes_debit(e) -> list[dict]:
    """Liste des pièces d'une disposition : montants, une ligne par type de tablette, chevilles (ET:235-251)."""
    out = [dict(rep="M", nom="Montant", n=MO["n"], dims=f'{cote(L_MONTANT)} × {cote(MO["l"])} × {cote(MO["p"])}',
                matiere="sapin raboté, peint en noir mat",
                de=f'{N_TASSEAUX} tasseaux, {PAR_TASSEAU} montants par tasseau ; le reste du dernier sert de gabarit '
                   f'de perçage et d\'essai')]
    for d in e.types.values():
        reps = ", ".join(t["rep"] for t in e.ts if t["type"] == d["type"])
        de = f'{d["n"]} entailles de {cote(ET["entaille"][0])} × {cote(ET["entaille"][1])} ; {reps}'
        out.append(dict(rep=d["type"], nom=f'Tablette de {d["n"] - 1} travée'
                        + ("s" if d["n"] > 2 else ""), n=d["nb"], dims=f'{cote(d["l"])} × {ET["p"]} × {cote(ET["ep"])}',
                        matiere="chêne massif, huilé", de=de))
    return out + lignes_accroche(e)


def obstacles():
    """Ce qui entoure les étagères : l'enfilade, et tout ce que l'enfilade a déjà autour d'elle (murs, cadre du passage,
    meubles du salon), plus le plafond."""
    sortie = [o for o in enfilade.obstacles() if not o.nom.startswith(("montant ", "etagere "))]
    return sortie + [Obstacle("enfilade", (0, EN["p"]), (EN["y0"], EN["y1"]), (0, EN["z1"])),
                     Obstacle("plafond", (0, L_SALON), (0, P_SALON), (H, H + 10))]


def _bruts(e):
    """Les pièces dans ce qu'on achète : longueurs, puis sections du dessin contre sections du commerce."""
    sortie = [Alerte("bloquant", f'Tablette {t["rep"]} ({cote(t["l"])} × {cote(ET["p"])}) : ne tient pas dans le plan de chêne',
                     f'{cote(BANDE)} × {cote(PANNEAU["p"])} utiles. Elle manque dans les achats et dans le total.') for t in e.refusees]
    if L_MONTANT > TASSEAU["l"]:
        sortie.append(Alerte("bloquant", f"Montant de {cote(L_MONTANT)} : plus long que son tasseau", f'{cote(TASSEAU["l"])} de long.'))
    if not sortie:
        sortie.append(Alerte("ok", "Les longueurs tiennent dans les bruts achetés",
                             f'{len(e.ts)} tablettes dans {len(e.panneaux)} plans, {MO["n"]} montants dans {N_TASSEAUX} tasseaux.'))
    ecart = round(ET["ep"] - PANNEAU["ep"], 2)
    if ecart:
        sortie.append(Alerte("bloquant", f'Tablettes dessinées à {cote(ET["ep"])}, plan de chêne acheté de {cote(PANNEAU["ep"])}',
                             _effet_epaisseur(ecart), (("fiche du plan", FICHE_PLAN),)))
    l, p = TASSEAU["s"]
    if (l, p) != (MO["l"], MO["p"]):
        sortie.append(Alerte("verifier", f'Montants dessinés à {cote(MO["l"])} × {cote(MO["p"])}, tasseau acheté de {cote(l)} × {cote(p)}',
                             f'Mesurer le tasseau avant de tailler : à la cote du dessin, il aurait {cote(ET["entaille"][0] - l)} de jeu en '
                             "largeur dans la tablette.", (("fiche du tasseau", FICHE_TASSEAU),)))
    return sortie


def _place(e):
    """Au-dessus de l'enfilade, et à côté du passage."""
    dessous, bas = min(t["z"] for t in e.ts) - ET["ep"], MO["z0"] - EN["z1"]
    cadre = PASSAGE["y0"] - PASSAGE["cadre"] - max(t["y1"] for t in e.ts)
    sortie = [Alerte("ok" if bas > 0 else "bloquant", f'{cote(dessous - EN["z1"])} entre l\'enfilade et la première tablette',
                     f'Montants à {cote(bas)} au-dessus d\'elle. Ses portes et ses tiroirs s\'ouvrent plus bas : rien ne les gêne.')]
    if cadre >= 0:
        sortie.append(Alerte("ok", f"{cote(cadre)} entre les tablettes et le cadre du passage", "Le passage n'a pas de porte."))
    return sortie


def alertes(e):
    """Contrôles communs (commun/meuble_controles.py), puis ceux du meuble ; les plus graves d'abord."""
    toutes = alertes_accroche(e) + _bruts(e) + controler(e.m, obstacles(), dict(ps=[], refusees=[])) + e.ecarts + _place(e)
    return sorted(toutes, key=lambda a: list(GRAVITES).index(a.niveau))


# ================================================================== ⑤ les dessins
# échelles (unités de dessin par cm) des dessins de Plans mis en cm
ECHELLES = {"elevation": 2.4, "dessus": 2.6, "profil": 9, "travee": 3}
RANG = TABLETTES[1][0] - TABLETTES[0][0]         # d'un rang de tablettes au suivant


def _label(aria, defaut):
    """`aria-label` du dessin : `aria` échappé, ou l'ancien (déjà écrit tel que l'ancienne page l'écrivait)."""
    return escape(aria, quote=True) if aria else defaut


def _elevation(e, mini=False, aria=""):
    """Mur ouest vu depuis la pièce (sud à gauche, nord à droite) : enfilade en contour, montants, tablettes, bouts de
    chevilles, cotes ; mini : vignette sans cotes ni textes."""
    k, Y = ECHELLES["elevation"], EN["y1"]
    U = lambda y: (Y - y) * k  # noqa: E731
    V = lambda z: (H - z) * k  # noqa: E731
    l = MO["l"]
    o = [rect(0, V(H), U(0), V(0), "bgwall")]
    if not mini:
        o += [f'<line class="floorl" x1="-70" y1="{f(V(0))}" x2="{f(U(0) + 30)}" y2="{f(V(0))}"/>',
              f'<line class="ceil" x1="-70" y1="{f(V(H))}" x2="{f(U(0) + 30)}" y2="{f(V(H))}"/>',
              text(U((EN["y0"] + EN["y1"]) / 2), V(EN["z1"] / 2 + 5), "enfilade (page Enfilade)", "lbl muted")]
        for y in (EN["y1"] - 6, EN["y0"] + 6):
            o.append(rect(U(y) - 2, V(EN["pieds"]), U(y) + 2, V(0), "upper"))
    o.append(rect(U(EN["y1"]), V(EN["z1"]), U(EN["y0"]), V(EN["pieds"]), "upper"))
    for i, y in enumerate(MO["axes"]):
        o.append(rect(U(y + l / 2), V(MO["z1"]), U(y - l / 2), V(MO["z0"]), "mont"))
        if not mini:
            o.append(text(U(y), V(MO["z1"]) - 4, f"M{i + 1}", "lbls"))
    for t in e.ts:
        o.append(rect(U(t["y1"]), V(t["z"]), U(t["y0"]), V(t["z"] - ET["ep"]), "shelfc"))
        if mini:
            continue
        ym = (MO["axes"][t["b"]] + MO["axes"][t["b"] - 1]) / 2      # milieu de la travée la plus au sud
        o.append(text(U(ym), V(t["z"]) - 3, f'{t["rep"]}, {t["type"]}, {t["z"]}', "lbls"))
        o += chevilles_face(t, U, V)
    if mini:
        x0, x1 = U(EN["y1"]) - 8, U(EN["y0"]) + 8
        return (f'<svg viewBox="{f(x0)} {f(V(H))} {f(x1 - x0)} {f((H - EN["z1"] + 6) * k)}" role="img" '
                f'aria-label="Disposition {escape(e.nom)}">{"".join(o)}</svg>')
    # cotes horizontales : axes (au-dessus des montants), débords (sous les montants)
    ax = [U(y) for y in MO["axes"]]
    zc = V(MO["z1"] + 12)
    o += [cote_h(U(EN["y1"]), ax[-1], zc, cote(EN["y1"] - MO["axes"][-1]))]
    o += [cote_h(b, a, zc, f(PAS)) for a, b in zip(ax, ax[1:])]
    o += [cote_h(ax[0], U(EN["y0"]), zc, cote(MO["axes"][0] - EN["y0"]))]
    ys0, ys1 = min(t["y0"] for t in e.ts), max(t["y1"] for t in e.ts)
    zd = V((MO["z0"] + EN["z1"]) / 2 - 2)
    o += [cote_h(U(EN["y1"]), U(ys1), zd, cote(abs(EN["y1"] - ys1))),
          cote_h(U(ys1), ax[-1], zd, f(ET["debord"])),
          cote_h(ax[0], U(ys0), zd, f(ET["debord"])),
          cote_h(U(ys0), U(EN["y0"]), zd, cote(abs(ys0 - EN["y0"])))]
    # cotes verticales : montants et vides (à gauche), dessus des rangs (plus à gauche) quand les tablettes sont en
    # rangs horizontaux ; sinon, la hauteur de chaque tablette est dans son étiquette
    x1, x2 = -14, -40
    for a, b in ((0, EN["z1"]), (EN["z1"], MO["z0"]), (MO["z0"], MO["z1"]), (MO["z1"], H)):
        o.append(cote_v(V(a), V(b), x1, cote(b - a)))
    zs = [0] + e.niveaux
    if len(e.niveaux) <= 4:
        o += [cote_v(V(a), V(b), x2, cote(b - a)) for a, b in zip(zs, zs[1:])]
    o += [text(-40, V(0) + 14, "sol", "lbls muted"), text(-40, V(H) - 5, f"plafond {cote(H)}", "lbls muted", "start"),
          text(2, V(0) + 14, "sud (passage)", "lbls muted", "start"),
          text(U(0) - 2, V(0) + 14, "nord (coin)", "lbls muted", "end")]
    label = _label(aria, f"Élévation du mur ouest, disposition {escape(e.nom)}")
    return (f'<svg viewBox="-75 {f(V(H) - 16)} {f(U(0) + 110)} {f(H * k + 40)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def mini_svg(e, aria=""):
    """Vignette d'une disposition ; son `aria-label` (« Disposition X ») reste toujours."""
    return _elevation(e, mini=True)


def elevation_svg(e, aria=""):
    return _elevation(e, aria=aria)


def rangs_dessus(e):
    """Tablettes rangées en vues de dessus : du haut vers le bas, une tablette va dans le premier rang où elle ne
    recouvre aucune autre (au moins 4 d'écart)."""
    rangs = []
    for t in sorted(e.ts, key=lambda t: -max(t["zs"])):
        for rg in rangs:
            if all(t["y0"] >= u["y1"] + 4 or t["y1"] <= u["y0"] - 4 for u in rg):
                rg.append(t)
                break
        else:
            rangs.append([t])
    return rangs


def dessus_svg(e, aria=""):
    """Vues de dessus des tablettes, rangées sur quelques bandes, vues depuis la pièce face au mur : mur en haut, sud à
    gauche, nord à droite ; montants dans les entailles, chevilles."""
    k, Y = ECHELLES["dessus"], EN["y1"]
    U = lambda y: (Y - y) * k  # noqa: E731
    rang, l = 60, MO["l"]
    rangs = rangs_dessus(e)
    o = []
    for n_r, rg in enumerate(rangs):
        V = lambda x, n_r=n_r: (n_r * rang + x) * k  # noqa: E731
        o += [rect(U(EN["y1"]), V(-4), U(EN["y0"]), V(0), "mur-h"),
              rect(U(EN["y1"]), V(0), U(EN["y0"]), V(EN["p"]), "upper")]
        chev = []
        for t in rg:
            o.append(rect(U(t["y1"]), V(0), U(t["y0"]), V(ET["x1"]), "shelfc"))
            o.append(text(U((t["y0"] + t["y1"]) / 2), V(ET["x1"]) - 6, f'{t["rep"]}, {t["type"]}, dessus {t["z"]}', "lbls"))
            chev += chevilles_dessus(t, U, V)
        o += [rect(U(y + l / 2), V(0), U(y - l / 2), V(MO["p"]), "mont") for y in MO["axes"]]
        o += chev
    vb = ((len(rangs) - 1) * rang + EN["p"]) * k
    ax = [U(y) for y in MO["axes"]]
    o += [text(a, vb + 9, f"M{i + 1}", "lbls") for i, a in enumerate(ax)]
    o += [cote_h(b, a, vb + 24, f(PAS)) for a, b in zip(ax, ax[1:])]
    o += [cote_h(U(EN["y1"]), ax[-1], vb + 24, cote(EN["y1"] - MO["axes"][-1])),
          cote_h(ax[0], U(EN["y0"]), vb + 24, cote(MO["axes"][0] - EN["y0"])),
          cote_h(U(EN["y1"]), U(EN["y0"]), vb + 44, f'enfilade {cote(EN["y1"] - EN["y0"])}')]
    xr = U(EN["y0"]) + 12
    v0 = ((len(rangs) - 1) * rang) * k
    o += [cote_v(v0, v0 + MO["p"] * k, xr, f(MO["p"])),
          cote_v(v0 + MO["p"] * k, v0 + ET["x1"] * k, xr, f(ET["x1"] - MO["p"])),
          cote_v(v0 + ET["x1"] * k, v0 + EN["p"] * k, xr, f(EN["p"] - ET["x1"])),
          text(U(EN["y1"]) + 4, -4 * k - 4, "mur ouest", "lbls muted", "start"),
          text(U(EN["y0"]) - 4, -4 * k - 4, "sud à gauche, nord à droite (vu depuis la pièce)", "lbls muted", "end")]
    w, h = U(0) + 140, vb + 68 + 4 * k + 14
    label = _label(aria, f"Étagères vues de dessus, disposition {escape(e.nom)}")
    return (f'<svg viewBox="-110 {f(-4 * k - 14)} {f(w)} {f(h)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def iso_dessin(e, aria=""):
    return iso_svg(volumes(e.m), _label(aria, f"Étagères, vue iso, disposition {e.nom}"))


def refente_svg(e, aria=""):
    """Les plans de travail vus de dessus, refendus en bandes, tablettes rangées dans les bandes (échelle × 2,6)."""
    k, gap = 2.6, 34
    o, y = [], 0
    for i, bandes_p in enumerate(e.panneaux):
        o += [rect(0, y, PANNEAU["l"] * k, y + PANNEAU["p"] * k, "mur-h"),
              text(0, y - 6, f"Plan P{i + 1}, {PANNEAU['nom']}", "lbl", "start")]
        for j, bande in enumerate(bandes_p):
            by = y + j * (ET["p"] + KERF) * k
            x = DRESSAGE
            for t in bande:
                o += [rect(x * k, by, (x + t["l"]) * k, by + ET["p"] * k, "shelfc"),
                      text((x + t["l"] / 2) * k, by + ET["p"] * k / 2 + 3, f'{t["rep"]}, {cote(t["l"])}', "lbl")]
                x += t["l"] + KERF
            if PANNEAU["l"] - x > 20:
                o.append(text((x + (PANNEAU["l"] - x) / 2) * k, by + ET["p"] * k / 2 + 3,
                              f'chute {cote(PANNEAU["l"] - x)}', "lbls muted"))
            # chant d'usine (arrondi) : devant de la tablette, côté extérieur du panneau
            yc = by if j == 0 else by + ET["p"] * k
            o.append(f'<line x1="0" y1="{f(yc)}" x2="{f(PANNEAU["l"] * k)}" y2="{f(yc)}" '
                     f'stroke="var(--tri)" stroke-width="1.6"/>')
        o += [cote_v(y, y + ET["p"] * k, -10, f(ET["p"])),
              cote_v(y + (ET["p"] + KERF) * k, y + (2 * ET["p"] + KERF) * k, -10, f(ET["p"])),
              cote_v(y, y + PANNEAU["p"] * k, -30, f(PANNEAU["p"]))]
        y += PANNEAU["p"] * k + gap
    o.append(cote_h(0, PANNEAU["l"] * k, y - gap + 16, f(PANNEAU["l"])))
    label = _label(aria, "Plan de découpe des plans de travail en chêne")
    return (f'<svg style="max-width:820px" viewBox="-45 -18 {f(PANNEAU["l"] * k + 60)} {f(y + 4)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


def barres_svg(e, aria=""):
    """Tasseaux (montants) et ronds (chevilles), échelle × 2,6."""
    k, o, y = 2.6, [], 0
    for i in range(N_TASSEAUX):
        n = min(PAR_TASSEAU, MO["n"] - i * PAR_TASSEAU)
        o += [rect(0, y, TASSEAU["l"] * k, y + TASSEAU["s"][1] * k, "mur-h"),
              text(-6, y + TASSEAU["s"][1] * k / 2 + 3, f"tasseau {i + 1}", "lbls", "end")]
        x = 0
        for _ in range(n):
            o += [rect(x * k, y, (x + L_MONTANT) * k, y + TASSEAU["s"][1] * k, "mont"),
                  f'<text class="lbls" x="{f((x + L_MONTANT / 2) * k)}" y="{f(y + TASSEAU["s"][1] * k / 2 + 3)}" '
                  f'text-anchor="middle" style="fill:#fff">M, {cote(L_MONTANT)}</text>']
            x += L_MONTANT + KERF
        if TASSEAU["l"] - x > 1:
            o.append(text((x + (TASSEAU["l"] - x) / 2) * k, y + TASSEAU["s"][1] * k / 2 + 3,
                          f'chute {cote(TASSEAU["l"] - x)} : gabarit et essai', "lbls"))
        y += TASSEAU["s"][1] * k + 10
    o.append(cote_h(0, TASSEAU["l"] * k, y + 6, f'tasseau {cote(TASSEAU["l"])}'))
    y += 26
    kr = TASSEAU["l"] * k / ROND["l"]          # ronds à la même largeur de dessin que les tasseaux
    for i in range(e.n_ronds):
        o += [rect(0, y, ROND["l"] * kr, y + 6, "acier"),
              text(-6, y + 6, f"rond {i + 1}", "lbls", "end")]
        for j in range(1, e.par_rond):
            xx = j * (ET["cheville"] + KERF_METAL) * kr
            o.append(f'<line x1="{f(xx)}" y1="{f(y - 2)}" x2="{f(xx)}" y2="{f(y + 8)}" stroke="var(--ink)" stroke-width=".8"/>')
        y += 16
    o.append(cote_h(0, (ET["cheville"]) * kr, y + 4, f'C, {cote(ET["cheville"])}'))
    o.append(cote_h(0, ROND["l"] * kr, y + 22, f'rond {f(ROND["l"])} : {e.par_rond} chevilles'))
    label = _label(aria, "Débit des tasseaux et des ronds")
    return (f'<svg style="max-width:820px" viewBox="-60 -6 {f(TASSEAU["l"] * k + 70)} {f(y + 30)}" role="img" '
            f'aria-label="{label}">{"".join(o)}</svg>')


DESSINS: dict[str, Callable] = {
    "mini": mini_svg, "elevation": elevation_svg, "dessus": dessus_svg, "iso": iso_dessin, "refente": refente_svg, "barres": barres_svg, **DESSINS_ACCROCHE}


def legendes(e) -> dict[str, str]:
    """Ce que chaque dessin montre : son texte alternatif."""
    bandes_n = sum(len(p) for p in e.panneaux)
    return {
        "elevation": (
            f"Disposition {e.nom}, le mur ouest vu depuis la pièce (le sud, côté passage, à gauche ; le coin nord à "
            f"droite). L'enfilade est en tireté : les montants ne la touchent pas ({cote(MO['z0'] - EN['z1'])} de vide "
            f"au-dessus d'elle) et ne touchent pas le plafond ({cote(H - MO['z1'])} dessous). {MO['n']} montants M1 à M5 "
            f"du nord au sud, à {PAS} d'axe en axe, centrés sur l'enfilade ; {len(e.ts)} tablettes ({e.kit}), "
            f"{cote(e.metres)} m en tout ; repère, longueur et hauteur du dessus au-dessus de chacune. Chaque tablette "
            f"déborde de {ET['debord']} au-delà de l'axe de ses montants extrêmes ; aux deux bouts du mur, les "
            f"tablettes dépassent de {cote(ET['debord'] - MO['axes'][0] + EN['y0'])} les bouts de l'enfilade "
            f"({cote(MO['axes'][-1] - MO['axes'][0] + 2 * ET['debord'])} sur {cote(EN['y1'] - EN['y0'])}). Les petits "
            "rectangles gris sont les bouts des chevilles, de part et d'autre de chaque montant."),
        "dessus": (
            "Vues de dessus, vues depuis la pièce (le mur ouest en haut, le sud à gauche), les tablettes rangées du "
            "haut vers le bas sur quelques bandes (la hauteur de chacune est dans son étiquette) : la tablette touche "
            f"le mur, les montants noirs {cote(MO['l'])} × {MO['p']} sont dans ses entailles ; chevilles arrière en gris "
            f"plein (sur la tablette), chevilles avant en tireté (dessous). Devant les montants, il reste "
            f"{f(ET['x1'] - MO['p'])} pour les livres. Le tireté du fond est l'enfilade, {EN['p']} de profondeur : les "
            f"tablettes s'arrêtent à {f(ET['x1'])} du mur, {f(EN['p'] - ET['x1'])} en retrait de sa façade."),
        "iso": (
            f"Disposition {e.nom} en vue isométrique, depuis la pièce, côté sud et en hauteur (le mur ouest au fond, "
            f"le sud à gauche ; l'enfilade n'est pas dessinée) : {MO['n']} montants noirs qui traversent les "
            f"{len(e.ts)} tablettes en chêne par leurs entailles, et les bouts des chevilles d'acier de part et "
            "d'autre de chaque montant."),
        "refente": (
            f"Disposition {e.nom} : {len(e.panneaux)} plans de {PANNEAU['l']} × {PANNEAU['p']}, refendus en "
            f"{bandes_n} bandes de {ET['p']} (trait de scie {cote(KERF * 10)} mm, il reste "
            f"{cote(PANNEAU['p'] - 2 * ET['p'] - KERF)} pour dresser) ; les bouts sont d'abord recoupés d'équerre "
            f"({cote(DRESSAGE * 10)} mm). En rouge, le chant arrondi d'usine : il fait le devant de chaque tablette, le "
            "trait de refente va contre le mur. Les longueurs se coupent après la refente, à la scie circulaire sur "
            "rail."),
        "barres": (
            f"{N_TASSEAUX} tasseaux de {cote(TASSEAU['l'])} : {PAR_TASSEAU} montants de {cote(L_MONTANT)} par tasseau ; il "
            f"ne reste que {cote(TASSEAU['l'] - PAR_TASSEAU * L_MONTANT - KERF)} sur les deux premiers, à mesurer en "
            f"magasin (bouts fendus : prendre un tasseau de plus). {e.n_ronds} ronds de 1 m : {e.par_rond} chevilles "
            f"de {cote(ET['cheville'])} par rond (trait de scie à métaux {cote(KERF_METAL * 10)} mm), "
            f"{e.n_ronds * e.par_rond} en tout pour {e.chevilles} utiles."),
        **legendes_accroche(e),
    }


def _vb(svg):
    return [float(v) for v in re.search(r'<svg[^>]*\bviewBox="([^"]*)"', svg).group(1).split()]


def cadre_commun(svgs: Sequence[str]) -> str:
    """ViewBox « x y l h » de l'union des viewBox des dessins donnés."""
    boites = [_vb(s) for s in svgs]
    x0, y0 = min(b[0] for b in boites), min(b[1] for b in boites)
    x1, y1 = max(b[0] + b[2] for b in boites), max(b[1] + b[3] for b in boites)
    return f"{f(x0)} {f(y0)} {f(x1 - x0)} {f(y1 - y0)}"


def recadrer(svg: str, viewbox: str) -> str:
    """Le même dessin, viewBox de tête remplacé."""
    tete = re.match(r"<svg[^>]*>", svg).group(0)
    return re.sub(r'viewBox="[^"]*"', f'viewBox="{viewbox}"', tete, count=1) + svg[len(tete):]


# Repris du CSS de l'ancienne page (3d/salon/plan.py l. 412-470, ET:1102-1104), sur les jetons de commun/site.css ;
# les étiquettes ont leur couleur (hors de la scène, `.scene svg text` ne s'applique pas), les cotes la police du site.
CSS = """.bgwall{fill:var(--line);fill-opacity:.35}
.upper{fill:none;stroke:var(--ink);stroke-width:.8;stroke-dasharray:3 2}
.mont{fill:#26262A;stroke:var(--ink);stroke-width:.4}
.shelfc{fill:var(--wood);stroke:var(--ink);stroke-width:.6}
.floorl{stroke:var(--ink);stroke-width:2}
.ceil{stroke:var(--muted);stroke-width:1;stroke-dasharray:6 4}
.acier{fill:#8E9399;stroke:var(--ink);stroke-width:.4}
.acierh{fill:none;stroke:#5E6369;stroke-width:.8;stroke-dasharray:2 1.5}
.mur-h{fill:var(--line);fill-opacity:.6;stroke:var(--muted);stroke-width:.5}
.trou{fill:var(--paper)}
.rain{fill:none;stroke:var(--ink);stroke-width:.9;stroke-dasharray:4 2}
.fl{stroke:#c2410c;stroke-width:1.6;fill:none}.flh{fill:#c2410c}
.glis .fl{stroke:#4d9a3a}.glis .flh{fill:#4d9a3a}
.fer{fill:#4A4A50;stroke:var(--ink);stroke-width:.4}
.fente{fill:#9A9AA0}.vide{fill:var(--paper)}
.fil{stroke:var(--ink);stroke-width:.4;opacity:.45}
.choix svg .rouge{fill:#c2410c;font-weight:700}
.choix{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:16px;margin:14px 0 6px}
.choix figure{margin:0;padding:8px;border:1px solid var(--line);border-radius:6px;background:var(--panel)}
.choix svg{display:block;width:100%;height:auto}
.choix figcaption{font-size:14px;color:var(--muted);margin-top:4px}
.choix svg text{font-size:12px}
.dim{stroke:var(--muted);stroke-width:.6;fill:none}
.dimt{fill:var(--muted);font-family:var(--ui);font-weight:600;font-variant-numeric:tabular-nums;font-size:8px}
.lbl{fill:var(--ink);font-size:7.5px}
.lbls{fill:var(--ink);font-size:6.5px}
.muted{fill:var(--muted)}
.dispos{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px;margin:14px 0}
.dispo{display:flex;flex-direction:column;gap:4px;padding:10px;border:1px solid var(--line);border-radius:12px;background:var(--panel);color:var(--ink);text-decoration:none}
.dispo[aria-current="page"]{border-color:var(--ink);box-shadow:0 0 0 1px var(--ink)}
.dispo svg{display:block;width:100%;height:auto}
.dispo span{font-size:13px;color:var(--muted)}
"""

# ================================================================== ⑥ les vues
REPERES = (("elevation", "Élévation"), ("iso", "Vue iso"), ("dessus", "Vues de dessus"), ("profil", "Profil"),
           ("travee", "Travée de face"), ("detail", "Détail d'une entaille"))
RECADRES = ("iso", "dessus")          # les seuls dont le cadre change d'une disposition à l'autre


@functools.cache
def cadres() -> dict[str, str]:
    """ViewBox commun aux quatre dispositions des dessins `iso` et `dessus`, à l'échelle de l'ancienne page."""
    return {k: cadre_commun([DESSINS[k](etat(c)) for c in CLES]) for k in RECADRES}


def _scene(e, k):
    svg = DESSINS[k](e, aria=legendes(e)[k])
    if k in RECADRES:
        svg = recadrer(svg, cadres()[k])
    if k in ECHELLES:
        svg = en_cm(svg, ECHELLES[k])
    return svg


def plans(e) -> dict[str, Vue]:
    dessins = [DessinMeuble(k, nom, _scene(e, k), mesure=k not in ("iso", "detail"), iso=k == "iso")
               for k, nom in REPERES]
    return vues_plans(dessins, titre=f"Disposition {e.nom}", formule=e.kit, liens=("decoupe", "montage"), legende=A_REVOIR)


COLONNES_DEBIT = (Colonne("Repère", "repere"), Colonne("Pièce"), Colonne("Nb", "nombre"),
                  Colonne("Dimensions", "cote"), Colonne("Matière", "detail"), Colonne("Tirée de", "note"))


def decoupe(e) -> str:
    lignes = [(p["rep"], p["nom"], p["n"], p["dims"], p["matiere"], p["de"]) for p in lignes_debit(e)]
    leg = legendes(e)
    sous_titre = f"Disposition {e.nom} : {len(lignes)} repères, {sum(p[2] for p in lignes)} pièces à débiter."
    figures = [("Tablettes : refente des plans de chêne", "refente"), ("Montants et chevilles", "barres"),
               ("Perçage d'un montant", "percage"), ("Entaille d'une tablette", "entaille")]
    return (A_REVOIR + tableau_debit(COLONNES_DEBIT, lignes, titre="Débit et découpe", sous_titre=sous_titre)
            + calepinage([Calepin(t, DESSINS[k](e, aria=leg[k])) for t, k in figures], titre="Découpe et perçage"))


def libre_txt(t):
    vals = sorted({round(v) for v, plafond in t["libres"] if not plafond})
    plaf = any(plafond for _, plafond in t["libres"])
    s = " et ".join(f"{v}" for v in vals)
    return (s + (" ; " if s else "") + "plafond") if plaf else s


def composition(e) -> str:
    """Composition de la disposition (ET:835-845) : une ligne par tablette."""
    lignes = "".join(
        f'<tr><td>{t["rep"]}</td><td>{t["type"]}</td><td>{t["z"]}</td>'
        f'<td>M{t["a"] + 1} → M{t["b"] + 1}</td><td class="num">{cote(t["l"])}</td><td class="num">{t["n"]}</td>'
        f'<td class="num">{libre_txt(t)}</td></tr>' for t in e.ts)
    return ('<h2>Composition</h2><div class="defile"><table><thead><tr><th>Repère</th><th>Longueur</th><th>Dessus</th>'
            '<th>Montants</th><th class="num">Débit</th><th class="num">Entailles</th>'
            f'<th class="num">Libre au-dessus</th></tr></thead><tbody>{lignes}</tbody></table></div>')


def montage(e) -> str:
    return A_REVOIR + composition(e) + etapes(etapes_montage(), titre="Outils et montage", outils=OUTILS)


def _source(a):
    court = nom_magasin(a)
    return f'<a href="{escape(a["url"])}">{escape(court)}</a>' if a["url"] else escape(court)


def sections_achats(e) -> list[SectionAchats]:
    """Une section par magasin, dans l'ordre d'apparition des achats ; poste, prix unitaire, source et statut dans la
    note de chaque ligne, avec la note d'origine."""
    ordre = list(dict.fromkeys(a["magasin"] for a in e.achats))
    sections = []
    for m in ordre:
        lignes = []
        for a in (a for a in e.achats if a["magasin"] == m):
            note = f"{escape(a['poste'])}, {euros(a['pu'])} l'unité, {_source(a)}, prix {a['statut']}"
            if a.get("note"):
                note += f" ; {escape(a['note'])}"
            lignes.append(Achat(a["article"], a["ref"], a["qte"], a["pu"], note))
        sections.append(SectionAchats(MAGASINS[m]["nom"], lignes))
    return sections


NOTE_ACHATS = (f"Prix relevés : lus sur la fiche du produit par une recherche web le {DATE} (sauf la cheville nylon, "
               "relevée le 26/10/2026 pour le meuble SDB) ; un écart existe parfois entre la fiche et la liste du rayon "
               "(laque : 27,70 € et 25,90 €). Prix estimés : ordre de grandeur du rayon, sans fiche. À prévoir si "
               "l'atelier ne les a pas : mèche à bois Ø 10 à pointe de centrage, mèche Forstner Ø 15, lame de scie à "
               "métaux (non comptées).")


def _apres_titre(html: str, ajout: str) -> str:
    """`ajout` juste après le premier `</h2>` de `html` ; pas de titre : erreur."""
    if "</h2>" not in html:
        raise ValueError("salon/etageres, achats : pas de </h2> après lequel placer l'introduction")
    return html.replace("</h2>", "</h2>" + ajout, 1)


def achats_vue(e) -> str:
    mg = MAGASINS["weldom"]
    intro = (f'<p>D\'abord chez <b><a href="{mg["url"]}">{mg["nom"]}</a></b> ({mg["adresse"]}) ; il n\'a pas de plan '
             "de chêne de 2,6 : les tablettes viennent de <b>Castorama</b> (Leroy Merlin n'a pas de chêne dans ce "
             f"format en ligne). Prix TTC lus en ligne le {DATE}, stock non vérifié : tout est à confirmer en magasin.</p>")
    n_rel = sum(1 for a in e.achats if a["statut"] == "relevé")
    total = (f"<p><b>Total : {prix(e.total)}</b>, dont {prix(e.releve)} de prix relevés ({n_rel} lignes) et "
             f"{prix(e.estime)} estimés. Sans livraison ni outillage.</p>")
    if not e.complet:
        total += "<p><b>Total incomplet</b> : une pièce ne tient pas dans ce qu'on achète (onglet Contrôles).</p>"
    transport = ("<p>Les plans de 250 font ≈ 31 kg chacun : il faut un véhicule assez long, ou la livraison Castorama "
                 "(non comptée). Seuls les plans de chêne et les ronds d'acier changent d'une disposition à "
                 "l'autre.</p>")
    corps = achats(sections_achats(e), titre="Achats et prix", arrondi=False)
    corps = _apres_titre(corps, A_REVOIR + intro + f'<p class="sous-titre">Disposition {escape(e.nom)}</p>')
    return corps + total + transport + note_source(NOTE_ACHATS)


def _avertie(vue, champ):
    """La même vue, l'avertissement de l'accroche après le premier paragraphe de sa fiche ou de sa scène."""
    x = vue.elements[0]
    texte = getattr(x, champ)
    if "</p>" not in texte:
        raise ValueError(f"salon/etageres, {vue.id} : pas de </p> après lequel placer l'avertissement")
    return replace(vue, elements=[replace(x, **{champ: texte.replace("</p>", "</p>" + A_REVOIR, 1)}), *vue.elements[1:]])


def vues(variante: str) -> dict[str, Vue]:
    if variante not in CLES:
        raise ValueError(f"salon/etageres : variante « {variante} » inconnue ; connues : {', '.join(CLES)}")
    e = etat(variante)
    return {
        **plans(e),
        "3d": _avertie(vue_3d(e.m, f"Étagères, disposition {e.nom}", prix(e.total) + ("" if e.complet else " (total incomplet)")), "fiche"),
        "decoupe": vue_lecture("decoupe", decoupe(e)),
        "montage": vue_lecture("montage", montage(e)),
        "achats": vue_lecture("achats", achats_vue(e)),
        "controles": _avertie(vue_controles(e.m, alertes(e)), "scene"),
        "explication": vue_lecture("explication", explication(e)),
    }


# ================================================================== ⑦ l'explication
SALON = "../amenagement/"


def _tableau(entete, lignes):
    return f'<div class="defile"><table><thead><tr>{entete}</tr></thead><tbody>{lignes}</tbody></table></div>'


def _liste(points):
    """Liste du site (`ul.liste`) : chaque point dans un `<span>`, une seule colonne."""
    return '<ul class="liste">' + "".join(f"<li><span>{p}</span></li>" for p in points) + "</ul>"


def _adresse(cle):
    return "./#explication" if cle == CLES[0] else f"{cle}.html#explication"


def _tete(e):
    chapo = ("<b>Étagères sur montants percés</b> : "
             f'{MO["n"]} montants peints en noir, vissés au mur ouest au-dessus de l\'enfilade sans toucher '
             f'ni elle ni le plafond, et {len(e.ts)} tablettes en chêne massif entaillées autour d\'eux, pincées par des '
             f'chevilles d\'acier : disposition <b>{escape(e.nom)}</b>, {cote(e.metres)} m de rayonnage, {e.n_tailles} '
             f'longueur{"s" if e.n_tailles > 1 else ""} de tablette, pour ≈ {e.total:.0f} € de matériaux.')
    return tete(chapo, liens=(("#plans", "Plans détaillés"), ("#achats", "Liste d'achats"), (SALON, "Le salon")))


def _chiffres(e):
    return chiffres(((e.kit, "longueurs des tablettes (cm)"), (f"{len(lignes_debit(e))} repères", "pièces à débiter"),
                     (f"{len(etapes_montage())} étapes", "de la cloison sondée au montage"),
                     (total_achats(sections_achats(e), arrondi=False), "matériaux TTC, sans livraison ni outillage")))


def _dispositions(e):
    toutes = [etat(c) for c in CLES]
    d0 = toutes[0]
    k2 = next(d for d in toutes if d.cle == "rangs")
    vignettes = "".join(
        f'<a class="dispo" href="{_adresse(d.cle)}"{" aria-current=\"page\"" if d.cle == e.cle else ""}>'
        f'<b>{escape(d.nom)}</b><span>{escape(d.kit)}</span>{DESSINS["mini"](d)}<span>{escape(d.idee)}</span></a>'
        for d in toutes)
    lignes = "".join(
        f'<tr><td><b>{escape(d.nom)}</b></td><td>{len(d.ts)} : {escape(d.kit)}</td><td class="num">{d.n_tailles}</td>'
        f'<td class="num">{cote(d.metres)}</td><td>{len(d.niveaux)} ({d.niveaux[0]} → {d.niveaux[-1]})</td>'
        f'<td class="num">{round(d.libre_min)} → {round(d.libre_max)}</td><td class="num">{d.chevilles}</td>'
        f'<td class="num">{len(d.panneaux)}</td><td class="num">{prix(d.total)}</td></tr>' for d in toutes)
    entete = ('<th>Disposition</th><th>Tablettes</th><th class="num">Tailles</th><th class="num">Mètres</th>'
              '<th>Hauteurs de dessus</th><th class="num">Libre entre tablettes</th><th class="num">Chevilles</th>'
              '<th class="num">Plans</th><th class="num">Total</th>')
    regles = [
        f"<b>Dessus</b> de {NIVEAUX[0]} (la lampe posée sur l'enfilade passe dessous) à {NIVEAUX[1]} (la cheville "
        f"arrière reste sous le haut du montant), de {MO['pas_trous']} en {MO['pas_trous']}.",
        f"<b>Deux tablettes sur la même travée</b> : 25 au moins d'un dessus à l'autre, soit ≈ {cote(25 - ET['ep'])} de "
        "libre (poches, objets) ; 30 pour les livres courants, 40 pour les grands formats et les vinyles "
        f"({cote(31.5 + 0.5)} de haut).",
        "<b>Deux tablettes qui se partagent un montant</b> sans partager de travée (leurs débords l'un au-dessus de "
        "l'autre) : 15 au moins.",
        f"<b>Au même niveau</b> : une travée vide entre les deux ({cote(PAS - 2 * ET['debord'])} entre les bouts).",
    ]
    return (
        "<h2>Dispositions</h2>"
        f'<p>Les {MO["n"]} montants et leurs trous ne changent pas : percés de {NIVEAUX[0]} à {NIVEAUX[1]} de '
        f'{MO["pas_trous"]} en {MO["pas_trous"]}, ils portent toutes les dispositions ci-dessous. Seules les tablettes '
        "changent, en nombre, en longueur et en hauteur. Choisir une disposition change toute la page : élévation, "
        "vues de dessus, vue iso, composition, débit, achats et prix.</p>"
        f'<div class="dispos">{vignettes}</div>'
        + _tableau(entete, lignes)
        + "<h3>Deux longueurs seulement</h3>"
        f'<p>Hors disposition actuelle, toutes les tablettes font une travée (<b>79</b> : {ET["debord"]} + {PAS} + '
        f'{ET["debord"]}) ou deux (<b>134</b>) ; les longues de 189 et 244 sont divisées. Une bande refendue de '
        f'{cote(BANDE)} donne exactement une 134 et une 79 ({cote(BANDE - 134 - 79 - 2 * KERF)} de chute) ou trois 79 '
        f'({cote(BANDE - 3 * 79 - 3 * KERF)} de chute) : avec les deux mêmes plans de chêne qu\'aujourd\'hui, on tire '
        f'{k2.kit} (Rangs, Décalée) ou 2 × 134 + 8 × 79 (Escalier). Une troisième longueur (189) ne se marie avec '
        f'aucune autre dans 250 : elle laisserait {cote(BANDE - 189 - KERF)} de chute par bande. Les tablettes de même '
        "longueur sont <b>interchangeables</b> : Rangs et Décalée se recomposent l'une en l'autre sans rien racheter, "
        "en déplaçant les chevilles.</p>"
        f"<p>Diviser coûte des entailles et des chevilles en plus ({k2.chevilles} au lieu de {d0.chevilles}, un rond "
        f"d'acier de plus), et une tablette divisée laisse une travée vide à son niveau, entre ses deux morceaux (deux "
        f"bouts de {ET['debord']} ne peuvent pas se partager un montant au même niveau) : c'est ce vide, qui change de "
        "place d'un rang à l'autre, qui fait le dessin.</p>"
        "<h3>Règles de composition</h3>"
        + _liste(regles)
        + note_source(
            "Libre entre tablettes : du dessus d'une tablette au dessous de celle qui la couvre, sur une même travée ; "
            f"au-dessus de la plus haute, il reste au moins {cote(H - NIVEAUX[1])} jusqu'au plafond. Le plan du salon "
            "garde la disposition actuelle tant qu'aucune n'est choisie ; les rendus 3D ne montrent qu'elle."))


def _rendus(e):
    if e.cle == CLES[0]:
        return (rendus_meuble(RENDUS_SITE, e.cle, RENDUS, titre="Rendus 3D")
                + note_source("Disposition actuelle seulement ; les autres dispositions se rendent sur demande."))
    return ("<h2>Rendus 3D</h2>"
            + note_source(f'Rendus de la disposition Actuelle seulement (<a href="{_adresse(CLES[0])}">les '
                          "voir</a>) ; les autres dispositions se rendent sur demande."))


# matériaux : (pièce, retenu, pourquoi, alternatives)
MATERIAUX = [
    ("Montants",
     "Sapin du Nord raboté 44 × 69 (Weldom), peint en noir mat. Le modèle vu par le client est en pin massif : peint, "
     "un sapin raboté donne le même aspect ; la densité est proche (≈ 450 kg/m³).",
     "Choisir en magasin des tasseaux droits, sans gros nœud au droit des trous ni fente en bout : la laque cache le "
     "bois, pas les défauts de forme.",
     "Pin massif 45 × 70 chez un négociant (même résultat, plus cher) ; hêtre ou chêne (plus durs : les trous des "
     "chevilles s'ovalisent moins, mais pas en 45 × 70 au Weldom) ; 47 × 47 ou 44 × 95 à 22,90 € chez Leroy Merlin "
     "(section différente : il faudrait refendre). Pas de MDF ni d'aggloméré : les trous s'écrasent."),
    ("Tablettes",
     "Chêne massif lamellé-collé abouté, plan de travail 250 × 65 × 2,6 (Castorama, 99 €), refendu en deux bandes de "
     f"{ETAGERES['p']} : chaque bande garde un chant arrondi d'usine, qui fait le devant de la tablette.",
     "Le lamellé-collé ne se voile pas comme une planche massive d'une pièce, et 2,6 tient 55 de portée chargée de "
     "livres sans fléchir visiblement.",
     "Weldom chêne massif 300 × 65 × 3,8 à 235 € (deux fois le prix, et 3,8 change tout le perçage) ; tablettes "
     "Weldom chêne lamellé-collé 200 × 60 × 18 à 66,90 € (deux bandes de 29,8 seulement, 18 plus fin que le modèle, "
     "et trop courtes pour 244 et 189 dans la disposition actuelle) ; Castorama GoodHome Kava 300 × 62 × 2,6 à "
     "199,90 € (62 ne donne qu'une bande de 32) ; hévéa 250 × 65 × 2,6 à 129 € chez Leroy Merlin (pas du chêne)."),
    MATERIAU_ACCROCHE,
    ("Peinture",
     "Laque glycéro noir mat Valénite (Weldom) : film dur, tient aux frottements des tablettes et des chevilles.",
     "Deux couches sur les montants, poncés au 180 entre les deux ; sur les chevilles, après l'apprêt antirouille.",
     "Acrylique mat « Crème de couleur » (même rayon : tire vers l'ardoise selon un avis) ; teinte noire et huile "
     "(le bois se voit sous le noir)."),
    ("Huile",
     "Huile pour plan de travail V33 Resist'Activ incolore mat (Weldom) : aspect bois brut, résiste aux taches.",
     "Trois couches sur toutes les faces et tous les chants, entailles comprises : une face nue reprend l'humidité et "
     "la tablette tuile.",
     "Huile dure d'une autre marque (même usage) ; vernis mat (plus résistant, aspect plus plastique) ; cire (fragile, "
     "à refaire)."),
]


def _materiaux():
    lignes = [(p, f"{escape(r)}<br><small>{escape(w)}</small><br><small>Autres possibilités : {escape(a)}</small>")
              for p, r, w, a in MATERIAUX]
    return materiaux(lignes) + note_source(
        f"Le modèle est dessiné avec des montants de {cote(MO['l'])} × {MO['p']} et des tablettes de {cote(ET['ep'])} ; "
        f"les bruts retenus font {cote(TASSEAU['s'][0])} × {cote(TASSEAU['s'][1])} et {cote(PANNEAU['ep'])}. L'écart ne "
        "change ni l'aspect ni les charges, mais le perçage se règle sur les pièces réelles (voir le montage).")


def _a_verifier(e):
    return a_verifier([
        "<b>Accroche</b> à revoir : la solution est à choisir avant tout perçage et tout achat pour elle.",
        f"<b>Disposition</b> à choisir parmi les {len(CLES)} ; le plan du salon et les rendus montrent "
        "l'actuelle.",
        f"<b>Composition {escape(e.nom)}</b> : {len(e.ts)} tablettes ({escape(e.kit)}), {cote(e.metres)} m, dessus à "
        f"{', '.join(str(z) for z in e.niveaux)}.",
        f"<b>Rainures</b> : profondeur ({cote(RA['prof'] * 10)} mm à plat, {cote(PR['prof'] * 10)} pour un présentoir) et "
        "décalage des trous à essayer sur une chute avec le gabarit avant de rainurer les tablettes : la tablette doit "
        "se pincer sans jeu.",
        f"<b>Pas des montants</b> : {PAS} si la cloison est pleine (carreau de plâtre, brique) ; 60 si c'est une "
        "plaque sur ossature, pour visser dans les rails.",
        "<b>Nature de la cloison ouest</b> : à relever (sondage, étape 1 du montage) ; elle décide des chevilles.",
        f"<b>Sections réelles</b> : tasseaux Weldom {cote(TASSEAU['s'][0])} × {cote(TASSEAU['s'][1])} et plan Castorama de "
        f"{cote(PANNEAU['ep'])}, contre {cote(MO['l'])} × {MO['p']} et {cote(ET['ep'])} dans le modèle ; longueur réelle des "
        f"tasseaux (deux montants de {cote(L_MONTANT)} dans {cote(TASSEAU['l'])}).",
        "<b>Stock et prix</b> en magasin (Weldom d'abord), transport des plans de 250.",
    ])


REMARQUE = ("Repère : origine au coin nord-ouest du salon, y vers le sud, z depuis le sol, cotes en cm. Dimensions : "
            "meubles/etageres.py (DISPOSITIONS). Le reste du salon : "
            f'<a href="{SALON}">plan du salon</a>.')


def explication(e) -> str:
    return (le_choix(e) + "<h2>Le meuble aujourd'hui</h2>" + _tete(e) + _chiffres(e) + _dispositions(e) + _mecanisme() + _presentoir(e) + _rendus(e) + _materiaux()
            + _tenue(e) + _a_verifier(e) + note_source(REMARQUE))


# ================================================================== ⑧ rendus, changements, document
# Caméras du document, dans le repère du salon ; fichiers rendus/actuelle-<id>.jpg. Disposition actuelle
# seulement (les autres se rendent sur demande).
# coupes : objets Blender cachés à la caméra ; l'ancien rendu des meubles cachait le plafond à toutes les vues
SANS_PLAFOND = r"^plafond__"
CAMERAS = (
    Camera("iso", "Mur ouest en trois quarts", (15 + 520, 129 + 330, 165 + 260), (15, 129, 160), ortho=3.3,
           reglages=dict(coupes=SANS_PLAFOND)),
    Camera("detail", "Détail d'une entaille", (62, 292, 131), (4, 236, 120.5), focale=50,
           reglages=dict(coupes=SANS_PLAFOND)),   # montant M5, tablette T1
)


def volumes_rendu():
    """Ce qui entre dans l'empreinte des rendus : les volumes et eux seuls. Un prix ou un texte changé ne périme rien."""
    return [[p.nom, p.x0, p.x1, p.y0, p.y1, p.z0, p.z1, MATIERES[p.matiere][1], p.groupe, p.forme] for p in pieces_3d()]


# Empreinte des rendus (commun/rendu_cache.py) : la pièce, les deux meubles de la scène (l'enfilade est dessous), puis le script
# de rendu. Une variante par disposition, comme le document ; seule Actuelle se rend : rendus/actuelle-<caméra>.jpg.
_DONNEES = ("pieces.salon.piece", "meubles.enfilade", "meubles.etageres", "pieces.salon.amenagement.document")   # sol et plinthes
CACHE_RENDU = CacheRendu(variantes={cle: _DONNEES for cle in CLES}, rendues=CLES[:1],
                         code=("pieces/salon/rendu_meubles.py", "pieces/salon/amenagement/rendu.py", "3d/rendu.py"),
                         cameras="meubles.etageres", script="pieces/salon/rendu_meubles.py", sortie=("SALON_SORTIE", "3d/sortie"),
                         apercu="SALON_APERCU", png="salon-meuble-etageres-{camera}.png", argument="etageres-{camera}")
# (caméra, texte de la page) : section Rendus 3D de salon-etageres.html
RENDUS = [
    ("iso", "Le mur ouest en trois quarts depuis la pièce : les étagères au-dessus de l'enfilade."),
    ("detail", "Gros plan d'une entaille : le montant traverse la tablette, une cheville dessous devant, une dessus "
               "derrière."),
]

# Textes tels que la page les affiche (valeurs calculées comprises, figées à leur version), du plus récent au plus
# ancien.
CHANGEMENTS = [
    ("V1.12", "22/12/2026",
     "Rendus 3D refaits avec les douze pieds de l'enfilade. Les étagères ne changent pas ; l'accroche dessinée reste à revoir."),
    ("V1.11", "22/12/2026",
     "Explication : nouveau chapitre de tête, « Accroche : le choix à faire ». Le problème en un dessin, trois solutions dessinées de "
     "profil et de face (cornières noires, crémaillère et consoles, système du commerce) avec ce qu'elles portent, leur difficulté et leur "
     "prix, un conseil, et ce qu'il faut savoir avant. Lien depuis tous les avertissements, 3D et Contrôles compris. Meuble, achats et "
     "dispositions inchangés."),
    ("V1.10", "22/12/2026",
     "Onglets 3D (chaque pièce nommée et mesurée, vue éclatée) et Contrôles (bruts achetés, place autour du meuble, flèche des "
     "tablettes, tenue) dans les quatre dispositions. L'accroche est à revoir : la tablette plie en travers du fil du chêne, et "
     "deux vis recoupent des trous ; les charges annoncées jusqu'ici (65 %, 55 kg, 100 kg) étaient fausses et sont retirées. "
     "Dessin, cotes, débit, achats et prix inchangés. Les étagères sont décrites une seule fois, dans meubles/etageres.py."),
    ("V1.9", "17/11/2026", "Plans séparés en deux onglets : Plans (dessins cotés, avec Mesurer) et Iso (vues axonométriques)."),
    ("V1.8", "30/10/2026",
     "Rainure à la défonceuse sous toutes les tablettes, comme au présentoir : 11 × 5 mm au droit de la cheville "
     "avant, sur 9 centrés sur chaque entaille ; la tablette ne peut plus avancer et la cheville avant ne peut plus "
     "glisser en long. Colonne avant des trous remontée de 5 mm (décalage 3,2 au lieu de 3,7) ; profil, vue de face, "
     "entaille, vue iso et plan de perçage redessinés ; Tenue : flexion de la tablette amincie (65 %, calcul "
     "prudent) ; présentoir sur les mêmes trous, rainure de 13,7 mm. Prix inchangés ; rendus 3D non refaits."),
    ("V1.7", "30/10/2026",
     "Présentoir : la butée vissée est remplacée par une rainure à la défonceuse sous la tablette (11 × 13,7 mm, axe "
     "à 4,9 du chant arrière), où la cheville avant est prise ; plus de feuillure sur le dessus. Pose et retrait à la "
     "main, devant levé à l'horizontale. Prix et dispositions inchangés."),
    ("V1.6", "30/10/2026",
     "Tablettes penchées le long du mur retirées (page, pièces, vue iso). La section devient Présentoir : ce qui "
     "l'empêche de glisser vers la pièce, chiffré (coincement entre les deux chevilles, frottement minimal 0 au milieu "
     "pour 0,2 à 0,6 acier sur bois), et une butée en chêne vissée sous la tablette, contre la cheville avant, qui la "
     "bloque même vide ou soulevée. Prix et dispositions inchangés."),
    ("V1.5", "30/10/2026",
     "Dispositions Niche et Inclinées retirées : restent Actuelle, Rangs, Décalée, Escalier. Tablettes inclinées "
     "redessinées : vue de face entre deux montants avec les livres, vue iso du bout bas coupé dans la feuillure, "
     "présentoir en profil avec ce qui le retient (la tablette pincée entre la cheville avant, dessous, et la cheville "
     "arrière, dessus). Section Tenue : recherche sur l'Eurocode 5, l'EN 338 et les fiches fischer ; tableau de ce qui "
     "peut céder (acier, montant, appui du chêne, le plus chargé à 57 %), effort accidentel au bord, glissement des "
     "chevilles, pinces des trous sous le minimum de la norme, fixation au mur selon la cloison ; correction de V1.4 "
     "(montant chargé dans le sens du fil). Prix inchangés."),
    ("V1.4", "30/10/2026",
     "Section Dispositions : cinq nouvelles dispositions à côté de l'actuelle (Rangs, Décalée, Escalier, Niche, "
     "Inclinées), avec des hauteurs de dessus variées, sur les mêmes montants percés de 122 à 222 ; les longues "
     "tablettes divisées pour n'avoir que deux longueurs (134 et 79), tirées des deux mêmes plans de chêne ; bouton "
     "Disposition dans la barre du haut, qui fait passer toute la page (élévation, vues de dessus, vue iso, "
     "composition avec la hauteur libre au-dessus de chaque tablette, débit, charges, achats). Section Tablettes "
     "inclinées : penchées le long du mur d'un pas de trous (5,2°, feuillure de ≈ 0,7, pièces dédiées, charges "
     "légères) et présentoir penché vers la pièce. Disposition actuelle et plan du salon inchangés ; rendus 3D de "
     "l'actuelle seulement."),
    ("V1.3", "29/10/2026",
     "Chevilles dessinées rondes (acier rond Ø 10) dans la vue iso et les rendus, au lieu de petites boîtes carrées."),
    ("V1.2", "29/10/2026",
     "Tablettes d'une seule pièce dans la vue iso et les rendus : plus de trait de joint entre la bande avant et les "
     "morceaux entre les entailles (artefact du découpage en boîtes) ; arêtes des tablettes arrondies (5 mm) dans les "
     "rendus. Géométrie et prix inchangés."),
    ("V1.1", "29/10/2026",
     "Vue iso du meuble et détail agrandi d'une entaille (montant, tablette entaillée, chevilles) ; section Rendus 3D "
     "(mur ouest en trois quarts, gros plan d'une entaille), images à produire. Géométrie et prix inchangés."),
    ("V1.0", "29/10/2026",
     "Première version de la page, d'après l'étude du salon V4.23 : élévation du mur, vues de dessus, profil et "
     "travée ; matériaux et alternatives ; liste des pièces, refente des plans de chêne, débit des tasseaux et des "
     "ronds, plan de perçage d'un montant, entaille ; charges et fixation ; achats chiffrés (393,28 €, dont 28,00 € "
     "estimés) ; outils et montage ; points à valider."),
]


# Une variante par disposition. Construit à la première lecture : les vues lisent le plan du salon, qui importe ce module.
def _document():
    from commun.modele import Changement, Document, Variante
    variantes = tuple(Variante(d["cle"], d["nom"], VERSION, tuple(Changement(*c) for c in CHANGEMENTS) if i == 0 else ())
                      for i, d in enumerate(DISPOSITIONS))
    return Document("salon", "etageres", "Étagères", "construction", variantes, vues, css=CSS)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
