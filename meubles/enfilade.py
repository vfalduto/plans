"""L'enfilade du mur ouest du salon : tout ce qui est propre au meuble est ici, une seule fois.

Dans l'ordre : ① le meuble et ses cotes, avec leur origine ; ② ses planches, avec leurs formules ; ③ panneaux,
quincaillerie et prix ; ④ les compositions étudiées ; ⑤ le montage ; ⑥ les annotations des dessins ; ⑦ les
comparaisons et l'explication ; ⑧ les rendus, les changements et le document du site.

Changer une cote ici met à jour les plans, la 3D, le débit, le plan de découpe, les achats, le poids, les contrôles, le
plan du salon et les volumes des rendus. Les calculs sont dans commun/meuble*.py ; guide : docs/meubles.md.

Cotes en cm. Repère du meuble : x depuis le mur ouest, y vers le sud depuis le bout nord du meuble, z depuis le sol.
"""
import functools
import math
from collections import Counter
from html import escape
from pathlib import Path

from commun.blocs import Achat, SectionAchats, a_verifier, achats, chiffres, euros, figure_rendu, note_source, rendu, tete, vue_lecture
from commun.blocs_construction import DessinMeuble, Etape, etapes, rendus_meuble, vues_plans
from commun.dessin import f, rect, text
from commun.meuble import (Charge, Cotes, Meuble, Planche, Porte, Tiroir, bas, chiffrage, cote, debit, hors_tout, poids,
                           prix, volumes)
from commun.meuble_controles import (NIVEAUX, Alerte, Obstacle, Vis, angle_libre, arret, charges_pieds, controler, vis,
                                      vis_cachees)
from commun.meuble_dessins import (CSS as CSS_DESSINS, FLECHE, boite, cote_h, cote_v, cote_v_mince, en_cm, iso_svg,
                                   projeter, svg)
from commun.meuble_pages import (lettre, lien, plans_de_decoupe, sections_achats, tableau, vue_3d, vue_controles)
from commun.modele import Camera, Vue
from commun.rendu_cache import CacheRendu
from pieces.salon.piece import ENVELOPPE, PASSAGE, Bloc

VERSION, DATE = "V1.11", "22/12/2026"
RELEVE = "29/10/2026"   # date de la recherche de prix (en ligne, sans visite en magasin)
RELEVE_2 = "22/12/2026"   # pieds, charnières, embases, poussoirs, coulisses
NATURE = "fabriqué"
ETAT = "à construire, composition C retenue"
RENDUS_SITE = Path(__file__).resolve().parents[1] / "site" / "salon" / "enfilade" / "rendus"

# ================================================================== ① le meuble et ses cotes
# Position validée par le propriétaire : mur ouest, entre le coin nord et le cadre du passage. Trois caissons de 80
# centrés sur le mur (V4.25 du salon), 60 de profond au lieu de 45 (V4.26).
PIED_NOIR = "https://www.panobois.fr/produit/pied-de-meuble-carre-aluminium/"
KA4532 = "https://www.fobi.fr/coulisses-a-billes-ka-4532-push-to-open-p28592"
INTERMAT = "https://www.bricozor.com/charnieres-invisibles-push-to-open-110deg-intermat-9973-hettich.963.html"
EMBASE = "https://www.bricozor.com/embases-montant-central-vis-premontees-hettich.html"
POUSSOIR = "https://www.bricozor.com/butee-p2o-pour-portes-sans-poignee-modele-aimant-xl-lineaire-hettich.html"
LM_HDF = "https://www.leroymerlin.fr/produits/panneau-fibres-dures-ep-3-2-mm-decoupe-sur-mesure-70826840.html"

COTES = Cotes()   # COTES(nom, valeur, origine : mesurée, fiche, supposée ou choisie, détail) note la cote et rend sa valeur
NICHE = COTES("Place sur le mur ouest", PASSAGE["y0"] - PASSAGE["cadre"], "mesurée",
              "du mur nord au cadre du passage, relevé du propriétaire", critique=True)
CAISSON = COTES("Largeur d'un caisson", 80, "choisie", "trois caissons égaux")
P = COTES("Profondeur", 60, "choisie", "façades comprises ; l'allée devant garde 60")
Z1 = COTES("Hauteur", 80, "choisie", "dessus compris")
ZP = COTES("Pieds", 15, "fiche", "aluminium noir, vérin de 0 à 1,5 en plus", url=PIED_NOIR)
PIED = COTES("Côté d'un pied", 3.5, "fiche", url=PIED_NOIR)
PIED_MATIERE = "noir"                    # lue aussi par le rendu du salon
PIED_KG = 100                            # charge admise par pied, même fiche
PLATINE = (9, 5)                         # platine du pied : en profondeur, le long du mur
EP = COTES("Épaisseur du chêne", 1.8, "fiche", "tablette Weldom, référence 82025610", critique=True)
FAC = 1.8                                # façades : le même chêne de 18
# Pour ouvrir par pression, la façade doit pouvoir s'enfoncer : 4 mm demandés par les coulisses, 1,4 mm par le poussoir des
# portes. Rien ne se colle dans ce jeu.
RECUL = COTES("Jeu derrière les façades", 0.4, "fiche", "demandé par les coulisses à pression", critique=True, url=KA4532)
TAMPON = COTES("Tampons de la butée", 0.2, "supposée", "silicone de 2 mm, à choisir en rayon")
DOS = COTES("Épaisseur du dos", 0.32, "fiche", "fibres dures, vissées en applique", url=LM_HDF)
JEU = COTES("Jeu entre deux façades", 0.3, "choisie")
JEU_PORTES = COTES("Jeu entre deux portes", 0.5, "choisie", "chaque porte de chêne peut gonfler de 2 à 3 mm vers le milieu")
BORD = JEU / 2                           # au bord d'un caisson : la moitié du jeu
TRAV = COTES("Traverses hautes", 10, "choisie", "avant et arrière, à la place d'un plafond")
TRAIT = COTES("Trait de scie", 0.3, "supposée", "à lire sur la lame")
COULISSE = COTES("Course des coulisses", 50, "fiche", "Hettich KA 4532, 50,4 de profondeur au moins dans le caisson", critique=True,
                 url=KA4532)
EP_COUL = COTES("Épaisseur d'une coulisse", 1.27, "fiche", "elle fixe la largeur des boîtes", critique=True, url=KA4532)
H_COUL = 4.6                             # hauteur d'une coulisse, même fiche
H_BOITE = COTES("Hauteur des boîtes de tiroir", 14, "choisie")
CALE_BOITE = 4                           # dessous de la boîte au-dessus du bas de sa façade
PROF_ETAGERE = COTES("Profondeur des étagères", 55, "choisie", "refendues dans des tablettes de 60")
CHARNIERE = dict(axe=COTES("Axe des coupelles de charnière", 2.2, "supposée",
                           "du chant de la porte : à lire sur la notice de la charnière avant de percer", critique=True),
                 bout=10)                # à 10 du haut et du bas de la porte
VINYLE = COTES("Pochette de vinyle", 31.5, "supposée", "à vérifier sur la pochette la plus haute")
# Butée de la porte nord : vissée au mur nord, elle arrête la porte avant lui. Aux deux tiers de la porte (le centre de
# percussion d'une planche qui pivote) : plus près de l'axe, le choc tirerait sur les charnières.
BUTEE = dict(cote=COTES("Butée de la porte nord", 5, "choisie", "deux carrés de 5 collés, vissés au mur nord"), couches=2,
             bras=2 / 3)
COTES("Mur nord", "nature inconnue", "supposée", "percer un trou d'essai avant de visser la butée", critique=True)
COTES("Cloison ouest", "nature inconnue", "supposée",
      "plaque de plâtre, carreau ou brique : percer un trou d'essai avant d'acheter les chevilles", critique=True)

MODULES = [  # (façades, contenu), du nord au sud
    (["porte", "porte"], "jeux, albums, vinyles"),
    (["tiroir", "tiroir", "tiroir"], "linge de table, couverts"),
    (["porte", "porte"], "vaisselle, verres (×12)"),
]
# vides sous chaque étagère, du fond vers le haut, par module : vinyles debout sur le fond au nord ; assiettes et plats,
# puis verres, au sud ; aucun dans le module des tiroirs
ETAGERES_CAISSONS = [[33], [], [22, 20]]
N = len(MODULES)
L = N * CAISSON
NORD = round((NICHE - L) / 2, 1)         # jour entre le mur nord et le bout nord du meuble (centré sur le mur)
RETRAIT = round(RECUL + FAC, 2)         # du nu du caisson au nu des façades
PC = round(P - RETRAIT - DOS, 2)         # profondeur des côtés
PIEDS_X = (5, round(P - RETRAIT - 5, 1))   # rangées de pieds : à 5 du mur et à 5 du nu du caisson
PIED_BOUT = 6                            # du bout d'un caisson au milieu du pied : la platine est toute sous le fond
VIS_LIAISON = dict(z=(35, 56), x=(12, 46))   # quatre par jonction : entre les coulisses, hors des étagères et des charnières


def geometrie(ep_d, n_d=N):
    """Caissons (bornes au mm), hauteur du caisson, vides intérieurs, façades (portes et tiroirs), pieds ; ep_d, n_d :
    épaisseur du dessus et nombre de pièces."""
    g = dict(ep_d=ep_d, n_d=n_d)
    g["Y"] = [round(k * L / N, 1) for k in range(N + 1)]
    g["W"] = [round(b - a, 1) for a, b in zip(g["Y"], g["Y"][1:])]
    g["HC"] = round(Z1 - ZP - ep_d, 1)
    g["za"], g["zb"] = ZP, round(ZP + g["HC"] - JEU, 2)          # façades : du bas du caisson à 0,3 sous le dessus
    g["zi0"], g["zi1"] = round(ZP + EP, 2), round(ZP + g["HC"] - EP, 2)   # vide intérieur (fond → traverses)
    facs = []
    for k, (types, _) in enumerate(MODULES):
        ya = g["Y"][k] + BORD
        yb = g["Y"][k + 1] - BORD
        n = len(types)
        if types[0] == "porte":
            w = bas((yb - ya - (n - 1) * JEU_PORTES) / n)
            for i in range(n):
                y0 = round(ya, 2) if i == 0 else round(yb - w, 2)
                facs.append(dict(type="porte", k=k, y0=y0, y1=round(y0 + w, 2), z0=g["za"], z1=g["zb"],
                                 charniere="n" if i == 0 else "s"))   # charnières côté extérieur du module
        else:
            h = bas((g["zb"] - g["za"] - (n - 1) * JEU) / n)
            for i in range(n):                                        # du bas vers le haut
                z0 = round(g["za"] + i * (h + JEU), 2)
                facs.append(dict(type="tiroir", k=k, y0=round(ya, 2), y1=round(yb, 2), z0=z0, z1=round(z0 + h, 2)))
    g["facades"] = facs
    g["pieds_y"] = [y for a, b in zip(g["Y"], g["Y"][1:]) for y in (round(a + PIED_BOUT, 1), round(b - PIED_BOUT, 1))]
    g["etageres"] = []
    for k, vides in enumerate(ETAGERES_CAISSONS):
        z = g["zi0"]
        for v in vides:
            g["etageres"].append((k, round(z + v, 2)))
            z += v + EP
    return g


def pieds(g):
    """[(caisson, bornes)] : les douze pieds, deux files par caisson. Une seule description pour le meuble et pour le salon."""
    r = PIED / 2
    return [(f"M{i // 2 + 1}", ((x - r, x + r), (round(y - r, 2), round(y + r, 2)), (0, ZP)))
            for i, y in enumerate(g["pieds_y"]) for x in PIEDS_X]


def axe_butee(fc):
    """(x depuis le mur ouest, z depuis le sol) du milieu de la butée, au cm : aux deux tiers de la porte, et juste au-dessus
    de la table basse, rangée debout contre ce mur quand la table à manger est ouverte."""
    from pieces.salon.amenagement.document import MEUBLES
    table = max(b.z1 for b in MEUBLES if b.role == "table_basse" and b.config == "o")
    return (round(P - FAC / 2 + BUTEE["bras"] * (fc["y1"] - fc["y0"])),
            min(math.ceil(table + 2 + BUTEE["cote"] / 2), math.floor(fc["z1"] - BUTEE["cote"] / 2)))


# ================================================================== ② les planches
COQUE = ("Côté", "Joue nord", "Joue sud", "Fond", "Traverse haute")


def planches(v, g):
    """Toutes les pièces, avec leur place : l'ordre donne les repères du débit. v : la composition (VARIANTES)."""
    mel = v["caisson"] == "mel"
    caisson = MELAMINE if mel else v["caisson"]
    dessus = v["facade"] if v["dessus"][1] > 1 else "PT36"
    fil_vertical = "chene_v" if FORMATS[v["facade"]]["matiere"] == "chene" else ""
    chant = "chant d'usine" if mel else "chant poncé"
    fr, zh = DOS + PC, ZP + g["HC"]                  # nu avant et haut du caisson
    zi0, zi1 = g["zi0"], g["zi1"]
    ps, mobiles = [], []

    def add(piece, nom, x, y, z, fil, groupe, panneau, note="", mobile="", matiere=""):
        ps.append(Planche(piece, nom, m, x, y, z, fil, groupe, panneau, matiere, note, mobile))

    for k in range(N):
        m, ya, yb = f"M{k + 1}", g["Y"][k], g["Y"][k + 1]
        yi, yj = ya + EP, yb - EP                    # entre les côtés
        x, z = (DOS, fr), (ZP, zh)
        for bout, y in (("nord", (ya, yi)), ("sud", (yj, yb))):
            if (k, bout) in ((0, "nord"), (N - 1, "sud")):
                add(f"Joue {bout}", f"{m} joue {bout}", x, y, z, "z", "facade", v["facade"], "fil vertical, côté visible")
            else:
                add("Côté", f"{m} côté {bout}", x, y, z, "z", "caisson", caisson, f"{chant} devant")
        add("Fond", f"{m} fond", x, (yi, yj), (ZP, zi0), "y", "caisson", caisson, f"{chant} devant")
        for bout, xt in (("arrière", (DOS, DOS + TRAV)), ("avant", (fr - TRAV, fr))):
            add("Traverse haute", f"{m} traverse {bout}", xt, (yi, yj), (zi1, zh), "y", "caisson", caisson, "avant et arrière")
        add("Dos", f"{m} dos", (0, DOS), (ya + 0.2, yb - 0.2), (ZP + 0.2, zh - 0.2), "y", "fond", "HDF",
            "en applique, 2 mm en retrait des bords")
        for i, ze in enumerate(ze for kk, ze in g["etageres"] if kk == k):
            add("Étagère", f"{m} étagère {i + 1}", (DOS, DOS + PROF_ETAGERE), (yi + 0.2, yj - 0.2), (ze, ze + EP), "y",
                "caisson", caisson, "sur 4 taquets")
        rang = Counter()
        for fc in (fc for fc in g["facades"] if fc["k"] == k):
            rang[fc["type"]] += 1
            nom = f"{m} {fc['type']} {rang[fc['type']]}"
            y, z = (fc["y0"], fc["y1"]), (fc["z0"], fc["z1"])
            if fc["type"] == "porte":                # axe des charnières : au bout de la façade, au milieu de son épaisseur
                nord = fc["charniere"] == "n"
                mobiles.append(Porte(nom, P - FAC / 2, fc["y0"] - FAC / 2 if nord else fc["y1"] + FAC / 2, 1 if nord else -1))
                add("Porte", nom, (P - FAC, P), y, z, "z", "facade", v["facade"], "fil vertical", nom, fil_vertical)
                continue
            mobiles.append(Tiroir(nom, COULISSE))
            add("Façade de tiroir", f"{nom} façade", (P - FAC, P), y, z, "y", "facade", v["facade"], "fil horizontal", nom, fil_vertical)
            bw = bas(yj - yi - 2 * EP_COUL)          # boîte centrée entre les coulisses
            b0 = yi + (yj - yi - bw) / 2
            b1, zb, xa = b0 + bw, fc["z0"] + CALE_BOITE, fr - COULISSE
            zt = (zb, zb + H_BOITE)
            haut = f"{chant} en haut"
            add("Côté de tiroir", f"{nom} côté nord", (xa, fr), (b0, b0 + EP), zt, "x", "tiroir", caisson, haut, nom)
            add("Côté de tiroir", f"{nom} côté sud", (xa, fr), (b1 - EP, b1), zt, "x", "tiroir", caisson, haut, nom)
            add("Avant / arrière de tiroir", f"{nom} arrière", (xa, xa + EP), (b0 + EP, b1 - EP), zt, "y", "tiroir", caisson, haut, nom)
            add("Avant / arrière de tiroir", f"{nom} avant", (fr - EP, fr), (b0 + EP, b1 - EP), zt, "y", "tiroir", caisson, haut, nom)
            add("Fond de tiroir", f"{nom} fond", (xa, fr), (b0, b1), (zb - DOS, zb), "y", "fond", "HDF", "vissé sous la boîte", nom)
    z = (Z1 - v["dessus"][0], Z1)
    if v["dessus"][1] == 1:
        m = "M1 à M3"
        add("Dessus", "dessus", (0, P), (0, L), z, "y", "dessus", dessus, "d'une pièce, refendu dans le plan de travail")
    else:
        for k in range(N):
            m = f"M{k + 1}"
            add("Dessus", f"{m} dessus", (0, P), (g["Y"][k], g["Y"][k + 1]), z, "y", "dessus", dessus,
                "un par caisson, joints au droit des jonctions")
    fc, demi = g["facades"][0], BUTEE["cote"] / 2     # la porte nord
    xb, zb = axe_butee(fc)
    for i in range(BUTEE["couches"]):
        ps.append(Planche("Carré de butée", f"butée {i + 1}", "mur nord", (xb - demi, xb + demi),
                          (round(i * EP - NORD, 2), round((i + 1) * EP - NORD, 2)), (zb - demi, zb + demi), "z", "butee",
                          v["facade"], note="dans une chute, collés l'un sur l'autre", butee=OUVERTS[0]))
    y = round(BUTEE["couches"] * EP - NORD, 2)
    ps.append(Planche("Tampon", "butée, tampons", "mur nord", (xb - demi, xb + demi), (y, round(y + TAMPON, 2)),
                      (zb - demi, zb + demi), "z", matiere="noir", butee=OUVERTS[0]))
    for ou, (x, y, z) in pieds(g):                     # `ou` : le caisson qu'il porte
        ps.append(Planche("Pied", f"pied {cote(sum(x) / 2)} / {cote(sum(y) / 2)}", ou, x, y, z, "z", matiere=PIED_MATIERE))
    return ps, mobiles


# ce que montrent la vue iso ouverte, le rendu ouvert et le bouton Ouvrir de la 3D
OUVERTS = ("M1 porte 1", f"M{N} porte 2", "M2 tiroir 3")

# ================================================================== ③ panneaux, quincaillerie, prix
MAGASINS = {
    "weldom": dict(nom="Weldom Marseille Saint-Barnabé", court="Weldom", url="https://www.weldom.fr/"),
    "lm": dict(nom="Leroy Merlin", court="Leroy Merlin", url="https://www.leroymerlin.fr/"),
    "bd": dict(nom="Brico Dépôt", court="Brico Dépôt", url="https://www.bricodepot.fr/"),
    "casto": dict(nom="Castorama", court="Castorama", url="https://www.castorama.fr/"),
    "panobois": dict(nom="Panobois (en ligne)", court="Panobois", url="https://www.panobois.fr/"),
    "fobi": dict(nom="Fobi (en ligne)", court="Fobi", url="https://www.fobi.fr/"),
    "bricozor": dict(nom="Bricozor (en ligne)", court="Bricozor", url="https://www.bricozor.com/"),
}

LM_PT = "https://www.leroymerlin.fr/produits/plan-de-travail-standard-chene-lamelle-l-300-x-p-65-cm-ep-36-mm-80156840.html"
LM_CP = "https://www.leroymerlin.fr/produits/panneau-contreplaque-peuplier-ep-18-mm-x-l-250-x-l-122-cm-69124265.html"
LM_MC = "https://www.leroymerlin.fr/produits/tablette-melamine-chene-melamine-unilin-l-250-x-l-60-cm-x-ep-18-mm-80062934.html"
LM_PT25 = "https://www.leroymerlin.fr/produits/plan-de-travail-chene-massif-pleines-lames-3000-x-800-x-25-mm-fsc-mixte-84505452.html"
LM_T20 = "https://www.leroymerlin.fr/produits/tablette-chene-pleine-lame-l-250-cm-x-l-60-cm-x-ep-20-mm-70626031.html"
CASTO_PT = "https://www.castorama.fr/vb/plan-de-travail-chene-massif"
CASTO_PT26 = "https://www.castorama.fr/plan-de-travail-en-chene-massif-l-250-x-l-65-x-ep-2-6-cm/3428350070417_CAFR.prd"
BD_CHEVILLE = "https://www.bricodepot.fr/p/3663602925965/lot-de-4-chevilles-nylon-univ-avec-vis-8-x-40-mm"
REF_HUILE = "https://www.bricodepot.fr/p/3239913831006/huile-meubles-et-boiseries-biosourcee-nature-protect-incolore-mat-0-5l"

# Panneaux : L le long du fil (ou de la longueur de la tablette), l en travers. « bandes » : 2 au plus pour le
# mélaminé, pour que chaque pièce garde un chant d'usine devant (bande contre l'un des deux bords de la tablette).
# statut : « relevé » (prix lu en ligne ou déjà connu), « estimé » (ordre de grandeur, à relever en rayon).
FORMATS = {
    "C18": dict(nom="Tablette chêne lamellé-collé 200 × 60 × 1,8", court="chêne 18", L=200, l=60, ep=1.8, prix=66.90,
                ref="82025610", mag="weldom", statut="relevé", url=None, bois=True, matiere="chene"),
    "M50": dict(nom="Tablette mélaminée blanche 250 × 50 × 1,8", court="mélaminé 50", L=250, l=50, ep=1.8, prix=13.59,
                ref="—", mag="weldom", statut="relevé", url=None, bandes=2, matiere="melamine"),
    "M40": dict(nom="Tablette mélaminée blanche 250 × 40 × 1,8", court="mélaminé 40", L=250, l=40, ep=1.8, prix=12.50,
                ref="—", mag="weldom", statut="relevé", url=None, bandes=2, matiere="melamine"),
    "M30": dict(nom="Tablette mélaminée blanche 250 × 30 × 1,8", court="mélaminé 30", L=250, l=30, ep=1.8, prix=11.50,
                ref="—", mag="weldom", statut="relevé", url=None, bandes=2, matiere="melamine"),
    "M60": dict(nom="Tablette mélaminée blanche 250 × 60 × 1,8", court="mélaminé 60", L=250, l=60, ep=1.8, prix=16.50,
                ref="—", mag="weldom", statut="relevé", url=None, bandes=2, matiere="melamine"),
    "PT36": dict(nom="Plan de travail chêne lamellé 300 × 65 × 3,6", court="plan chêne 36", L=300, l=65, ep=3.6,
                 prix=329.00, ref="80156840", mag="lm", statut="relevé", url=LM_PT, bois=True, matiere="chene"),
    "HDF": dict(nom="Panneau de fibres dures 3,2, découpe sur mesure", court="fibres dures 3,2", ep=0.32, prix=12.90,
                ref="70826840", mag="lm", statut="relevé", url=LM_HDF, m2=True, matiere="fibre"),
    "CP18": dict(nom="Contreplaqué peuplier 250 × 122 × 1,8", court="contreplaqué 18", L=250, l=122, ep=1.8,
                 prix=129.00, ref="69124265", mag="lm", statut="relevé", url=LM_CP, bois=True, matiere="contreplaque"),
    "MC60": dict(nom="Tablette mélaminée décor chêne 250 × 60 × 1,8", court="décor chêne", L=250, l=60, ep=1.8,
                 prix=49.90, ref="80062934", mag="lm", statut="relevé", url=LM_MC, bandes=2, matiere="melamine_chene"),
}
MELAMINE = ("M30", "M40", "M50", "M60")   # la première assez large pour la pièce

HUILE = dict(couches=2, rendement=15)   # m² par litre et par couche (ordre de grandeur, à lire sur le bidon)
# Quincaillerie et consommables. q : la quantité, tirée des comptes du meuble (commun/meuble.py, quantite) : par × compte,
# arrondi au sachet supérieur s'il y a un sachet ; ou fixe.
QUINC = [
    # ouverture par pression : ces quatre lignes vont ensemble (charnière sans ressort, poussoir qui retient, jeu de RECUL)
    dict(poste="Charnière Ø 35, 110°, sans ressort (Hettich Intermat 9973, coudure 0)", ref="9973", mag="bricozor", prix=1.30,
         statut="relevé", url=INTERMAT, q=dict(compte="portes", par=2), note="2 par porte ; portes de 15 à 25 mm"),
    dict(poste="Embase pour ces charnières, distance 0, vis Ø 5 montées", ref="9071665", mag="bricozor", prix=1.20,
         statut="relevé", url=EMBASE, q=dict(compte="portes", par=2), note="1 par charnière"),
    dict(poste="Poussoir à aimant à visser, course courte (Hettich Push to open)", ref="9375968", mag="bricozor", prix=5.90,
         statut="relevé", url=POUSSOIR, q=dict(compte="portes"), note="1 par porte, en haut côté ouverture ; il ouvre et retient la porte"),
    dict(poste="Coulisses à billes 500, sortie totale, ouverture par pression (Hettich KA 4532, la paire)", ref="9114285",
         mag="fobi", prix=59.27, statut="relevé", url=KA4532, q=dict(compte="tiroirs"), note="35 kg ; 5 en stock ce jour-là"),
    dict(poste="Pied carré aluminium noir mat 3,5 × 3,5 × 15, vérin de 0 à 15 mm", ref="ALU-NOIR-150", mag="panobois", prix=13.37,
         statut="relevé", url=PIED_NOIR, kg=PIED_KG, q=dict(compte="pieds"), note=f"{PIED_KG} kg ; platine 9 × 5"),
    dict(poste="Tampons silicone 2 mm (sachet de 20)", ref="à choisir", mag="weldom", prix=2.90, statut="estimé",
         url=None, q=dict(fixe=1), note="4 sur la butée de la porte nord, aucun derrière les façades"),
    dict(poste="Taquets d'étagère Ø 5 (sachet de 16)", ref="à choisir", mag="weldom", prix=2.90, statut="estimé",
         url=None, q=dict(compte="etageres", par=4, sachet=16), note="4 par étagère"),
    dict(poste="Vis de liaison de meuble Ø 5 pour 2 × 18 (sachet de 4)", ref="à choisir", mag="weldom", prix=3.50,
         statut="estimé", url=None, q=dict(compte="jonctions"), note="4 par jonction de caissons"),
    dict(poste="Rondelles larges Ø 4 (sachet)", ref="à choisir", mag="weldom", prix=2.50, statut="estimé", url=None,
         q=dict(fixe=1), note="sous les vis du dessus : 4 par caisson"),
    dict(poste="Équerre acier 40 × 40 (anti-basculement)", ref="à choisir", mag="weldom", prix=1.20, statut="estimé",
         url=None, q=dict(compte="caissons"), note="1 par caisson, sous la traverse arrière"),
    dict(poste="Chevilles et vis pour la cloison (selon sa nature)", ref="à choisir", mag="weldom", prix=5.90,
         statut="estimé", url=None, q=dict(fixe=1), note="Molly si plaque de plâtre"),
    dict(poste="Lot de 4 chevilles universelles 8 × 40 avec vis", ref="3663602925965", mag="bd", prix=2.09,
         statut="relevé", url=BD_CHEVILLE, q=dict(fixe=1), note="une seule sert, pour la butée ; vis de 60 si celle du lot est plus courte ; relevé le 22/12/2026"),
    dict(poste="Vis bois 4 × 50 (boîte de 100)", ref="à choisir", mag="weldom", prix=7.90, statut="estimé",
         url=None, q=dict(fixe=1), note="caissons et boîtes de tiroir, avec avant-trous"),
    dict(poste="Vis 3,5 × 16 (boîte de 200)", ref="à choisir", mag="weldom", prix=5.90, statut="estimé", url=None,
         q=dict(fixe=2), note="dos, fonds, pieds, coulisses, charnières : un peu plus de 200"),
    dict(poste="Vis 3,5 × 30 (boîte de 100)", ref="à choisir", mag="weldom", prix=4.90, statut="estimé", url=None,
         q=dict(fixe=1), note="façades de tiroir, dessus"),
    dict(poste="Tourillons Ø 8 × 35 et colle à bois", ref="à choisir", mag="weldom", prix=8.80, statut="estimé",
         url=None, q=dict(fixe=1), note="caissons collés, joues sans vis apparente, joints des dessus"),
    dict(poste="Huile dure incolore, bidon de 1 L", ref="à choisir", mag="weldom", prix=35.00, statut="estimé",
         url=REF_HUILE, q=dict(compte="bois_m2", par=2 * HUILE["couches"], sachet=HUILE["rendement"]),
         note="deux couches, toutes faces ; repère : 0,5 L de Blanchon à 17,50 € (Brico Dépôt)"),
    dict(poste="Abrasifs 120, 180, 240", ref="à choisir", mag="weldom", prix=7.90, statut="estimé", url=None,
         q=dict(fixe=1), note="ponçage avant huile"),
]
OUTILLAGE = [   # à acheter seulement si l'atelier ne les a pas (hors total du meuble)
    ("Mèche Forstner Ø 35 avec butée", 12.90),
    ("Gabarit de perçage pour taquets Ø 5 (ou tasseau percé maison)", 14.90),
    ("Foret à bois Ø 5 avec bague de butée", 4.90),
    ("Forets à bois Ø 2,5, 4 et 10", 8.90),
    ("Mèche à béton Ø 8 (butée et mur)", 4.90),
    ("Centreurs de tourillons Ø 8", 5.90),
    ("Deux serre-joints de 100", 29.90),
]
CHANT = dict(poste="Chant thermocollant décor chêne, rouleau de 5 m", mag="lm", rouleau=5, prix=6.90, statut="estimé",
             groupes=("facade", "dessus"))
GROUPES = {   # groupe : (lettre des repères, nom)
    "caisson": ("A", "Caissons"), "facade": ("B", "Façades et joue (chêne visible)"), "tiroir": ("C", "Boîtes de tiroir"),
    "fond": ("D", "Dos et fonds de tiroir"), "dessus": ("E", "Dessus"),
    "butee": ("F", "Butée de la porte nord")}

# charge la plus lourde qu'on imagine : la tablette UTRUSTA de même taille est donnée pour 40 kg ; 76 cm de vinyles
# debout pèsent autant (environ 50 kg par mètre)
UTRUSTA_40 = "https://www.ikea.com/fi/en/p/utrusta-shelf-white-70205611/"
CHARGES = [Charge("Étagère", 40, "autant que la tablette IKEA UTRUSTA 80 × 60", UTRUSTA_40),
           Charge("Fond", 40, "76 cm de vinyles debout, 50 kg par mètre environ")]

# ================================================================== ④ les compositions
# Variantes de matériau : caisson ("mel" = mélaminé blanc, format choisi par largeur), façades, dessus (ép., pièces).
# Chacune a sa page (variantes du document) : le choix de la barre change toutes les vues. `court` : son nom dans ce choix.
VARIANTES = [
    dict(cle="A", court="blanc et chêne, dessus 36", nom="Caisson mélaminé blanc, façades chêne massif, dessus chêne d'une pièce", caisson="mel",
         facade="C18", dessus=(3.6, 1)),
    dict(cle="B", court="blanc et chêne", nom="Comme A, dessus en trois pièces de chêne 18 (une par caisson)", caisson="mel",
         facade="C18", dessus=(1.8, N)),
    dict(cle="C", court="tout chêne", nom="Tout en chêne massif 18 (caisson, étagères et tiroirs aussi), dessus en trois pièces de 18",
         caisson="C18", facade="C18", dessus=(1.8, N), retenu=True),
    dict(cle="D", court="contreplaqué et chêne", nom="Caisson contreplaqué peuplier 18, façades chêne massif, dessus d'une pièce", caisson="CP18",
         facade="C18", dessus=(3.6, 1)),
    dict(cle="E", court="tout mélaminé", nom="Tout mélaminé : caisson blanc, façades et dessus (trois pièces) en décor chêne",
         caisson="mel", facade="MC60", dessus=(1.8, N), chant=True),
    dict(cle="F", court="tout chêne, dessus 36", nom="Comme C, dessus d'une pièce dans le plan de travail chêne de 36", caisson="C18",
         facade="C18", dessus=(3.6, 1)),
]
RETENUE = next(v for v in VARIANTES if v.get("retenu"))


def mots(v):
    """Les mots d'une composition, pour les textes : matières du caisson, des façades et du dessus."""
    chene = v["facade"] == "C18"
    return dict(caisson={"mel": "mélaminé blanc", "C18": "chêne", "CP18": "contreplaqué"}[v["caisson"]], chene=chene,
                tout_chene=v["caisson"] == "C18", facade="chêne massif" if chene else "mélaminé décor chêne",
                dessus="chêne" if chene else "mélaminé décor chêne", seul=v["dessus"][1] == 1)


def meuble(v):
    """La fiche complète d'une composition."""
    ps, mobiles = planches(v, geometrie(*v["dessus"]))
    return Meuble(f"Enfilade, composition {v['cle']}", NATURE, ps, etat=ETAT, position=(0, NORD), mobiles=mobiles, cotes=COTES,
                  charges=CHARGES, panneaux=FORMATS, quincaillerie=QUINC, magasins=MAGASINS,
                  groupes=GROUPES if mots(v)["chene"] else {**GROUPES, "facade": ("B", "Façades et joue (décor chêne visible)")},
                  chant=CHANT if v.get("chant") else {}, trait=TRAIT)


def chiffrer(v):
    """Le chiffrage d'une composition, avec sa composition (v) et sa géométrie (g)."""
    return dict(chiffrage(meuble(v)), v=v, g=geometrie(*v["dessus"]))


@functools.cache
def chiffrages():
    """Toutes les compositions chiffrées, dans l'ordre de VARIANTES : chaque page les compare."""
    return [chiffrer(v) for v in VARIANTES]


def pieces_3d(ouvert=False, m=None):
    """Les volumes d'une composition (la retenue par défaut) dans le repère du salon : vue iso et rendus Blender."""
    return volumes(m or meuble(RETENUE), OUVERTS if ouvert else ())


def obstacles():
    """Ce qui entoure l'enfilade dans le salon : murs, cadre du passage, plinthes, meubles voisins (sans la déco)."""
    from pieces.salon.amenagement.document import MEUBLES, PLINTHES
    quand = {"f": "table fermée", "o": "table ouverte", "dyv": "avec le fauteuil", "chil": "avec la chilienne"}
    sortie = [Obstacle(b.nom.removesuffix("_o").removesuffix("_f").replace("_", " "), (b.x0, b.x1), (b.y0, b.y1), (b.z0, b.z1),
                       quand.get(getattr(b, "config", "") or getattr(b, "assise", ""), ""))
              for b in [b for b in ENVELOPPE if b.role in ("mur", "cadre")] + MEUBLES
              if not (b.nom.startswith("enfilade_") or getattr(b, "deco", False))]
    sortie.append(Obstacle("plinthe ouest", (0, PLINTHES["ep"]), (0, NICHE), (0, PLINTHES["h"])))
    sortie.append(Obstacle("plinthe nord", (0, 260), (0, PLINTHES["ep"]), (0, PLINTHES["h"])))
    return sortie


VIS_DESSUS = Vis("dessus, à travers la traverse", 3, EP, EP, rondelle=0.15)


def controles(ch):
    """Les contrôles communs, puis ceux des vis de ce meuble ; les plus graves d'abord."""
    m, g = ch["m"], ch["g"]
    liste = [Vis(VIS_DESSUS.nom, VIS_DESSUS.longueur, EP, g["ep_d"], VIS_DESSUS.rondelle), Vis("façades de tiroir", 3, EP, FAC),
             Vis("platines des pieds", 1.6, 0.2, EP), Vis("coulisses", 1.6, 0.1, EP), Vis("embases de charnière", 1.2, 0, EP),
             Vis("charnières", 1.6, 0.1, FAC), Vis("dos", 1.6, DOS, PC)]
    tetes = [(f"vis de liaison à {cote(z)} du sol", x, z) for z in VIS_LIAISON["z"] for x in VIS_LIAISON["x"]]
    zones = [(f"la coulisse de {t.nom}", (DOS + PC - COULISSE, DOS + PC), (z - H_COUL / 2, z + H_COUL / 2))
             for t in m.mobiles if isinstance(t, Tiroir)
             for z in [next(sum(p.z) / 2 for p in m.planches if p.mobile == t.nom and p.piece == "Côté de tiroir")]]
    zones += [(p.nom, p.x, p.z) for p in m.planches if p.piece == "Étagère"]
    return sorted(controler(m, obstacles(), ch) + vis(liste) + vis_cachees(tetes, zones), key=lambda a: list(NIVEAUX).index(a.niveau))


def angle_nord(m):
    """L'angle où la porte nord touche le mur."""
    return angle_libre(m, OUVERTS[0], obstacles())


# ------------------------------------------------------------------ emprise sur le plan et les coupes du salon
# lue par pieces/salon/amenagement/document.py et meubles/etageres.py : façades simplifiées
ENFILADE = dict(y0=NORD, y1=round((NICHE + L) / 2, 1), p=P, pieds=ZP, z1=Z1, facade=2, ep=EP)
_e = ENFILADE
_lm = (_e["y1"] - _e["y0"]) / len(MODULES)
ENFILADE["modules"] = [(_e["y0"] + i * _lm, _e["y0"] + (i + 1) * _lm) for i in range(len(MODULES))]
_xf = _e["p"] - _e["facade"]                       # nu du caisson, côté pièce
BLOCS = [Bloc("caisson", "enfilade_caisson", 0, _xf, _e["y0"], _e["y1"], _e["pieds"], _e["z1"], etiq="①")]
for _i, ((_y0, _y1), (_facades, _contenu)) in enumerate(zip(ENFILADE["modules"], MODULES)):
    _n = len(_facades)
    if _facades[0] == "porte":   # portes côte à côte
        for _k in range(_n):
            _a, _b = _y0 + (_y1 - _y0) * _k / _n, _y0 + (_y1 - _y0) * (_k + 1) / _n
            BLOCS.append(Bloc("facade", f"enfilade_m{_i + 1}_porte{_k + 1}", _xf, _e["p"], _a + 0.2, _b - 0.2,
                              _e["pieds"] + 0.2, _e["z1"] - 0.2, contenu=_contenu if _k == 0 else ""))
    else:                        # tiroirs superposés
        _h = (_e["z1"] - _e["pieds"]) / _n
        for _k in range(_n):
            _a, _b = _e["z1"] - (_k + 1) * _h, _e["z1"] - _k * _h
            BLOCS.append(Bloc("facade", f"enfilade_m{_i + 1}_tiroir{_k + 1}", _xf, _e["p"], _y0 + 0.2, _y1 - 0.2,
                              _a + 0.2, _b - 0.2, contenu=_contenu if _k == 0 else ""))
for _k, (_, (_x, _y, _z)) in enumerate(pieds(geometrie(RETENUE["dessus"][0]))):
    BLOCS.append(Bloc("pied", f"enfilade_pied_{_k + 1}", *_x, round(_e["y0"] + _y[0], 2), round(_e["y0"] + _y[1], 2), *_z))
VOLUME_ENFILADE = (_xf - 2 * _e["ep"]) * (_e["y1"] - _e["y0"] - (len(MODULES) + 1) * _e["ep"]) \
    * (_e["z1"] - _e["pieds"] - 2 * _e["ep"]) / 1000   # litres utiles

# ================================================================== ⑤ le montage
OUTILS = ["perceuse-visseuse, forets bois Ø 2,5, 3, 4, 5, 8 et 10, mèche Forstner Ø 35, mèche à béton Ø 8",
          "scie circulaire sur rail (ou découpe en magasin), scie sauteuse",
          "4 serre-joints, dont deux de 90 au moins, centreurs de tourillons Ø 8, équerre, mètre, niveau, compas", "ponceuse orbitale et abrasifs, chiffons pour l'huile",
          "gabarit de perçage des taquets (ou tasseau percé)"]


def etapes_montage(v: dict, g: dict) -> list[str]:
    w = mots(v)
    finir = [f"{'Chêne' if w['tout_chene'] else 'Chêne et contreplaqué' if v['caisson'] == 'CP18' else 'Chêne (façades, joues, dessus)'} : "
             "poncer 120 puis 180. Ne pas huiler encore : la colle ne prend pas sur l'huile."] if w["chene"] else [
             "Chants : coller au fer le chant décor chêne sur les bords coupés des façades, des joues et des dessus, araser. "
             "Rien à huiler."]
    huiler = [f"Huiler {'tout le chêne' if v['caisson'] != 'CP18' else 'le chêne et le contreplaqué'}, deux couches, toutes les faces (égrener au 240 "
              "entre les couches). Laisser nues, sous du ruban, les places encore à coller : les faces des deux carrés de la butée "
              "qui se touchent. Laisser sécher selon la notice."] if w["chene"] else []
    par_dessous = ("Visser par-dessous, à travers les traverses, vis 3,5 × 30 avec une rondelle large, sans colle : elles entrent "
                   f"de {cote((VIS_DESSUS.longueur - VIS_DESSUS.rondelle - VIS_DESSUS.traverse) * 10)} mm dans le dessus. Avant-trous Ø 2,5 sur 8 mm, foret marqué au ruban.")
    dessus = (f"Poser le dessus d'une pièce, à deux, à fleur des façades. {par_dessous}") if w["seul"] else (
              "Poser les trois dessus, un par caisson, bord à bord, à fleur des façades : deux tourillons Ø 8 non collés par "
              f"joint pour l'affleurement. {par_dessous}")
    xb, zb = axe_butee(g["facades"][0])
    m = meuble(v)
    return [
        "Faire débiter : refentes et tronçonnages du plan de découpe (service découpe du magasin, ou scie circulaire "
        "sur rail). Commander dos et fonds de tiroir découpés. Marquer chaque pièce de son repère au crayon, sur une "
        "face cachée.",
        *finir,
        "Percer à plat, avant d'assembler : rangées de trous Ø 5 pour les taquets (gabarit, foret à butée, 12 mm de "
        "profondeur) dans les côtés de M1 et M3, coupelles Ø 35 dans les portes (axe à 2,2 du chant, à 10 du haut et "
        "du bas, 12 mm de profondeur). Dans les traverses, pour les vis du dessus : deux trous Ø 4 à l'avant, et à l'arrière deux "
        "trous allongés de 5 × 12 dans le sens de la profondeur (deux trous Ø 5 côte à côte, réunis au foret) : le devant reste à "
        "fleur, le bois bouge vers le mur.",
        f"Essai sur deux chutes : une charnière, son embase, un poussoir. La porte fermée doit rester à {cote(RECUL * 10)} mm du chant, "
        "s'enfoncer et s'ouvrir. Noter la place de l'embase, puis percer les huit. Chercher de même la place des coulisses.",
        "Monter chaque caisson : fond et traverses entre les côtés, collés et vissés 4 × 50 avec avant-trous Ø 3 "
        "(trois par about de fond, deux par traverse). Joue nord de M1 et joue sud de M3 par tourillons Ø 8 collés. "
        "Contrôler l'équerrage (diagonales égales).",
        "Boîtes de tiroir : quatre côtés vissés 4 × 50, avec avant-trous.",
        *huiler,
        "Visser le dos (fibres dures) en applique, vis 3,5 × 16 tous les 15 cm, caisson d'équerre : le caisson devient "
        "rigide.",
        "Tiroirs : fond vissé dessous ; coulisses sur les côtés de M2 et sur les boîtes ; essayer à vide.",
        "Sur place : poser les trois caissons sur le dos (sur une couverture), les aligner, serre-joints, percer Ø 5 à "
        f"travers les deux côtés et poser quatre vis de liaison par jonction, à {cote(VIS_LIAISON['z'][0])} et {cote(VIS_LIAISON['z'][1])} du sol "
        f"une fois debout ({cote(VIS_LIAISON['z'][0] - ZP)} et {cote(VIS_LIAISON['z'][1] - ZP)} du bas du caisson), à {cote(VIS_LIAISON['x'][0])} et "
        f"{cote(VIS_LIAISON['x'][1])} du mur : entre les coulisses, hors des étagères.",
        f"Visser les {_pieds(g)} pieds, quatre par caisson, vis 3,5 × 16 : milieu à {cote(PIED_BOUT)} de chaque bout du caisson, "
        f"platine toute sous le fond, jamais sur une jonction. Redresser à deux en portant ({round(poids(m, lambda p: p.piece in COQUE))} kg environ, "
        "sans les portes ni le dessus) : ne pas faire tourner le meuble sur ses pieds. Pousser contre le mur, régler les vérins au "
        f"niveau ; centrer le meuble sur le mur ({cote(NORD)} de chaque côté).",
        "Fixer au mur : une équerre sous chaque traverse arrière, chevilles adaptées à la cloison. Ne rien mettre dans les tiroirs "
        "avant : sortis et pleins, ils feraient basculer le meuble.",
        dessus,
        f"Portes : clipser sur les embases, régler {cote(JEU_PORTES * 10)} mm entre les deux portes et {cote(RECUL * 10)} mm derrière ; visser les poussoirs "
        f"sous la traverse avant, côté ouverture. Façades de tiroir : jeux de {cote(JEU * 10)} mm, {cote(RECUL * 10)} mm derrière, visser par "
        "l'intérieur 3,5 × 30. Aucun tampon derrière les façades : il empêcherait d'appuyer. Taquets et étagères en dernier.",
        f"Butée de la porte nord, porte réglée : coller deux carrés de {cote(BUTEE['cote'])} l'un sur l'autre "
        f"({cote(BUTEE['couches'] * EP)} d'épaisseur), percer au centre Ø 5, puis Ø 10 sur 2 de profondeur pour noyer la "
        f"tête de vis. Sur le mur nord, marquer le milieu à {xb} du mur ouest et {zb} du sol : c'est devant le meuble, "
        "la perceuse y passe porte fermée. Percer, cheviller, visser, coller quatre tampons de 2 mm aux coins. Ouvrir "
        f"doucement : la porte doit s'arrêter après 90° (vers {arret(m, OUVERTS[0])}° sur le plan) et à 1 cm au moins du "
        "mur ; sinon, ajouter une cale sous la butée.",
    ]


def _montage(ch):
    g = ch["g"]
    outils = "<ul>" + "".join(f"<li>{escape(o)}</li>" for o in OUTILS) + "</ul>"
    matiere = {"mel": "mélaminé", "C18": "chêne", "CP18": "contreplaqué"}[ch["v"]["caisson"]]
    return (etapes([Etape("", f"<p>{escape(e)}</p>") for e in etapes_montage(ch["v"], g)], titre="Outils et montage",
                   outils=outils)
            + note_source(("Compter deux week-ends : un pour la découpe, le ponçage et l'huile (séchage), un pour "
                           "l'assemblage et la pose. " if mots(ch["v"])["chene"] else "")
                          + f"Deux personnes pour la mise en place : un caisson en {matiere} pèse "
                          f"{poids_caisson(ch["m"])} kg environ, vide et sans façades."))


# ================================================================== ⑥ les dessins : annotations posées sur les planches
ECHELLES = {"elevation": 3.4, "profil": 5, "dessus": 3, "eclate": 2.6}


def formule_longueur(g):
    return f"{cote(L)} = {N} × {cote(g['W'][0])}, centré sur le mur ({cote(NORD)} libres de chaque côté)"


def face_svg(m, g, label):
    """Élévation de face, vue de la pièce (regard vers l'ouest : le nord, contre le mur, est à droite)."""
    k = ECHELLES["elevation"]
    U = lambda y: (L - y) * k  # noqa: E731
    V = lambda z: (Z1 - z) * k  # noqa: E731
    o = [rect(U(-NORD), V(Z1 + 10), U(-NORD - 5), V(0), "mur-h"),
         text(U(-NORD - 2.5), V(0) + 15, "mur nord", "tx muted"),
         f'<line class="floorl" x1="{f(U(L) - 30)}" y1="{f(V(0))}" x2="{f(U(-NORD - 5))}" y2="{f(V(0))}"/>']
    o += projeter(m, m.planches, "face", U, V)
    for fc in g["facades"]:
        if fc["type"] == "porte":
            yh, yf = (fc["y0"], fc["y1"]) if fc["charniere"] == "n" else (fc["y1"], fc["y0"])
            zm = (fc["z0"] + fc["z1"]) / 2
            o += [f'<polyline class="ouv" points="{f(U(yf))},{f(V(fc["z1"]))} {f(U(yh))},{f(V(zm))} '
                  f'{f(U(yf))},{f(V(fc["z0"]))}"/>']
            ya = yh + (CHARNIERE["axe"] if yh == fc["y0"] else -CHARNIERE["axe"])
            for z in (fc["z0"] + CHARNIERE["bout"], fc["z1"] - CHARNIERE["bout"]):
                o.append(f'<circle class="acierh" cx="{f(U(ya))}" cy="{f(V(z))}" r="{f(1.75 * k)}"/>')
    for y in g["Y"][1:-1]:                           # jonctions (et joints du dessus s'il est en pièces)
        zj = Z1 if g["n_d"] > 1 else Z1 - g["ep_d"]
        o.append(f'<line class="ouv" x1="{f(U(y))}" y1="{f(V(zj))}" x2="{f(U(y))}" y2="{f(V(0) + 6)}"/>')
    # contenu et cotes sous le meuble
    for k_, (types, contenu) in enumerate(MODULES):
        ym = (g["Y"][k_] + g["Y"][k_ + 1]) / 2
        o.append(text(U(ym), V(0) + 15, f"M{k_ + 1}, {contenu}", "ts"))
        o.append(cote_h(U(g["Y"][k_ + 1]), U(g["Y"][k_]), V(0) + 36, f'caisson {cote(g["W"][k_])}'))
    o.append(cote_h(U(L), U(0), V(0) + 58, formule_longueur(g)))
    # largeurs des façades au-dessus
    yv = V(Z1) - 12
    for fc in g["facades"]:
        if fc["type"] == "porte" or fc["z0"] == g["za"]:
            o.append(cote_h(U(fc["y1"]), U(fc["y0"]), yv, cote(fc["y1"] - fc["y0"])))
    o.append(cote_h(U(0), U(-NORD), V(Z1) - 30, cote(NORD)))
    o.append(text(U(-NORD / 2), V(axe_butee(g["facades"][0])[1] - BUTEE["cote"]) + 6, "butée", "tx"))
    o.append(text(U(0) - 4, V(Z1) - 33, "jour", "dimt", "end"))   # « jour » à gauche : le libellé entier dépasse sur le mur
    # hauteurs à gauche (bout sud)
    x1, x2 = -14, -40
    o += [cote_v(V(0), V(ZP), x1, f"pieds {f(ZP)}"),
          cote_v(V(ZP), V(ZP + g["HC"]), x1, f'caisson {cote(g["HC"])}'),
          cote_v_mince(V(Z1 - g["ep_d"]), V(Z1), x1 - 16, cote(g["ep_d"]), True),
          cote_v(V(0), V(Z1), x2 - 6, f"{f(Z1)}")]
    porte = next(fc for fc in g["facades"] if fc["type"] == "porte")
    o.append(cote_v(V(porte["z0"]), V(porte["z1"]), U(-5) + 16, f'portes {cote(porte["z1"] - porte["z0"])}'))
    o.append(text(U(L) + 4, V(Z1) - 4, "dessus", "tx muted", "start"))
    vb = f"{f(x2 - 30)} {f(V(Z1) - 46)} {f(U(-NORD - 5) - x2 + 60)} {f(Z1 * k + 46 + 70)}"
    return svg(vb, "".join(o), label)


def profil_svg(m, g, label):
    """Deux coupes de profil (mur à gauche, pièce à droite) : par un module à portes, par le module à tiroirs."""
    k = ECHELLES["profil"]
    V = lambda z: (Z1 - z) * k  # noqa: E731
    o = []

    def coupe(ox, kind):
        X = lambda x: ox + x * k  # noqa: E731
        fr = DOS + PC                                       # nu avant du caisson
        s = [rect(X(-5), V(Z1 + 6), X(0), V(0), "mur-h"),
             f'<line class="floorl" x1="{f(X(-5))}" y1="{f(V(0))}" x2="{f(X(P + 10))}" y2="{f(V(0))}"/>']
        mod = 0 if kind == "porte" else next(fc["k"] for fc in g["facades"] if fc["type"] == "tiroir")
        facs = [fc for fc in g["facades"] if fc["k"] == mod]
        plan = g["Y"][mod] + g["W"][mod] / (4 if kind == "porte" else 2)   # au milieu de la porte nord, ou des tiroirs
        s += projeter(m, [p for p in m.planches if p.ou in (f"M{mod + 1}", "")], "profil", X, V, coupe=plan)
        if kind == "porte":
            fc = facs[0]
            for z in (fc["z0"] + CHARNIERE["bout"], fc["z1"] - CHARNIERE["bout"]):
                s.append(rect(X(fr - 5), V(z + 0.7), X(P - FAC + 1.2), V(z - 0.7), "acier"))
            z_s = next(z for kk, z in g["etageres"] if kk == mod)
            s += [rect(X(DOS + 1), V(g["zi0"] + VINYLE), X(DOS + 1 + VINYLE), V(g["zi0"]), "vinyl"),
                  text(X(DOS + 1 + VINYLE / 2), V(g["zi0"] + VINYLE / 2) + 4, f"vinyles {cote(VINYLE)}", "ts inv"),
                  text(X(DOS + 20), V(z_s + EP) - 6, "étagère sur taquets", "tx"),
                  text(X(DOS + 20), V(g["zi1"] - 6), "jeux, albums", "tx muted"),
                  # équerre anti-basculement sous la traverse arrière, vissée au mur à travers le dos
                  rect(X(DOS), V(g["zi1"]), X(DOS + 4), V(g["zi1"] - 0.35), "acier"),
                  rect(X(DOS), V(g["zi1"]), X(DOS + 0.35), V(g["zi1"] - 4), "acier"),
                  f'<line class="fl" x1="{f(X(-3))}" y1="{f(V(g["zi1"] - 2.5))}" x2="{f(X(DOS + 0.35))}" y2="{f(V(g["zi1"] - 2.5))}"/>',
                  cote_v(V(g["zi0"]), V(z_s), X(-5) - 12, f(z_s - g["zi0"])),
                  cote_v(V(z_s + EP), V(g["zi1"]), X(-5) - 12, cote(g["zi1"] - z_s - EP))]
            titre = "Coupe par M1 : porte, étagère"
        else:
            for fc in facs:
                zb0 = fc["z0"] + CALE_BOITE
                s += [rect(X(fr - COULISSE + 0.5), V(zb0 + H_BOITE / 2 + 0.6), X(fr - 0.5), V(zb0 + H_BOITE / 2 - 0.6), "acier")]
                s.append(cote_v(V(fc["z0"]), V(fc["z1"]), X(P) + 14, cote(fc["z1"] - fc["z0"])))
            top = facs[-1]
            s += [text(X(fr - COULISSE / 2), V(top["z0"] + CALE_BOITE + H_BOITE) + 13, f"boîte {f(H_BOITE)}, coulisses {f(COULISSE * 10)}", "tx"),
                  cote_v(V(top["z0"] + CALE_BOITE), V(top["z0"] + CALE_BOITE + H_BOITE), X(fr - COULISSE) - 8, f(H_BOITE))]
            titre = "Coupe par M2 : tiroirs"
        s += [text(X(P / 2), V(Z1) - 26, titre, "tb"),
              text(X(P / 2), V(Z1) - 8, f'dessus {cote(g["ep_d"])}', "tx"),
              text(X(DOS + TRAV + 2), V(g["zi1"]) + 11, f"traverses {f(TRAV)}", "tx", "start") if kind == "porte" else "",
              text(X(DOS + PC / 2), V(ZP) + 14, "fond 1,8", "tx") if kind == "tiroir" else "",
              text(X(-2.5), V(Z1 + 6) - 4, "mur", "tx muted"),
              cote_h(X(0), X(fr), V(0) + 16, cote(fr)),
              cote_h(X(fr), X(P), V(0) + 16, f(P - fr)),
              cote_h(X(0), X(P), V(0) + 34, f(P)),
              cote_v(V(0), V(ZP), X(P) + 40, f(ZP)),
              cote_v(V(ZP), V(ZP + g["HC"]), X(P) + 40, cote(g["HC"])),
              cote_v_mince(V(Z1 - g["ep_d"]), V(Z1), X(P) + 40, cote(g["ep_d"])),
              cote_v(V(0), V(Z1), X(P) + 62, f(Z1))]
        return s

    o += coupe(60, "porte")
    o += coupe(60 + (P + 40) * k + 40, "tiroir")
    w = 60 + 2 * (P + 40) * k + 40 + 10
    return svg(f"0 {f(V(Z1) - 44)} {f(w)} {f(Z1 * k + 44 + 46)}", "".join(o), label)


def dessus_svg(m, g, label):
    """Vue de dessus, dessus enlevé : caissons, pieds (tireté), portes ouvertes à 90° et tiroir sorti dans l'allée."""
    from pieces.salon.amenagement.document import CANAPE
    k, c = ECHELLES["dessus"], CANAPE
    U = lambda y: (L - y) * k  # noqa: E731   vu de dessus, mur ouest en haut : le nord à droite
    V = lambda x: x * k  # noqa: E731
    fr = DOS + PC
    bas_v = c["x0"] + 22
    o = [boite(U(-NORD), V(-5), U(L + NORD), V(0), "mur-h"), boite(U(-NORD - 5), V(-5), U(-NORD), V(bas_v), "mur-h"),
         text(U(L / 2), V(-5) - 4, "mur ouest (cloison du cellier et du WC)", "tx muted"),
         boite(U(-NORD), V(c["x0"]), U(c["p"] - NORD), V(bas_v), "sofa"),
         text(U(c["p"] / 2 - NORD), V(c["x0"]) + 30, "canapé (bout ouest)", "tx")]
    o += projeter(m, [p for p in m.planches if p.groupe != "dessus"], "dessus", U, V)
    for kk, w in enumerate(g["W"]):
        y0, y1 = g["Y"][kk], g["Y"][kk + 1]
        o += [text(U((y0 + y1) / 2), V(fr / 2) + 4, f"M{kk + 1}", "tb")]
    for y in g["pieds_y"]:
        for x in PIEDS_X:
            o += [boite(U(y - PLATINE[1] / 2), V(x - PLATINE[0] / 2), U(y + PLATINE[1] / 2), V(x + PLATINE[0] / 2), "acierh"),
                  boite(U(y - PIED / 2), V(x - PIED / 2), U(y + PIED / 2), V(x + PIED / 2), "acierh")]
    o.append(boite(U(0), V(0), U(L), V(P), "upper"))
    for fc in g["facades"]:
        if fc["type"] == "tiroir":
            continue
        w = fc["y1"] - fc["y0"]
        if fc["charniere"] == "n":
            yh, sens = fc["y0"], 1
        else:
            yh, sens = fc["y1"], -1
        yf = yh + sens * w
        o += [boite(U(min(yh, yh - sens * FAC)), V(P), U(max(yh, yh - sens * FAC)), V(P + w), "porteo"),
              f'<path class="arc" d="M{f(U(yf))},{f(V(P))} A{f(w * k)},{f(w * k)} 0 0 {0 if sens > 0 else 1} '
              f'{f(U(yh))},{f(V(P + w))}"/>']
    tz = next(fc for fc in g["facades"] if fc["type"] == "tiroir")
    o += [boite(U(tz["y0"]), V(P), U(tz["y1"]), V(P + COULISSE + FAC), "porteo"),
          text(U((tz["y0"] + tz["y1"]) / 2), V(P + COULISSE / 2) + 4, f"tiroir sorti {cote(COULISSE + FAC)}", "tx")]
    # butée de la porte nord, sur le mur nord
    xb = axe_butee(g["facades"][0])[0]
    o.append(cote_v(V(0), V(xb), U(-NORD - 5) + 14, f"butée {cote(xb)}"))
    # dégagements : allée de 60 jusqu'au canapé, reste devant la porte ouverte
    p2 = [fc for fc in g["facades"] if fc["type"] == "porte" and fc["k"] == 0][-1]
    wp = p2["y1"] - p2["y0"]
    o += [cote_v(V(P), V(c["x0"]), U(c["p"] / 2 - NORD), f'allée {f(c["x0"] - P)}'),
          cote_v(V(P + wp), V(c["x0"]), U(p2["y1"]) + 8, cote(c["x0"] - P - wp)),
          cote_h(U(0), U(L), V(-5) - 22, cote(L)),
          cote_v(V(0), V(fr), U(L) - 14, cote(fr)),
          cote_v(V(0), V(P), U(L) - 34, f(P)),
          text(U(0) - 2, V(bas_v) + 14, "dessus en tireté, pieds dessous en carrés tiretés", "tx muted", "end"),
          text(U(L) + 2, V(bas_v) + 14, "sud à gauche (vers le passage), nord à droite", "tx muted", "start")]
    return svg(f"{f(U(L) - 50)} {f(V(-5) - 40)} {f(U(-NORD - 5) - U(L) + 64)} {f(V(bas_v) - V(-5) + 62)}", "".join(o),
               label)


def eclate_svg(m, g, label):
    """Vue éclatée de face : trois caissons, vis de liaison, pieds, dessus (d'une pièce ou un par caisson)."""
    k, gap, lev = ECHELLES["eclate"], 22, 24
    V = lambda z: (Z1 + lev - z) * k  # noqa: E731
    o = [FLECHE]
    xs = {}
    u = 0
    for kk in reversed(range(N)):                        # du sud (à gauche) au nord (à droite)
        xs[kk] = u
        u += g["W"][kk] * k + gap * k
    for kk in range(N):
        w, u0 = g["W"][kk], xs[kk]
        X = lambda y, u0=u0, w=w: u0 + (w - y) * k  # noqa: E731
        coque = [p for p in m.planches if p.ou == f"M{kk + 1}" and p.piece in COQUE]
        o.append(boite(X(w), V(ZP + g["HC"]), X(0), V(ZP), "hdfl"))
        o += projeter(m, coque, "face", lambda y, X=X, kk=kk: X(y - g["Y"][kk]), V)
        o += [text(X(w / 2), V(ZP + g["HC"] / 2) + 4, f"caisson M{kk + 1}", "t"),
              text(X(w / 2), V(ZP + g["HC"] / 2) + 18, f'{cote(w)} × {cote(PC + DOS)} × {cote(g["HC"])}', "tx muted")]
        for y in (PIED_BOUT, w - PIED_BOUT):
            o.append(boite(X(y + PIED / 2), V(ZP - 8), X(y - PIED / 2), V(-8), "mont"))
        if kk < N - 1:                                    # vis de liaison avec le caisson voisin (au sud)
            for z in VIS_LIAISON["z"]:
                o.append(f'<line class="fl2" x1="{f(X(w) - 4)}" y1="{f(V(z))}" x2="{f(X(w) - gap * k + 6)}" y2="{f(V(z))}"/>')
    for kk in range(N - 1):
        o += [text(xs[kk] - gap * k / 2, V(ZP + g["HC"] / 2) - 6, "4 vis", "tx"),
              text(xs[kk] - gap * k / 2, V(ZP + g["HC"] / 2) + 6, "de liaison", "tx")]
    tot = u - gap * k
    if g["n_d"] == 1:
        o += [boite(0, V(Z1 + lev), tot, V(Z1 + lev - g["ep_d"]), "shelfc"),
              text(tot / 2, V(Z1 + lev) - 6, f'dessus d\'une pièce {cote(L)} × {f(P)} × {cote(g["ep_d"])}, vissé par-dessous à travers les traverses', "ts")]
    else:
        for kk in range(N):
            o.append(boite(xs[kk], V(Z1 + lev), xs[kk] + g["W"][kk] * k, V(Z1 + lev - g["ep_d"]), "shelfc"))
        o.append(text(tot / 2, V(Z1 + lev) - 6, f'un dessus par caisson, {cote(g["W"][0])} × {f(P)} × {cote(g["ep_d"])}, vissé par-dessous à travers les traverses', "ts"))
    o += [
          f'<line class="fl2" x1="{f(tot / 2)}" y1="{f(V(Z1 + lev - g["ep_d"]) + 3)}" x2="{f(tot / 2)}" y2="{f(V(ZP + g["HC"]) - 4)}"/>',
          text(tot / 2, V(-8) + 16, f'{_pieds(g)} pieds réglables, quatre sous chaque caisson ; vis de liaison à {cote(VIS_LIAISON["z"][0])} et {cote(VIS_LIAISON["z"][1])} du sol', "ts")]
    return svg(f"-10 {f(V(Z1 + lev) - 24)} {f(tot + 20)} {f((Z1 + lev + 8) * k + 50)}", "".join(o),
               label)


def comparaison_svg(g, titre, autres=None):
    """Élévations de face à la même échelle, alignées au sol sur le même mur : l'enfilade, puis chaque meuble de
    autres = [(nom, longueur, profondeur, hauteur, pieds, plinthe, jonctions)] (défaut : le STOCKHOLM), centrés."""
    k, S = 2.6, STOCKHOLM
    V = lambda z: (90 - z) * k  # noqa: E731
    lt = NORD * 2 + L                                 # longueur du mur, du mur nord au cadre du passage
    autres = autres or [(S["nom"], S["l"], S["p"], S["h"], 12, False, [])]
    rangs = [("cette enfilade", L, P, Z1, ZP, False, [NORD + y for y in g["Y"][1:-1]])] + autres
    o = []
    for i, (nom, l, p, h, zp, plinthe, jonctions) in enumerate(rangs):
        dy, y0 = i * 120 * k, (lt - l) / 2
        o += [f'<line class="floorl" x1="0" y1="{f(V(0) + dy)}" x2="{f(lt * k)}" y2="{f(V(0) + dy)}"/>',
                rect(0, V(h + 6) + dy, 2 * k, V(0) + dy, "mur-h"), rect(lt * k - 2 * k, V(h + 6) + dy, lt * k, V(0) + dy, "mur-h"),
                rect(y0 * k, V(h) + dy, (y0 + l) * k, V(zp) + dy, "shelfc"),
                text((y0 + l / 2) * k, V(h) + dy - 8, f"{nom} : {cote(l)} × {cote(p)} × {cote(h)}", "t"),
                cote_h(0, y0 * k, V(0) + dy + 16, cote(y0)), cote_h((y0 + l) * k, lt * k, V(0) + dy + 16, cote(lt - y0 - l))]
        if plinthe:                                   # socle plein, en retrait de 2 sous le devant
            o.append(rect((y0 + 1) * k, V(zp) + dy, (y0 + l - 1) * k, V(0) + dy, "mont"))
        else:
            files, r = ([NORD + y for y in g["pieds_y"]], PIED / 2) if i == 0 else ((y0 + 4, y0 + l - 4), 1.25)
            for y in files:
                o.append(rect((y - r) * k, V(zp) + dy, (y + r) * k, V(0) + dy, "mont"))
        for y in jonctions:
            o.append(f'<line class="ouv" x1="{f(y * k)}" y1="{f(V(h) + dy)}" x2="{f(y * k)}" y2="{f(V(zp) + dy)}"/>')
    return svg(f"-10 {f(V(95))} {f(lt * k + 20)} {f(V(0) - V(95) + (len(rangs) - 1) * 120 * k + 40)}", "".join(o), titre)


def alts(ch: dict) -> dict[str, str]:
    """Textes alternatifs des six dessins : les textes sous les dessins de l'ancienne page."""
    g = ch["g"]
    portes = [fc for fc in g["facades"] if fc["type"] == "porte"]
    l1 = portes[0]["y1"] - portes[0]["y0"]
    l3 = portes[-1]["y1"] - portes[-1]["y0"]
    d_porte, d_tiroir = degagements(g)
    et, w = ETAGERES_CAISSONS, mots(ch["v"])
    return {
        "elevation": (
            "Vu de la pièce, regard vers l'ouest : le nord (mur, module M1) est à droite. Tireté sur les portes : la "
            "pointe montre le côté des charnières (cercles : coupelles Ø 35). Les tiretés verticaux marquent les "
            f"jonctions des caissons{' et les joints du dessus' if g['n_d'] > 1 else ''}. "
            f"{lettre(len(portes)).capitalize()} portes de {cote(l1)}"
            f"{'' if abs(l1 - l3) < 0.05 else f' (M1) et {cote(l3)} (M3)'}, {cote(NORD)} libres entre le meuble et "
            f"le mur nord ; jeux de {cote(JEU * 10)} mm entre façades, {cote(JEU_PORTES * 10)} entre deux portes."),
        "iso": (
            "L'enfilade fermée en vue isométrique, depuis la pièce, côté sud et en hauteur (le mur ouest au fond, le "
            "sud à gauche, le nord à droite ; étagères et mur non dessinés) : "
            + (f"dessus d'une pièce en {w['dessus']}" if w["seul"] else f"trois dessus en {w['dessus']} bord à bord")
            + f", façades à fleur du dessus, joues nord et sud sans vis apparente, {cote(NORD)} libres à chaque bout, "
            "pieds noirs en retrait."),
        "ouverte": (
            "Ouverte : la porte nord de M1 et la porte sud de M3 tournées à 90° sur leurs charnières, le tiroir du "
            f"haut de M2 sorti de toute sa course ({cote(COULISSE)}). On voit l'étagère de M1 ({cote(et[0][0])} libres "
            f"dessous pour les vinyles), les deux étagères de M3, et la boîte du tiroir ({w['caisson']}, fond en fibres dures). "
            "La porte nord de M3 et la porte sud de M1 restent fermées : ouvertes, elles heurteraient le tiroir "
            "sorti."),
        "profil": (
            f"Profil : dos de {cote(DOS)} vissé en applique, côtés de {cote(PC)}, {cote(RECUL * 10)} mm de jeu pour appuyer, "
            f"façades de {cote(FAC)} : {cote(P)} en tout. En M1, les vinyles tiennent debout sur le fond "
            f"({cote(et[0][0])} libres) ; l'équerre sous la traverse arrière retient le meuble au mur. En M2, trois "
            f"boîtes de {cote(H_BOITE)} sur coulisses de {cote(COULISSE * 10)} à sortie totale. M3 est comme M1 avec "
            f"deux étagères ({cote(et[2][0])} libres pour les assiettes et les plats, {cote(et[2][1])} pour les "
            "verres, le haut pour les tasses)."),
        "dessus": (
            "Vue de dessus, dessus enlevé : portes ouvertes à 90° et tiroir sorti. La porte "
            f"la plus large de M1 laisse {cote(d_porte)} avant le canapé ; un tiroir sorti en laisse {cote(d_tiroir)}. "
            f"Volume utile : {volume_utile(g):.0f} litres environ. Sur le mur nord, la butée arrête la porte nord avant le mur."),
        "eclate": (
            "Vue éclatée : chaque caisson se monte à l'atelier et passe seul dans le couloir "
            f"({cote(g['W'][0])} × {cote(PC + DOS)} × {cote(g['HC'])}) ; les trois se lient sur place, puis reçoivent "
            f"les pieds et {'le dessus' if g['n_d'] == 1 else 'chacun son dessus'}."),
    }


# ================================================================== ⑦ les comparaisons et l'explication
# Buffet IKEA STOCKHOLM 2025, placage chêne, réf. 105.866.04 (fiche IKEA Belgique, relevée le 29/10/2026). IKEA ne
# publie que les cotes hors tout et l'intérieur des tiroirs : le volume intérieur est estimé (interieur).
STOCKHOLM = dict(nom="IKEA STOCKHOLM 2025", l=160.8, p=42.0, h=83.2, prix=599.00, tiroir=(68.5, 33.2),
                 interieur=(160.8 - 3 * 1.8, 42.0 - 4, 83.2 - 12 - 2 * 1.8),   # 2 côtés + 1 séparation, dos, socle
                 url="https://www.ikea.com/be/nl/p/stockholm-2025-buffetkast-eikenfineer-10586604",
                 url_fr="https://www.ikea.com/ca/fr/p/stockholm-2025-buffet-chene-plaque-10586604",
                 materiau="aggloméré plaqué chêne, vernis", contenu="2 tiroirs et 2 tablettes, ouverture par pression",
                 charges="15 kg par tablette, 10 kg par tiroir")

# Trois caissons IKEA METOD de 80 × 60 × 80 (prix relevés sur ikea.com/fr le 30/10/2026). Le caisson n'existe qu'en
# blanc et en noir-gris, et ne fait que 80 de haut (pieds METOD de 7,5 à 9,5) : le meuble est plus haut que l'enfilade.
# Posé au sol sans rail de suspension, il fait 59 de profond (fiche IKEA), plus l'épaisseur des façades.
# Deux compositions : tout IKEA (référence) et mixte, où chaque poste est pris là où il est meilleur pour son prix :
# caissons, tiroirs et quincaillerie METOD chez IKEA, plan en chêne massif chez Leroy Merlin, façades et joues dans
# les tablettes de chêne de Weldom (les mêmes que l'enfilade).
IKEA_FR = "https://www.ikea.com/fr/fr/p/"
METOD_RELEVE = "30/10/2026"
LM_PT26 = "https://www.leroymerlin.fr/produits/plan-de-travail-brut-chene-lamelle-l-250-xl-65cm-ep-26-mm-82582160.html"
METOD_CAISSON = dict(prof=59, h=80, pieds=8)    # profondeur sans rail de suspension, hauteur, pieds METOD


def ikea(nom, ref, q, pu, url, note, st="relevé"):
    """Poste d'achat IKEA (url : fin de l'adresse de la fiche, après IKEA_FR)."""
    return dict(nom=nom, ref=ref, q=q, pu=pu, st=st, url=IKEA_FR + url, note=note, ou="IKEA")


def huile_l(m2):
    """Litres d'huile pour m2 de chêne (une face), huilé des deux côtés comme l'enfilade."""
    return math.ceil(m2 * 2 * HUILE["couches"] / HUILE["rendement"])


KNIV = [ikea("KNIVSHULT tiroir moyen 80 × 60", "906.006.77", 2, 55, "knivshult-tiroir-moyen-gris-fonce-90600677/",
             "M2, sous les faces de 20"),
        ikea("KNIVSHULT tiroir haut 80 × 60", "706.006.64", 1, 70, "knivshult-tiroir-haut-gris-fonce-70600664/",
             "M2, sous la face de 40")]
SOCLE = [ikea("METOD pied pour élément 8 cm (2 pièces)", "705.560.67", 6, 5, "metod-pied-pour-element-70556067/",
              "4 par caisson, réglables de 7,5 à 9,5"),
         ikea("FÖRBÄTTRA plinthe mat anthracite 220 × 8", "705.267.87", 2, 21,
              "foerbaettra-plinthe-mat-anthracite-70526787/", "les pieds METOD, en plastique, sont faits pour être cachés")]
POUSSOIRS = [ikea("UTRUSTA poussoirs (2 pièces)", "802.302.24", 2, 7, "utrusta-poussoirs-80230224/", "1 par porte"),
             ikea("KNIVSHULT poussoirs pour tiroir 45-60 cm", "606.050.11", 3, 15,
                  "knivshult-poussoirs-pour-tiroir-45-60-cm-60605011/", "prix relevé, un jeu par tiroir supposé", "estimé")]
ANTI = dict(nom="Équerres anti-basculement et chevilles", ref="à choisir", q=1, pu=9.50, st="estimé", url=None,
            note="3 équerres", ou="Weldom")

# Tout IKEA : noir-gris, façades NICKEBO anthracite mat (le plus proche du noir en façade lisse), plan VRENA.
METOD = dict(nom="3 × IKEA METOD 80, tout IKEA", dessus=2.8, postes=[
    ikea("Élément bas tablette / 2 portes, noir-gris / NICKEBO anthracite mat, 80 × 60", "695.896.48", 2, 169,
         "metod-element-bas-tablette-2portes-noir-gris-nickebo-anthracite-mat-s69589648/",
         "M1 et M3 : caisson, 2 portes 40 × 80, 4 charnières amorties, 2 tablettes UTRUSTA 80 × 60"),
    ikea("METOD rangement noir-gris 80 × 60 × 80", "205.917.04", 1, 48, "metod-rangement-noir-gris-20591704/",
         "M2 : pas de combinaison 3 tiroirs 80 × 60 noir-gris / NICKEBO en ligne, on l'assemble"),
    *KNIV,
    ikea("NICKEBO face de tiroir mat anthracite 80 × 20", "605.377.34", 2, 33,
         "nickebo-face-de-tiroir-mat-anthracite-60537734/", ""),
    ikea("NICKEBO face de tiroir mat anthracite 80 × 40", "305.377.35", 1, 42,
         "nickebo-face-de-tiroir-mat-anthracite-30537735/", ""),
    *SOCLE, *POUSSOIRS,
    ikea("VRENA plan de travail chêne plaqué 246 × 63,5 × 2,8", "704.371.59", 1, 209,
         "vrena-plan-de-travail-chene-plaque-70437159/", "aggloméré plaqué chêne, recoupé à 240"),
    ANTI])

# Mixte : façades de 1,8 et joues de chêne aux deux bouts. Pièces de chêne (L × l, une face) : 4 portes, 3 faces de
# tiroir, 2 joues du sol au dessous du plan, et le plan.
JEU_METOD = 0.3                                             # jeu entre façades, comme IKEA (40 × 80 → 39,7 × 79,7)
PIECES_METOD = ([("porte", 80 - JEU_METOD, 40 - JEU_METOD)] * 4 + [("face de tiroir", 80 - JEU_METOD, 20 - JEU_METOD)] * 2
                + [("face de tiroir", 80 - JEU_METOD, 40 - JEU_METOD)] + [("joue", METOD_CAISSON["pieds"] + METOD_CAISSON["h"], 60)] * 2)
METOD_MIXTE = dict(nom="3 × METOD 80, mixte", facade=EP, dessus=2.6, joue=EP)
METOD_MIXTE.update(l=240 + 2 * EP, p=round(METOD_CAISSON["prof"] + EP, 1),
                   h=round(METOD_CAISSON["pieds"] + METOD_CAISSON["h"] + 2.6, 1))
_m2 = sum(a * b for _, a, b in PIECES_METOD) / 1e4 + METOD_MIXTE["l"] * METOD_MIXTE["p"] / 1e4
METOD_MIXTE["postes"] = [
    ikea("METOD rangement noir-gris 80 × 60 × 80", "205.917.04", 3, 48, "metod-rangement-noir-gris-20591704/",
         "caisson nu ; en blanc 38 € (10205633), mais ses chants se verraient dans les jeux entre façades"),
    ikea("UTRUSTA tablette noir-gris 80 × 60", "705.917.87", 4, 17, "utrusta-tablette-noir-gris-70591787/",
         "2 par caisson à portes, comme dans les combinaisons"),
    ikea("UTRUSTA charnières 95° (2 pièces)", "202.046.47", 4, 8, "utrusta-charnieres-20204647/",
         "2 par porte, sans amortisseur : rien ne freine la poussée du poussoir"),
    *KNIV, *SOCLE, *POUSSOIRS,
    dict(nom=FORMATS["C18"]["nom"], ref=FORMATS["C18"]["ref"], q=4, pu=FORMATS["C18"]["prix"], st="relevé", url=None,
         ou="Weldom", note="2 pour les portes et les faces de 20, 1 pour la face de 40 et une joue, 1 pour l'autre joue"),
    dict(nom="Plan de travail brut chêne lamellé 250 × 65 × 2,6", ref="82582160", q=1, pu=109, st="relevé",
         url=LM_PT26, ou="Leroy Merlin",
         note=f"chêne massif, d'une pièce, recoupé à {cote(240 + 2 * EP)} × {cote(METOD_CAISSON['prof'] + EP)} (découpe sur mesure proposée)"),
    dict(nom="Équerres de fixation à trou oblong (sachet de 4)", ref="à choisir", q=3, pu=3.90, st="estimé", url=None,
         ou="Weldom", note="plan vissé par en dessous dans les côtés des caissons ; le massif doit pouvoir glisser"),
    dict(nom="Huile dure incolore, bidon de 1 L", ref="à choisir", q=huile_l(_m2), pu=35.00, st="estimé", url=REF_HUILE,
         ou="Weldom", note=f"{cote(_m2, 1)} m² de chêne, deux couches, toutes faces"),
    dict(nom="Vis 3,5 × 30 (boîte de 100) et abrasifs", ref="à choisir", q=1, pu=12.80, st="estimé", url=None,
         ou="Weldom", note="joues vissées depuis l'intérieur des caissons, ponçage avant huile"),
    ANTI]
for _m in (METOD, METOD_MIXTE):
    _m["total"] = round(sum(x["q"] * x["pu"] for x in _m["postes"]), 2)
VRENA = next(x["pu"] for x in METOD["postes"] if x["nom"].startswith("VRENA"))
# Tout IKEA sauf le plan : le plan Leroy Merlin à la place du VRENA, avec son huile et ses abrasifs.
METOD_PLAN_LM = round(METOD["total"] - VRENA + 109 + 35 * huile_l(METOD_MIXTE["l"] * METOD_MIXTE["p"] / 1e4) + 7.90, 2)
NOIRS = [  # façades noires ou presque pour METOD, porte 40 × 80 (ikea.com/fr, 30/10/2026)
    ("NICKEBO mat anthracite", 42, "lisse, film plastique sur aggloméré", "nickebo-porte-mat-anthracite-10537717/"),
    ("UPPLÖV mat anthracite", 60, "lisse", "upploev-porte-mat-anthracite-80526758/"),
    ("LERHYTTAN teinté noir", 64, "à cadre (style rustique)", "lerhyttan-porte-teinte-noir-00356057/"),
    ("BODBYN noir", 76, "à cadre (style classique)", "bodbyn-porte-noir-00568587/"),
]


def volume_utile(g):
    """Litres."""
    return sum((w - 2 * EP) * PC * (g["zi1"] - g["zi0"]) for w in g["W"]) / 1000


def degagements(g):
    """(devant la porte la plus large de M1, devant un tiroir sorti), en cm."""
    from pieces.salon.amenagement.document import CANAPE
    porte = next(fc for fc in g["facades"] if fc["type"] == "porte")
    return round(CANAPE["x0"] - P - (porte["y1"] - porte["y0"]), 1), round(CANAPE["x0"] - P - COULISSE - FAC, 1)


def poids_caisson(m):
    """kg : la coque de M1, sans dos, étagères ni portes."""
    return round(poids(m, lambda p: p.ou == "M1" and p.piece in COQUE))


def hors_tout_ecrit(m):
    x, y, z = hors_tout(m.planches)
    return f"{cote(y)} × {cote(x)} × {cote(z)}"


def _tableau(entete, lignes):
    """`<div class="defile"><table>` : `entete` HTML des `<th>`, `lignes` HTML des `<tr>`."""
    return f'<div class="defile"><table><thead><tr>{entete}</tr></thead><tbody>{lignes}</tbody></table></div>'


def _pieds(g):
    return len(g["pieds_y"]) * len(PIEDS_X)


def magasin(m):
    return lien(MAGASINS[m]["url"], MAGASINS[m]["nom"])


def _poste(ch, choisit, nom):
    """La ligne d'achat dont le poste est choisi par `choisit` ; aucune : erreur qui nomme le poste cherché."""
    for li in ch["lignes"]:
        if choisit(li["poste"]):
            return li
    raise ValueError(f"salon/enfilade, achats : poste inconnu : « {nom} »")


def _achats(ch, sections):
    chene = mots(ch["v"])["chene"]
    chapo = (f'<p class="chapo">{magasin("weldom")} d\'abord, puis {magasin("lm")} pour ce que Weldom n\'a pas (fibres '
             f"dures découpées{'' if chene else ', panneaux décor chêne'}), {magasin("bd")} pour la cheville de la butée. Pieds, charnières, poussoirs et "
             f"coulisses à pression : {magasin("panobois")}, {magasin("bricozor")} et {magasin("fobi")}, achat en ligne retenu ; "
             f"prix lus le {RELEVE_2}, livraisons non comprises. Autres prix TTC recherchés en ligne le {RELEVE}, sans visite en magasin : "
             "relevé = prix lu en ligne ou déjà connu, estimé = ordre de grandeur à relever en rayon.</p>")
    detail = stock = ""
    if chene:
        c18 = _poste(ch, lambda p: p == FORMATS["C18"]["nom"], FORMATS["C18"]["nom"])
        huile = _poste(ch, lambda p: p.startswith("Huile"), "Huile…")
        detail = (f'Les {c18["q"]} tablettes de chêne en font {euros(c18["total"])} ; l\'huile, {euros(huile["total"])} '
                  f'(rendement estimé de {HUILE["rendement"]} m² par litre et par couche).')
        stock = (f" (stock non lu : il faut {lettre(c18['q'])} tablettes de chêne de 200 × 60, à choisir bien planes et de "
                 "teinte voisine)")
    total = (f'<p><b>Total (composition {ch["v"]["cle"]}) : {euros(ch["total"])}</b>, dont {euros(ch["releve"])} '
             f'de prix relevés ({round(100 * ch["releve"] / ch["total"])} %) et {euros(ch["estime"])} d\'estimations. '
             + detail + "</p>")
    outillage = ("<p>Outillage, seulement si l'atelier ne l'a pas (hors total) :</p><ul>"
                 + "".join(f"<li>{escape(n)} : {euros(p)} (estimé)</li>" for n, p in OUTILLAGE) + "</ul>")
    note = note_source(
        "Weldom ne vend ni plaques entières ni 12 mm : tout le débit Weldom se fait dans des tablettes. Les prix "
        "Weldom des tablettes sont ceux déjà relevés, à reconfirmer au magasin" + stock + ". Fiches "
        'Weldom : chercher la référence sur <a href="https://www.weldom.fr/">weldom.fr</a>.')
    if ch["refusees"]:
        chapo += "<p><b>Total incomplet</b> : des pièces ne tiennent dans aucun panneau, voir Contrôles.</p>"
    return chapo + achats(sections, titre="Achats et prix", arrondi=False) + total + outillage + note


# ------------------------------------------------------------------ tête et chiffres clés
def _tete(ch):
    w = mots(ch["v"])
    matiere = ("tout en chêne massif huilé" if w["tout_chene"] and w["seul"] else "tout en chêne massif de 18 huilé"
               if w["tout_chene"] else f"caissons en {w['caisson']}, façades, joues et dessus en {w['facade']}"
               + (" huilé" if w["chene"] else ""))
    chapo = (f"Le meuble bas de {cote(L)} × {cote(P)} × {cote(Z1)} sous les étagères, à construire soi-même, {matiere} : "
             f"trois caissons liés sur place, {'sous un seul dessus' if w['seul'] else 'chacun sous son dessus'}, façades "
             f"sans poignée, {lettre(_pieds(ch['g']))} pieds réglables. Environ {round(ch['total'], -1):.0f} € de matériaux.")
    return tete(chapo, figure=figure_rendu(rendu(RENDUS_SITE, "c", "iso"), RENDUS[0][1]) if ch["v"] is RETENUE else "")


def _chiffres(ch, n_etapes):
    g, ps = ch["g"], ch["ps"]
    d1, d2 = degagements(g)
    return chiffres([(hors_tout_ecrit(ch["m"]), "Cotes hors tout (cm)"),
                     (prix(ch["total"]), f"Matériaux, composition {ch['v']['cle']}"),
                     (f"{volume_utile(g):.0f} L", "Volume utile"), (str(len(debit(ch["m"], ps))), "Repères"),
                     (str(len(ps)), "Pièces à débiter"), (str(n_etapes), "Étapes de montage"),
                     (f"{cote(d1)} cm", "Devant la porte ouverte de M1"), (f"{cote(d2)} cm", "Devant un tiroir sorti")])


# ------------------------------------------------------------------ le meuble
def _meuble(ch):
    g, w = ch["g"], mots(ch["v"])
    dessus = (f"un dessus en {w['dessus']} d'une pièce" if w["seul"] else
              f"{lettre(N)} dessus en {w['dessus']}, un par caisson")
    matiere = (f"Tout en chêne massif de {cote(EP)}, dedans comme dehors." if w["tout_chene"] and not w["seul"] else
               f"Tout en chêne massif, dedans comme dehors : {cote(EP)}, et {cote(g['ep_d'])} pour le dessus." if w["tout_chene"]
               else f"Dedans, {w['caisson']} de {cote(EP)} ; dehors, {w['facade']}.")
    return ("<h2>Le meuble</h2>"
            f"<p>Trois caissons de {cote(g['W'][0])} posés côte à côte et liés par des vis, sur {_pieds(g)} pieds de "
            f"{cote(ZP)}, sous {dessus}. {matiere} Façades à fleur du "
            "dessus, sans poignée : on appuie pour ouvrir. Cotes extérieures du modèle conservées : "
            f"{hors_tout_ecrit(ch["m"])}.</p>")


# ------------------------------------------------------------------ construction
def _construction(ch):
    from pieces.salon.amenagement.document import CANAPE
    g = ch["g"]
    tiroir = next(fc for fc in g["facades"] if fc["type"] == "tiroir")
    porte_m1 = max(fc["y1"] - fc["y0"] for fc in g["facades"] if fc["k"] == 0)
    v, w = ch["v"], mots(ch["v"])
    angle, bute = angle_nord(ch["m"]), arret(ch["m"], OUVERTS[0])
    long = (f" et demanderait des panneaux plus longs que les tablettes de chêne vendues ({cote(FORMATS['C18']['L'])} chez "
            "Weldom)" if w["tout_chene"] else "")
    if w["tout_chene"]:
        caisson = ("Chêne lamellé-collé de 18, comme les façades : deux côtés (fil vertical), un fond entre les côtés, deux "
                   f"traverses de {cote(TRAV)} en haut (avant et arrière) à la place d'un plafond, puisque le dessus couvre "
                   "tout. Côtés et fond ont le fil en travers de la profondeur : ils travaillent ensemble, on peut les coller.")
        chants = "Les chants vus devant sont du chêne poncé et huilé : rien à plaquer."
    else:
        nom = "Mélaminé blanc de 18" if v["caisson"] == "mel" else "Contreplaqué de peuplier de 18"
        caisson = (f"{nom} : deux côtés, un fond entre les côtés, deux traverses de {cote(TRAV)} en haut (avant et arrière) à "
                   "la place d'un plafond, puisque le dessus couvre tout. Il ne bouge pas avec les saisons.")
        chants = ("Chaque pièce garde devant un chant d'usine de sa tablette : rien à plaquer." if v["caisson"] == "mel" else
                  "Les chants vus devant sont poncés et huilés (ou plaqués).")
    boites = {"mel": "mélaminé blanc", "C18": "chêne", "CP18": "contreplaqué"}[v["caisson"]]
    if w["seul"]:
        sur = (f"<p>Une seule pièce de {cote(L)} × {cote(P)}, refendue dans le plan de travail en chêne lamellé de "
               f"{cote(g['ep_d'])} : pas de joint. Elle couvre les trois caissons et le haut des façades, à fleur devant, fixée "
               f"par-dessous à travers les traverses, {lettre(4)} vis à rondelle par caisson : le bois massif bouge de 3 à 6 mm dans sa "
               "largeur avec les saisons ; les trous de l'arrière sont allongés pour le laisser glisser. Huilée sur les deux faces pour qu'elle ne se cintre pas. "
               "Elle se porte à deux et passe à part dans le couloir.</p>")
    elif not w["chene"]:
        sur = (f"<p>{lettre(N).capitalize()} pièces de mélaminé décor chêne de {cote(g['ep_d'])}, une par caisson "
               f"({cote(g['W'][0])} × {cote(P)}), posées bord à bord : les deux joints tombent au droit des jonctions des "
               "caissons. Chaque pièce couvre son caisson et le haut de ses façades, fixée par-dessous à travers les traverses, "
               f"{lettre(4)} vis à rondelle. Deux tourillons Ø 8 non collés par joint les gardent affleurantes.</p>")
    else:
        sur = ""
    dessus_60 = ("dans toute la largeur des tablettes de 60 : leurs chants d'usine font le devant et l'arrière"
                 if P >= FORMATS["C18"]["l"] else "refendues dans des tablettes de 60")
    return (
        "<h2>Construction</h2>"
        "<h3>Trois caissons plutôt qu'un</h3>"
        f"<p>Un caisson d'une pièce de {cote(L)} ne passe pas facilement le couloir{long}. Trois caissons de "
        f"{cote(g['W'][0])}, un par module, se montent à plat, se portent à deux mains et se lient sur place par "
        f"{lettre(4)} vis de liaison par jonction (Ø 5, à travers les deux côtés). La jonction fait {cote(2 * EP)} "
        "d'épaisseur : on ne la voit pas, elle tombe dans le jeu entre façades.</p>"
        "<h3>Caisson</h3>"
        f"<p>{caisson} "
        "Assemblage collé et vissé (vis bois 4 × 50, avant-trous Ø 3) ; les têtes sont cachées par le caisson voisin "
        f"ou le dessus. Les deux bouts se voient ({cote(NORD)} libres de chaque côté) : le côté nord de M1 et le côté "
        f"sud de M3 (joues{'' if w['tout_chene'] else ', en ' + w['facade']}) sont assemblés par tourillons et colle, sans vis "
        f"apparente. {chants} Dos en fibres dures de {cote(DOS)} vissé en applique tous les 15 cm : "
        "il met le caisson d'équerre et le raidit.</p>"
        "<h3>Dessus</h3>"
        + (sur or f"<p>{lettre(N).capitalize()} pièces de chêne de {cote(g['ep_d'])}, une par caisson ({cote(g['W'][0])} × "
        f"{cote(P)}, {dessus_60}), posées bord à bord : les deux joints tombent au droit des jonctions des caissons, "
        f"dans l'alignement des jeux entre façades. Un dessus d'une pièce de {cote(L)} n'existe en chêne fin qu'en "
        "plan de travail : 36 (variante F) ou 25 sur commande. Chaque pièce couvre son caisson et le haut de ses "
        f"façades, à fleur devant, fixée par-dessous à travers les traverses, {lettre(4)} vis à rondelle : le bois massif bouge "
        "de 3 à 6 mm dans sa largeur avec les saisons ; les trous de l'arrière sont allongés pour le laisser glisser. Les pieds réglés au niveau mettent les "
        "trois dessus dans le même plan ; deux tourillons Ø 8 non collés par joint les gardent affleurants. Huilés sur "
        "les deux faces pour qu'ils ne se cintrent pas.</p>")
        + f"<h3>Socle : {_pieds(g)} pieds réglables</h3>"
        f"<p>Pieds carrés en aluminium noir mat de {cote(PIED)}, hauts de {cote(ZP)}, platine de {cote(PLATINE[0])} × {cote(PLATINE[1])} vissée sous "
        "les fonds, vérin de 0 à 15 mm pour rattraper le carrelage. Quatre par caisson, leur milieu à "
        f"{cote(PIED_BOUT)} de ses bouts, à {cote(PIEDS_X[0])} du mur et à {cote(DOS + PC - PIEDS_X[1])} du nu du caisson : chaque caisson tient "
        "sur ses propres pieds et la platine est toute sous le fond. Meuble plein, le pied le plus chargé porte environ "
        f"{max(charges_pieds(ch['m']).values()):.0f} kg ; le vendeur en admet {PIED_KG}, sans dire si le vérin sorti change ce chiffre.</p>"
        "<h3>Portes</h3>"
        f"<p>{w['facade'].capitalize()} de 18, fil vertical, {lettre(2)} charnières invisibles Ø 35 à 110° en applique par porte, "
        "réglables en trois directions. Ouverture par poussoir à aimant (pas de poignée) : il faut des charnières sans ressort, car une "
        "charnière ordinaire refermerait la porte ; c'est l'aimant qui la retient. Le poussoir se déclenche après 1,4 mm : "
        f"il reste {cote(RECUL * 10)} mm libres derrière chaque façade, sans tampon. Entre deux portes, {cote(JEU_PORTES * 10)} mm : le chêne gonfle en "
        "été. Garder les tablettes deux semaines dans le salon avant de couper. Avec "
        f"{cote(NORD)} entre la joue nord et le mur, la porte nord toucherait le mur vers {angle}° : assez pour se passer de "
        f"fileur, et une butée vissée au mur l'arrête à {bute}°. Elle appuie aux deux tiers de la porte, là où le choc tire "
        f"le moins sur les charnières. Ouvertes, les portes de M1 prennent {cote(porte_m1)} des {cote(CANAPE['x0'] - P)} de l'allée.</p>"
        "<h3>Tiroirs</h3>"
        f"<p>Trois façades de {cote(tiroir['z1'] - g['za'])} de haut, boîtes en {boites} de 18 (hauteur "
        f"{cote(H_BOITE)}, profondeur {cote(COULISSE)}, fond en fibres dures vissé dessous), coulisses à billes de "
        f"{cote(COULISSE * 10)} à sortie totale et ouverture par pression, 35 kg par paire : les couverts d'une "
        "famille (5 kg avec le range-couverts) et le linge de table y tiennent sans peine. La façade se visse par "
        "l'intérieur de la boîte une fois les jeux réglés. Appuyer au milieu de la façade : large, elle peut ne déclencher qu'un "
        "côté si on appuie au bord. Pour des couverts lourds, un fond en contreplaqué de 5 au moins remplace les fibres dures.</p>"
        "<h3>Étagères</h3>"
        f"<p>{boites.capitalize()} de 18, {cote(PROF_ETAGERE)} de profondeur ("
        f"{'refendues dans des tablettes de 60, ' if v['caisson'] != 'CP18' else ''}{cote(PC - PROF_ETAGERE)} en retrait des portes), sur taquets Ø 5 dans des rangées de trous tous les 3,2 "
        "cm : elles se déplacent. Les vinyles, lourds, restent sur le fond ; l'étagère de M1 ne porte que jeux et "
        "albums. Les trous évitent la hauteur des embases de charnières.</p>"
        "<h3>Fixation au mur</h3>"
        "<p>Une équerre acier par caisson, sous la traverse arrière, vissée dans la cloison à travers le dos : un "
        "tiroir sorti chargé ne doit pas faire basculer le meuble. La cloison (cellier, WC) n'est pas connue : "
        "chevilles Molly si c'est de la plaque de plâtre, chevilles nylon si c'est du carreau de plâtre ou de la "
        f"brique. Les pieds restent à {cote(PIEDS_X[0])} du mur : une plinthe de moins de "
        f"{cote(PIEDS_X[0] - PIED / 2)} d'épaisseur passe derrière, sous les platines.</p>"
        "<h3>Finition</h3>"
        + ("<p>Rien à huiler. Le chant décor chêne se colle au fer sur les bords coupés des façades, des joues et des dessus. Le "
           "mélaminé se nettoie à l'éponge, mais une rayure ne se ponce pas.</p>" if not w["chene"] else
        f"<p>Huile dure incolore sur tout le {'chêne, dedans compris' if w['tout_chene'] else 'chêne' if v['caisson'] == 'mel' else 'chêne et le contreplaqué, dedans compris'} ({cote(ch['c']['bois_m2'], 1)} m² de panneaux, "
        f"{cote(ch['c']['bois_m2'] * 2, 1)} m² de faces), deux couches, une fois les caissons et les boîtes collés, ponçage 120, "
        "180, puis 240 entre les couches. "
        f"{'Le dessus se ravive' if w['seul'] else 'Les dessus se ravivent'} d'une couche quand {'il a' if w['seul'] else 'ils ont'} soif. "
        + ("L'intérieur blanc se nettoie à l'éponge.</p>" if v["caisson"] == "mel" else
           "L'intérieur huilé se nettoie à l'éponge à peine humide ; une huile spéciale plan de travail (contact alimentaire) va "
           "mieux dans le module des assiettes et des verres.</p>")))


# ------------------------------------------------------------------ matériaux
def _materiaux(chs, ici=""):
    a = next(c for c in chs if c["v"].get("retenu"))
    lignes = []
    for ch in chs:
        v = ch["v"]
        cais = "mélaminé blanc" if v["caisson"] == "mel" else FORMATS[v["caisson"]]["court"]
        des = (f'{FORMATS["PT36"]["court"]}, une pièce' if v["dessus"][1] == 1
               else f'{FORMATS[v["facade"]]["court"]}, {v["dessus"][1]} pièces')
        ecart = ch["total"] - a["total"]
        lignes.append(f'<tr><td><b>{v["cle"]}</b>{" retenu" if v.get("retenu") else ""}{" (cette page)" if v["cle"] == ici else ""}</td>'
                      f'<td>{escape(v["nom"])}</td><td>{escape(cais)}</td>'
                      f'<td>{escape(FORMATS[v["facade"]]["court"])}</td><td>{escape(des)}</td>'
                      f'<td class="num">{prix(ch["total"])}</td>'
                      f'<td class="num">{"—" if v.get("retenu") else ("+" if ecart > 0 else "−") + prix(abs(ecart))}</td>'
                      "</tr>")
    b = next(ch for ch in chs if ch["v"]["cle"] == "B")
    f_ = next(ch for ch in chs if ch["v"]["cle"] == "F")
    minces = ", ".join(c["v"]["cle"] for c in chs if c["v"]["dessus"][0] < 3)
    c18 = FORMATS["C18"]["prix"]
    entete = ('<th>Variante</th><th>Composition</th><th>Caisson</th><th>Façades</th><th>Dessus</th>'
              '<th class="num">Total TTC</th><th class="num">Écart</th>')
    return (
        "<h2>Matériaux</h2>"
        f'<p><b>Retenu ({a["v"]["cle"]})</b> : tout en chêne massif de 18, caissons, étagères et boîtes de tiroir '
        "compris, et un dessus de 18 en trois pièces plutôt que le plan de travail de 36, jugé trop épais. Le meuble "
        "ouvert est aussi chaud que fermé, et il n'y a qu'une matière à acheter, couper et huiler. Le chêne est du "
        "lamellé-collé massif (lames collées sur chant), pas du placage : il se ponce, s'huile et se répare.</p>"
        + _tableau(entete, "".join(lignes))
        + note_source("Chaque total est recalculé avec la même quincaillerie et sa propre découpe (nombre de tablettes "
                      f"ou de plaques). Avec un dessus de 1,8 ({minces}), le caisson et les façades gagnent 1,8 de "
                      f"haut : la hauteur totale reste {cote(Z1)}.")
        + "<ul>"
        f"<li><b>A et B, intérieur en mélaminé blanc</b> : le chêne seulement où il se voit (façades, dessus, joues). "
        f"B (même dessus de 18 en trois pièces) coûte {prix(a['total'] - b['total'])} de moins que {a['v']['cle']} ; "
        "un intérieur blanc éclaire la vaisselle mais fait cuisine.</li>"
        f"<li><b>F, dessus d'une pièce de 36</b> : pas de joint, mais {prix(f_['total'] - a['total'])} de plus et un "
        "plateau deux fois plus épais que les façades.</li>"
        "<li><b>D, contreplaqué</b> : caisson plus léger et plus raide que le mélaminé, chants de contreplaqué "
        "apparents (à huiler ou plaquer). Le contreplaqué de feuillus de 12 de Castorama (244 × 122, 84,90 €) est trop "
        "mince pour les coupelles de charnières (12 à 13 mm de profondeur).</li>"
        "<li><b>E, tout mélaminé</b> : le moins cher, mais un décor chêne imprimé, des chants à plaquer partout et un "
        "dessus qui ne se ponce pas.</li>"
        f'<li>Autres dessus d\'une pièce : Leroy Merlin vend un <a href="{LM_PT25}">plan chêne massif pleines lames '
        "300 × 80 × 2,5</a> (385,19 € en promotion, livré en 8 jours, relevé en ligne), "
        f"{prix(385.19 - c18 * 2)} de plus environ que les tablettes des trois dessus ; Castorama un plan de "
        f'300 × 62 × 4 (<a href="{CASTO_PT}">GoodHome</a>, 299,90 € hors promotion), plus épais encore ; les plans de '
        f"250 × 65 × 2,6 en chêne lamellé, d'une pièce, couvrent les {cote(L)} : 99 € chez Castorama "
        f'(<a href="{CASTO_PT26}">fiche</a>, en rupture le 30/10/2026), 109 € chez Leroy Merlin '
        f'(<a href="{LM_PT26}">fiche</a>), moins que deux tablettes ({prix(2 * c18)}) mais 2,6 d\'épaisseur au lieu '
        f'de 1,8. Pour des façades de 20 (l\'épaisseur du modèle), Leroy Merlin vend une <a href="{LM_T20}">tablette '
        "chêne pleine lame 250 × 60 × 2</a> à 119 €.</li>"
        "</ul>")


# ------------------------------------------------------------------ comparaison avec IKEA STOCKHOLM
def _lignes(lignes):
    return "".join(f'<tr><td>{escape(a)}</td><td>{escape(b)}</td><td>{escape(c)}</td><td class="num">{escape(d)}</td>'
                   "</tr>" for a, b, c, d in lignes)


def matiere_ecrite(v):
    w = mots(v)
    if w["tout_chene"]:
        return "chêne massif de 18, huilé" + (", dessus de 36" if w["seul"] else "")
    return f"{w['caisson']} dedans, {w['facade']} dehors"


def _comparaison(ch):
    from meubles.etageres import MONTANTS
    g, S = ch["g"], STOCKHOLM
    vol = volume_utile(g)
    vs = math.prod(S["interieur"]) / 1000
    lt = NORD * 2 + L
    lignes = [("Longueur", cote(L), cote(S["l"]), f"{'+' if L > S['l'] else '−'}{cote(abs(L - S['l']))}"),
              ("Profondeur", cote(P), cote(S["p"]), f"+{cote(P - S['p'])}"),
              ("Hauteur", cote(Z1), cote(S["h"]), f"−{cote(S['h'] - Z1)}"),
              ("Surface du dessus", f"{cote(L * P / 1e4, 2)} m²", f"{cote(S['l'] * S['p'] / 1e4, 2)} m²",
               f"× {cote(L * P / (S['l'] * S['p']), 1)}"),
              ("Volume intérieur", f"{vol:.0f} L", f"≈ {vs:.0f} L (estimé)", f"× {cote(vol / vs, 1)}"),
              ("Rangement", f"4 portes, 3 tiroirs, {len(g['etageres'])} étagères", S["contenu"], ""),
              ("Matière", matiere_ecrite(ch["v"]), S["materiau"], ""),
              ("Place sur le mur", f"{cote(NORD)} libres à chaque bout",
               f"{cote((lt - S['l']) / 2)} libres à chaque bout (centré)", ""),
              ("Prix", f"{prix(ch['total'])} de matériaux, à construire", f"{prix(S['prix'])}, à monter",
               ("+" if ch["total"] > S["prix"] else "−") + prix(abs(ch["total"] - S["prix"]))),
              ("Prix au litre", f"{prix(ch['total'] / vol)}", f"≈ {prix(S['prix'] / vs)}", "")]
    alt = (f"À la même échelle sur le mur ouest ({cote(lt)} entre le mur nord et le cadre du passage), les deux "
           "meubles centrés. Tiretés : jonctions des trois caissons.")
    entete = f'<th></th><th>Cette enfilade</th><th>{escape(S["nom"])}</th><th class="num">Écart</th>'
    return (
        "<h2>Comparaison avec IKEA STOCKHOLM</h2>"
        f'<p>Le buffet <a href="{S["url_fr"]}">STOCKHOLM 2025</a> en chêne plaqué ({prix(S["prix"])} sur la '
        f'<a href="{S["url"]}">fiche IKEA Belgique</a>, prix France non lu) est la référence du genre : même esprit, '
        "sans poignée, sur pieds.</p>"
        f'<figure class="schema">{comparaison_svg(g, alt)}</figure>'
        + _tableau(entete, _lignes(lignes))
        + note_source(f"STOCKHOLM : cotes hors tout et intérieur des tiroirs ({cote(S['tiroir'][0])} × "
                      f"{cote(S['tiroir'][1])}) d'après la fiche IKEA, charges de {S['charges']}. IKEA ne donne pas "
                      "les cotes intérieures : le volume est estimé avec des panneaux de 1,8 (deux côtés, une "
                      "séparation, dessus et fond), 4 de dos et 12 de pieds, soit "
                      f"{' × '.join(cote(v, 1) for v in S['interieur'])} utiles. Volume de l'enfilade : comme dans "
                      "« Le meuble », sous les traverses.")
        + "<ul>"
        f"<li>Sur ce mur, un STOCKHOLM laisse {cote(lt - S['l'])} vides ; deux ({cote(2 * S['l'])}) ne tiennent "
        "pas.</li>"
        f"<li>L'enfilade range environ {cote(vol / vs, 1)} fois plus, pour {prix(abs(ch['total'] - S['prix']))} de "
        f"{'plus' if ch['total'] > S['prix'] else 'moins'} en matériaux, deux week-ends de travail et l'outillage. "
        + ("Elle est en chêne massif" if mots(ch["v"])["tout_chene"] else "Ce qui se voit est en chêne massif"
           if mots(ch["v"])["chene"] else "Elle est en mélaminé (ne se ponce pas)")
        + (" (se ponce, se répare)" if mots(ch["v"])["chene"] else "") + ", le STOCKHOLM en placage.</li>"
        f"<li>Elle est un peu plus basse ({cote(Z1)} contre {cote(S['h'])}) et plus profonde ({cote(P)} contre "
        f"{cote(S['p'])}) : à hauteur égale des étagères au-dessus, elle laisse {cote(MONTANTS['z0'] - Z1)} sous les "
        f"montants, le STOCKHOLM {cote(MONTANTS['z0'] - S['h'])}.</li>"
        "</ul>")


# ------------------------------------------------------------------ comparaison avec trois METOD 80
def _metod(ch):
    from pieces.salon.amenagement.document import ALLEE_ENFILADE
    from meubles.etageres import MONTANTS
    g, Mx, Mt, w = ch["g"], METOD_MIXTE, METOD, mots(ch["v"])
    vol = volume_utile(g)
    interieur = (80 - 2 * 1.8, 57.5, 80 - 2 * 1.8)   # tablette UTRUSTA 76,4 × 57,5 ; côtés, fond et dessus de 1,8
    vm = 3 * math.prod(interieur) / 1000
    lt = NORD * 2 + L

    def ecart(v):
        return f"{'+' if v > 0 else '−'}{cote(abs(v))}" if v else "="

    def plus_moins(v, ref):
        return "plus" if v > ref else "moins"

    autres = [(Mx["nom"], Mx["l"], Mx["p"], Mx["h"], METOD_CAISSON["pieds"], True, [NORD + 80, NORD + 160])]
    lignes = [("Longueur", cote(L), f"{cote(Mx['l'])} (joues de {cote(Mx['joue'])} aux bouts)",
               ecart(round(Mx["l"] - L, 1))),
              ("Profondeur", cote(P),
               f"{cote(Mx['p'])} (caisson {cote(METOD_CAISSON['prof'])} sans rail, façade {cote(Mx['facade'])})",
               ecart(round(Mx["p"] - P, 1))),
              ("Hauteur", cote(Z1),
               f"{cote(Mx['h'])} (pieds {cote(METOD_CAISSON['pieds'])}, caisson {cote(METOD_CAISSON['h'])}, plan "
               f"{cote(Mx['dessus'])})", ecart(round(Mx["h"] - Z1, 1))),
              ("Volume intérieur", f"{vol:.0f} L", f"≈ {vm:.0f} L", f"× {cote(vm / vol, 2)}"),
              ("Rangement", f"4 portes, 3 tiroirs, {len(g['etageres'])} étagères",
               "4 portes, 3 tiroirs, 4 tablettes (2 par caisson)", ""),
              ("Ce qui se voit", "chêne massif, huilé" if w["chene"] and w["seul"] else "chêne massif de 18, huilé" if w["chene"]
               else "mélaminé décor chêne",
               "chêne massif huilé (façades, joues, plan), plinthe anthracite", ""),
              ("Intérieur", "chêne massif" if w["tout_chene"] else w["caisson"], "aggloméré mélaminé noir-gris, tiroirs en acier gris foncé", ""),
              ("Pieds", f"{_pieds(g)} pieds acier noir de {cote(ZP)}",
               f"12 pieds plastique de {cote(METOD_CAISSON['pieds'])} derrière une plinthe", ""),
              ("Travail", "deux week-ends, outillage", "montage IKEA, découpe et huile du chêne, perçage des charnières",
               ""),
              ("Prix", prix(ch["total"]), prix(Mx["total"]),
               f"{'+' if Mx['total'] > ch['total'] else '−'}{prix(abs(Mx['total'] - ch['total']))}")]
    postes = [("Caissons, tablettes", "METOD noir-gris", "les mêmes, achetés nus",
               "les pièces du système : perçages, pieds et tiroirs METOD s'y montent sans adaptation"),
              ("Tiroirs", "KNIVSHULT, coulisses amorties", "les mêmes",
               "55 à 70 € le tiroir, coulisses amorties comprises ; un tiroir maison demande caisson, coulisses et "
               "réglages"),
              ("Plan", f"VRENA chêne plaqué sur aggloméré 2,8, {prix(VRENA)}",
               f"chêne massif lamellé 2,6 Leroy Merlin, {prix(109)} brut", "massif (se ponce, se répare), plus mince, "
               "moitié prix ; à huiler"),
              ("Façades", "NICKEBO anthracite, film plastique sur aggloméré",
               "chêne massif de 18, débitées dans les tablettes Weldom",
               "les façades de l'enfilade ; un choc se ponce ; coupelles de charnière à percer"),
              ("Bouts", "côtés du caisson noir-gris", f"joues de chêne de {cote(Mx['joue'])}, du sol au plan",
               "le meuble se lit en chêne, pas en caisson de cuisine"),
              ("Charnières", "110° avec amortisseur (dans les combinaisons)", "UTRUSTA 95° sans amortisseur",
               "avec des poussoirs, l'amortisseur freine la poussée"),
              ("Pieds, plinthe, poussoirs", "METOD, FÖRBÄTTRA, UTRUSTA, KNIVSHULT", "les mêmes",
               "5 € la paire de pieds ; plinthe sur le devant seulement, les joues ferment les bouts")]
    choix = "".join(f"<tr><td>{escape(a)}</td><td>{escape(b)}</td><td>{escape(c)}</td><td>{escape(d)}</td></tr>"
                    for a, b, c, d in postes)
    achats = "".join(
        f'<tr><td>{escape(x["nom"])}<br><small>{escape(x["note"])}</small></td><td>{escape(x["ou"])}</td>'
        f'<td>{escape(x["ref"])}</td><td class="num">{x["q"]}</td><td class="num">{prix(x["pu"])}</td>'
        f'<td>{x["st"]}</td><td>{lien(x["url"], "fiche") if x["url"] else "—"}</td>'
        f'<td class="num">{prix(x["q"] * x["pu"])}</td></tr>' for x in Mx["postes"])
    achats += f'<tr class="total"><td colspan="7">Total TTC</td><td class="num">{prix(Mx["total"])}</td></tr>'
    totaux = [("Tout IKEA : noir-gris, façades NICKEBO anthracite, plan VRENA", Mt["total"]),
              ("IKEA, sauf le plan en chêne massif Leroy Merlin", METOD_PLAN_LM),
              ("Mixte : IKEA dedans, chêne massif dehors (façades, joues, plan)", Mx["total"]),
              ("Cette enfilade (variante retenue)" if ch["v"] is RETENUE else f"Cette enfilade (composition {ch['v']['cle']})",
               ch["total"])]
    tot = "".join(f'<tr><td>{escape(n)}</td><td class="num">{prix(v)}</td><td class="num">'
                  f'{(("+" if v > ch["total"] else "−") + prix(abs(v - ch["total"]))) if v != ch["total"] else "—"}'
                  "</td></tr>" for n, v in totaux)
    noirs = "".join(f'<tr><td>{lien(IKEA_FR + u, n)}</td><td>{escape(d)}</td><td class="num">{prix(pu)}</td></tr>'
                    for n, pu, d, u in NOIRS)
    alt = (f"À la même échelle sur le mur ouest ({cote(lt)}), centrés. METOD sur plinthe anthracite de "
           f"{cote(METOD_CAISSON['pieds'])}, joues et plan de chêne. Tiretés : jonctions des caissons.")
    return (
        "<h2>Comparaison avec trois METOD 80</h2>"
        "<p>Le même meuble sur trois caissons de cuisine IKEA METOD de 80 × 60 × 80, deux à portes (M1, M3) et un à "
        "trois tiroirs (M2), comme l'enfilade. Chaque poste est pris là où il vaut le mieux pour son prix : chez IKEA "
        "ce qui fait le système (caissons, tiroirs, charnières, poussoirs, pieds), ailleurs ce qui se voit (plan en "
        "chêne massif chez Leroy Merlin, façades et joues dans les tablettes de chêne de Weldom). Prix relevés en "
        f"ligne le {METOD_RELEVE}.</p>"
        f'<figure class="schema">{comparaison_svg(g, alt, autres)}</figure>'
        + _tableau(f'<th></th><th>Cette enfilade</th><th>{escape(Mx["nom"])}</th><th class="num">Écart</th>',
                   _lignes(lignes))
        + "<h3>Poste par poste</h3>"
        + _tableau("<th>Poste</th><th>Tout IKEA</th><th>Mixte</th><th>Pourquoi</th>", choix)
        + _tableau('<th>Composition</th><th class="num">Total TTC</th><th class="num">Écart avec l\'enfilade</th>', tot)
        + "<h3>Achats de la composition mixte</h3>"
        + _tableau('<th>Poste</th><th>Où</th><th>Réf.</th><th class="num">Qté</th><th class="num">Prix unit.</th>'
                   '<th>Prix</th><th>Source</th><th class="num">Total</th>', achats)
        + note_source(f"Façades aux cotes IKEA ({cote(80 - JEU_METOD)} × {cote(40 - JEU_METOD)} pour une porte de "
                      f"40 × 80, faces de {cote(80 - JEU_METOD)} × {cote(20 - JEU_METOD)} et {cote(80 - JEU_METOD)} × "
                      f"{cote(40 - JEU_METOD)}), à vérifier sur la notice METOD. Dans chaque tablette de 200 × 60 : "
                      "deux pièces de 80 de long, chacune de 40 et de 20 de large. Joues de 60 : elles s'arrêtent à "
                      f"{cote(round(Mx['p'] - 60, 1))} du mur. Volume METOD : intérieur du caisson "
                      f"({' × '.join(cote(v) for v in interieur)}, d'après la tablette UTRUSTA et des panneaux de "
                      "1,8) ; tiroirs non déduits, comme pour l'enfilade.")
        + "<ul>"
        f"<li>Le plan VRENA est le plus mauvais poste du tout IKEA : {prix(VRENA)} pour un placage de chêne sur "
        f'aggloméré. Le <a href="{LM_PT26}">plan brut en chêne lamellé 250 × 65 × 2,6</a> de Leroy Merlin, vendu par '
        f"l'enseigne et disponible dans la plupart de ses magasins, coûte {prix(109)}, d'une pièce, en massif. Ce "
        f"seul changement fait passer le tout IKEA à {prix(METOD_PLAN_LM)}. Castorama a le même format à 99 € "
        f'(<a href="{CASTO_PT26}">fiche</a>), mais en rupture à Marseille St-Loup et en livraison le '
        f"{METOD_RELEVE}.</li>"
        f"<li>Passer des façades NICKEBO aux façades et joues en chêne coûte {prix(abs(Mx['total'] - METOD_PLAN_LM))} "
        f"de {plus_moins(Mx['total'], METOD_PLAN_LM)} (tablettes, huile, charnières et tablettes UTRUSTA achetées à "
        "part), pour un meuble qui se lit en chêne comme l'enfilade. Ce qui reste IKEA ne se voit qu'ouvert : "
        "mélaminé noir-gris et tiroirs en acier gris foncé"
        f"{', au lieu du chêne partout' if w['tout_chene'] else ''}.</li>"
        f"<li>Prix : le mixte coûte {prix(Mx['total'])}, {prix(abs(Mx['total'] - ch['total']))} de "
        f"{plus_moins(Mx['total'], ch['total'])} que l'enfilade, et range environ {cote(vm / vol, 2)} fois plus. Ce "
        "qu'on gagne : les caissons et les tiroirs tout faits, les plus longs à fabriquer. Il reste une journée de "
        "montage, la découpe de neuf pièces de chêne (scie circulaire ou découpe en magasin) et la recoupe du plan, "
        "l'huile et huit coupelles de Ø 35 à percer (mèche Forstner avec butée, dans l'outillage de l'enfilade).</li>"
        f"<li>Hauteur : {cote(Mx['h'])} au lieu de {cote(Z1)}. Il reste {cote(round(MONTANTS['z0'] - Mx['h'], 1))} "
        f"sous les montants des étagères au lieu de {cote(MONTANTS['z0'] - Z1)}. Le plan de 2,6 est plus mince que le "
        "VRENA (2,8) et que le plan de 3,6 jugé trop épais"
        f"{'' if w['seul'] else ', mais plus épais que les dessus de 1,8 de cette enfilade'}.</li>"
        f"<li>Profondeur : {cote(Mx['p'])}, {cote(round(Mx['p'] - P, 1))} de plus que l'enfilade dans l'allée de "
        f"{ALLEE_ENFILADE}. Sans rail de suspension, une équerre par caisson le tient au mur.</li>"
        "<li>Pour un meuble noir, on garde les façades IKEA. Le noir lisse n'existe qu'en anthracite mat ; le vrai "
        "noir seulement en portes à cadre (porte 40 × 80, ikea.com/fr) :</li>"
        "</ul>"
        + _tableau('<th>Porte 40 × 80</th><th>Aspect</th><th class="num">Prix</th>', noirs)
        + note_source("À vérifier en magasin : les charnières UTRUSTA de 95° sur une porte de 1,8 (les portes IKEA font "
                      "1,6) ; le contenu d'un jeu de poussoirs KNIVSHULT ; la fixation des faces de chêne sur les "
                      "tiroirs KNIVSHULT ; la teinte du caisson noir-gris dans les jeux entre façades."))


# ------------------------------------------------------------------ points à valider
def _points(ch, chs):
    f_ = next(c for c in chs if c["v"]["cle"] == "F")
    g, v, w = ch["g"], ch["v"], mots(ch["v"])
    tablettes = {k: sum(li["q"] for li in ch["lignes"] if li["poste"] == FORMATS[k]["nom"]) for k in FORMATS}
    bois = ([f"{lettre(tablettes['C18'])} tablettes de chêne 200 × 60"] if w["chene"] else [])
    if v["caisson"] == "mel":
        bois.append(f"{lettre(sum(tablettes[k] for k in MELAMINE))} tablettes mélaminées blanches")
    ecart = f_["total"] - ch["total"]
    dessus = ([f"Dessus d'une pièce de {cote(g['ep_d'])}, jugé trop épais pour la composition retenue ; livré en 300 × 65, il "
               "se recoupe avant d'entrer dans le couloir."] if w["seul"] else
              [f"Dessus de {cote(g['ep_d'])} en trois pièces, deux joints au droit des jonctions ; d'une pièce, il faudrait "
               f"le plan de 3,6 (variante F, {prix(abs(ecart))} de {'plus' if ecart > 0 else 'moins'}) ou celui de 2,5 livré "
               "par Leroy Merlin."] if w["chene"] else
              [f"Dessus de {cote(g['ep_d'])} en trois pièces de mélaminé, deux joints au droit des jonctions, chants à coller."])
    p1 = [fc for fc in g["facades"] if fc["k"] == 0][0]
    p3 = [fc for fc in g["facades"] if fc["type"] == "porte"][-1]
    return [
        *dessus,
        f"Les façades s'arrêtent sous le dessus, à {cote(g['zb'])} (le modèle les montre jusqu'à {cote(Z1 - 0.2)}).",
        *(["Intérieur en chêne huilé plutôt qu'en mélaminé : choisir une huile pour contact alimentaire pour le module de "
           "la vaisselle."] if w["tout_chene"] else []),
        f"Meuble centré sur le mur, {cote(NORD)} libres à chaque bout (à garder libres ou pour un pied de lampe fin "
        f"côté passage) ; portes de {cote(p1['y1'] - p1['y0'])}.",
        "Décidé le 22/12/2026 : ouverture par pression, coulisses Hettich, et achats en ligne pour les pieds, les charnières, les "
        "poussoirs et les coulisses.",
        f"Pieds : demander au vendeur si les {PIED_KG} kg valent vérin sorti, et comparer la place des trous de la platine.",
        "Coulisses Hettich sur un tiroir plus large que profond : la fiche n'en dit rien ; essayer un tiroir avant de "
        "percer les autres.",
        *([f"Chêne massif de 18 pour des portes de {cote(p3['z1'] - p3['z0'], 0)} × {cote(p3['y1'] - p3['y0'], 0)}"
           + ("" if w["seul"] else f" et des dessus de {cote(g['W'][0], 0)} × {cote(P)}")
           + " : risque de léger tuilage ; choisir des tablettes bien planes, huiler les deux faces pareil."] if w["chene"] else []),
        "Nature de la cloison ouest (chevilles), hauteur et épaisseur de la plinthe derrière le meuble.",
        f"Service de découpe des tablettes chez Weldom à confirmer, et {' et '.join(bois)} en stock.",
        f"Butée de la porte nord ({cote(BUTEE['couches'] * EP + TAMPON)} de saillie) : maison, réglable avec une cale. Le jour de "
        f"{cote(NORD)} est calculé, pas mesuré : le vérifier avant de percer le mur nord.",
        "Embases de charnière : la distance 0 est à confirmer par l'essai sur chute (recouvrement et jeu derrière la porte).",
        "Table ouverte rangée debout dans l'allée devant M1 : elle bloque alors les portes de M1.",
        f"Dos en fibres dures brut (brun) visible à l'intérieur, à côté du {w['caisson']} : contreplaqué chêne de 3 ou 4 mm plus "
        "cher, à chiffrer si le brun dérange.",
    ]


# ------------------------------------------------------------------ METOD mixte : sa page
PT26 = dict(nom="Plan de travail brut chêne lamellé 250 × 65 × 2,6", court="plan chêne 26", L=250, l=65, ep=2.6, prix=109,
            ref="82582160", mag="lm", statut="relevé", url=LM_PT26, bois=True, matiere="chene")


def metod_3d():
    """La composition METOD mixte : caissons IKEA (cotes hors tout de la fiche, panneaux de 1,8), façades, joues et plan
    de chêne. Seul le chêne se débite ici ; les achats sont dans METOD_MIXTE."""
    x1, z0, h = METOD_CAISSON["prof"], METOD_CAISSON["pieds"], METOD_CAISSON["h"]
    xf, e, j = METOD_MIXTE["p"], 1.8, JEU_METOD / 2
    ps, mobiles = [], []

    def add(nom, x, y, z, matiere="noir_gris", mobile="", bois=("", "", "y", "", "")):
        piece, groupe, fil, panneau, note = bois             # une pièce de chêne à couper ; sinon, une pièce IKEA
        ps.append(Planche(piece or nom, nom, nom[:2] if nom[0] == "M" else "", x, y, z, fil, groupe, panneau, matiere, note, mobile))

    for k in range(3):
        m, y0, y1 = f"M{k + 1}", k * 80, (k + 1) * 80
        add(f"{m} côté nord", (0, x1), (y0, y0 + e), (z0, z0 + h))
        add(f"{m} côté sud", (0, x1), (y1 - e, y1), (z0, z0 + h))
        add(f"{m} fond", (0, x1), (y0 + e, y1 - e), (z0, z0 + e))
        add(f"{m} dos", (0, 0.4), (y0 + e, y1 - e), (z0 + e, z0 + h))
        if k == 1:
            for i, (a, b) in enumerate(((0, 40), (40, 60), (60, 80))):
                nom = f"{m} tiroir {i + 1}"
                mobiles.append(Tiroir(nom, 50))
                add(f"{nom} face", (x1, xf), (y0 + j, y1 - j), (z0 + a + j, z0 + b - j), "chene_v", nom,
                    ("Face de tiroir", "facade", "y", "C18", "fil horizontal"))
                add(f"{nom} boîte", (3, x1), (y0 + 4, y1 - 4), (z0 + a + 3, z0 + a + 14), "acier", nom)
            continue
        for i in range(2):
            add(f"{m} tablette {i + 1}", (0.4, 57.9), (y0 + e, y1 - e), (z0 + 27 * (i + 1), z0 + 27 * (i + 1) + e))
            nom, ya, yb = f"{m} porte {i + 1}", y0 + 40 * i + j, y0 + 40 * (i + 1) - j
            mobiles.append(Porte(nom, xf - e / 2, ya - e / 2 if i == 0 else yb + e / 2, 1 if i == 0 else -1, 95))
            add(nom, (x1, xf), (ya, yb), (z0 + j, z0 + h - j), "chene_v", nom,
                ("Porte", "facade", "z", "C18", "fil vertical, coupelles Ø 35 à percer"))
    z, joue = z0 + h, ("Joue", "facade", "z", "C18", "fil vertical, du sol au plan")
    add("joue nord", (xf - 60, xf), (-EP, 0), (0, z), "chene", bois=joue)
    add("joue sud", (xf - 60, xf), (240, 240 + EP), (0, z), "chene", bois=joue)
    add("plan de travail", (0, xf), (-EP, 240 + EP), (z, z + METOD_MIXTE["dessus"]), "chene",
        bois=("Plan de travail", "dessus", "y", "PT26", "d'une pièce"))
    add("plinthe", (x1 - 6, x1 - 4), (0, 240), (0, z0), "noir")
    cotes = Cotes()
    cotes("Profondeur du caisson METOD sans rail", METOD_CAISSON["prof"], "fiche", "caisson 80 × 60 × 80",
          url=METOD_MIXTE["postes"][0]["url"])
    cotes("Pieds METOD", METOD_CAISSON["pieds"], "fiche", "réglables de 7,5 à 9,5")
    cotes("Panneaux du caisson", 1.8, "supposée", "non publiée")
    cotes("Hauteur des tablettes", 27, "supposée", "se règlent dans les trous du caisson")
    cotes("Boîtes de tiroir KNIVSHULT", "simplifiées", "supposée", "volume dessiné, pas la cote IKEA")
    cotes("Coupelles des charnières UTRUSTA", "non relevées", "supposée", "à lire sur la notice avant de percer les portes",
          critique=True)
    return Meuble(METOD_MIXTE["nom"], "modifié", ps, position=(0, NORD), mobiles=mobiles, cotes=cotes, trait=TRAIT,
                  panneaux={"C18": FORMATS["C18"], "PT26": PT26}, magasins=MAGASINS,
                  groupes={"facade": ("A", "Façades et joues"), "dessus": ("B", "Plan de travail")})


# ================================================================== ⑧ rendus, changements, document
# Caméras du document, dans le repère du salon ; fichiers rendus/<id>.jpg. ouvert : la porte nord
# de M1, la porte sud de M3 et le tiroir du haut de M2 ouverts.
# coupes : objets Blender cachés à la caméra ; l'ancien rendu des meubles cachait le plafond à toutes les vues
SANS_PLAFOND = r"^plafond__"
CAMERAS = (
    Camera("iso", "Enfilade fermée", (22 + 520, 129 + 330, 60 + 260), (22, 129, 75), ortho=3.0,
           reglages=dict(coupes=SANS_PLAFOND)),
    Camera("ouverte", "Enfilade ouverte", (22 + 520, 129 + 330, 60 + 260), (22, 129, 75), ortho=3.0,
           reglages=dict(ouvert=True, coupes=SANS_PLAFOND)),
)


def volumes_rendu():
    """Ce qui entre dans l'empreinte des rendus : les volumes et eux seuls. Un prix ou un texte changé ne périme rien."""
    from commun.meuble import MATIERES
    return [[p.nom, p.x0, p.x1, p.y0, p.y1, p.z0, p.z1, MATIERES[p.matiere][1]] for o in (False, True) for p in pieces_3d(o)]


# Empreinte des rendus (commun/rendu_cache.py) : la pièce, les deux meubles de la scène (les étagères sont au-dessus), puis
# le script de rendu et ses volumes. Images : rendus/c-<caméra>.jpg.
# Une variante par composition, comme le document ; seule la retenue se rend.
_MODULES = ("pieces.salon.piece", "meubles.etageres", "meubles.enfilade",
            "pieces.salon.amenagement.document")   # sol et plinthes
CACHE_RENDU = CacheRendu(variantes={id_: _MODULES for id_ in ("c", "a", "b", "d", "e", "f", "metod")}, rendues=("c",),
                         code=("pieces/salon/rendu_meubles.py", "pieces/salon/amenagement/rendu.py",
                               "3d/rendu.py"),
                         cameras="meubles.enfilade",
                         script="pieces/salon/rendu_meubles.py", sortie=("SALON_SORTIE", "3d/sortie"),
                         apercu="SALON_APERCU", png="salon-meuble-enfilade-{camera}.png", argument="enfilade-{camera}")
# (caméra, texte de la page) : section Rendus 3D
RENDUS = [
    ("iso", "L'enfilade fermée en trois quarts depuis la pièce, sous les étagères du mur ouest."),
    ("ouverte", "Portes et tiroir ouverts : la porte nord de M1, la porte sud de M3, le tiroir du haut de M2 sorti."),
]

# Du plus récent au plus ancien ; les valeurs citées sont figées à leur version.
CHANGEMENTS = [
    ("V1.11", "22/12/2026",
     "Choix notés : coulisses Hettich et achats en ligne pour les pieds et la quincaillerie des façades. Rendus 3D refaits avec les douze pieds. "
     "Le meuble et son prix ne changent pas."),
    ("V1.10", "22/12/2026",
     "Corrections avant de construire. Douze pieds noirs donnés pour 100 kg, quatre sous chaque caisson, au lieu de huit à 50 kg à cheval sur les "
     "jonctions. Dessus vissé par-dessous à travers les traverses, trous de l'arrière allongés. Ouverture par pression : charnières "
     "sans ressort, poussoirs à aimant et coulisses choisis ensemble, 4 mm libres derrière les façades, plus de tampons. 5 mm "
     "entre deux portes, boîtes de tiroir à 4 du bas des façades, vis de liaison à 35 et 56 du sol, huile après collage. Contrôles : charge "
     "par pied, longueur des vis, vis cachées. Composition C : 1 258,87 € au lieu de 1 030,04 €, livraisons non comprises. Rendus 3D non refaits."),
    ("V1.9", "22/12/2026",
     "Butée pour la porte nord : deux carrés de chêne de 5 collés, pris dans une chute et vissés au mur nord, aux deux tiers de la "
     "porte et au-dessus de la table basse rangée ; elle arrête la porte avant le mur. Le lot de chevilles ajoute 2,09 € (composition C : 1 030,04 €). Le choix de "
     "composition, dans la barre, change toutes les vues : plans, iso, 3D, découpe, montage, achats, contrôles et textes ; C "
     "reste la première. 3D recadrée sur le meuble ouvert. Rendus 3D refaits avec la butée."),
    ("V1.8", "22/12/2026",
     "Onglet 3D : tourner, éclater, ouvrir portes et tiroirs, toucher une planche pour lire ses mesures, essayer les autres "
     "compositions. Onglet Contrôles : panneaux, chevauchements, ouvertures, flèche, cotes à vérifier. Le meuble ne change "
     "pas : même débit, mêmes achats, même prix. Texte corrigé : la porte nord touche le mur avant 110°. Rendus 3D non "
     "refaits."),
    ("V1.7", "17/11/2026", "Plans séparés en deux onglets : Plans (dessins cotés, avec Mesurer) et Iso (vues axonométriques : iso fermée et ouverte)."),
    ("V1.6", "30/10/2026",
     "Comparaison METOD en composition mixte, chaque poste pris là où il vaut le mieux : caissons, tiroirs, charnières "
     "95° sans amortisseur, poussoirs et pieds chez IKEA ; plan en chêne massif lamellé 250 × 65 × 2,6 de Leroy Merlin "
     "(109,00 €, au lieu du VRENA plaqué à 209,00 €) ; façades et joues en chêne de 18 dans les tablettes Weldom. "
     "Profondeur sans rail de suspension (caisson de 59) : 60,8. Totaux : mixte 1 035,60 €, tout IKEA 1 023,50 €, IKEA "
     "avec le plan Leroy Merlin 966,40 €. Matériaux : le plan de 250 × 65 × 2,6 n'est plus trop court pour les 240 "
     "de l'enfilade."),
    ("V1.5", "30/10/2026",
     "Profondeur de 60 au lieu de 45 (salon V4.26) : côtés de 57,68, dessus de 60 dans toute la largeur des "
     "tablettes, étagères de 55, coulisses de 500 ; total de 1 027,95 €. Comparaisons revues : STOCKHOLM recalculé ; "
     "METOD en caissons de 80 × 60 (le troisième, à tiroirs, assemblé pièce à pièce), dessus VRENA de 2,8 car le "
     "chêne de 60 ne couvre pas ses 61,6, 1 023,50 €."),
    ("V1.4", "30/10/2026",
     "Comparaison avec trois caissons IKEA METOD 80 × 37 en noir-gris, façades NICKEBO anthracite mat, même dessus en "
     "chêne : dimensions, volume, achats (946,30 €, prix relevés sur ikea.com/fr), façades noires possibles "
     "(NICKEBO, UPPLÖV, LERHYTTAN, BODBYN)."),
    ("V1.3", "29/10/2026",
     "Trois caissons de 80 (240 au lieu de 257,6), centrés sur le mur ouest avec 8,8 libres à chaque bout (salon "
     "V4.26) ; plus de fileur, six portes identiques, joue nord en M1 comme au sud ; comparaison avec le buffet IKEA "
     "STOCKHOLM 2025."),
    ("V1.2", "29/10/2026",
     "Variante C retenue, tout en chêne massif de 18 (caissons, étagères et boîtes de tiroir) ; le dessus de 3,6 "
     "(trop épais) remplacé par trois dessus de 1,8, un par caisson, joints au droit des jonctions ; l'ancienne C "
     "(dessus de 3,6) devient la variante F ; huile chiffrée selon la surface de chêne ; vues et vue iso avec caissons "
     "en chêne et dessus en trois pièces. Rendus 3D non refaits."),
    ("V1.1", "29/10/2026",
     "Vue iso fermée et ouverte (une porte de M1 et une de M3 à 90°, tiroir du haut de M2 sorti), tirée des mêmes "
     "cotes que le débit ; section Rendus 3D (rendus Blender à produire)."),
    ("V1.0", "29/10/2026",
     "Première version : construction en trois caissons (mélaminé blanc, chêne massif visible, dessus d'une pièce de "
     "3,6), élévation, coupes, vue de dessus, vue éclatée, débit repéré et plan de découpe, achats avec prix relevés "
     "et estimés, cinq variantes de matériau, montage, points à valider."),
]


# ------------------------------------------------------------------ les vues
def _plans(ch) -> dict[str, Vue]:
    m, g, a = ch["m"], ch["g"], alts(ch)

    def iso(ouvert, label):
        return iso_svg(pieces_3d(ouvert, m), escape(label, quote=True))

    return vues_plans([
        DessinMeuble("elevation", "Élévation", en_cm(face_svg(m, g, a["elevation"]), ECHELLES["elevation"])),
        DessinMeuble("iso", "Vue iso", iso(False, a["iso"]), mesure=False, iso=True),
        DessinMeuble("ouverte", "Iso ouverte", iso(True, a["ouverte"]), mesure=False, iso=True),
        DessinMeuble("profil", "Profils", en_cm(profil_svg(m, g, a["profil"]), ECHELLES["profil"])),
        DessinMeuble("dessus", "Dessus", en_cm(dessus_svg(m, g, a["dessus"]), ECHELLES["dessus"])),
        DessinMeuble("eclate", "Éclatée", en_cm(eclate_svg(m, g, a["eclate"]), ECHELLES["eclate"])),
    ], titre="Enfilade du mur ouest", formule=formule_longueur(g))


def _decoupe(ch):
    lignes, w = debit(ch["m"], ch["ps"]), mots(ch["v"])
    chutes = ("Les chutes de 15 × 200 laissées par les dessus et les étagères servent aux essais de teinte d'huile et aux cales."
              if w["tout_chene"] and not w["seul"] else "Garder les chutes pour les essais et les cales.")
    hdf = [d for d in lignes if d["grp"] == "fond"]
    surf = sum(d["L"] * d["l"] * d["n"] for d in hdf) / 1e4
    return (tableau(ch["m"], ch, lignes)
            + "<h2>Plan de découpe</h2>"
            "<p>Refente d'abord (bandes sur la longueur), tronçonnage ensuite ; trait de scie de "
            f"{cote(TRAIT * 10)} mm compté. Mettre devant le chant le plus beau de chaque pièce. "
            + ('<span class="lg chene"></span>chêne ' if w["tout_chene"] else
               f'<span class="lg chene"></span>{"décor chêne" if not w["chene"] else "chêne, contreplaqué" if ch["v"]["caisson"] == "CP18" else "chêne"} ')
            + ('<span class="lg mel"></span>mélaminé blanc ' if ch["v"]["caisson"] == "mel" else "")
            + '<span class="lg chute"></span>chute.</p>'
            + plans_de_decoupe(ch["m"], ch)
            + f"<p>Dos et fonds de tiroir ({', '.join(d['rep'] for d in hdf)}) : {cote(surf, 2)} m² de fibres dures, "
            f"commandés découpés aux cotes chez Leroy Merlin. {chutes} Faire couper en magasin si le service le "
            "prend, sinon scie circulaire sur rail.</p>")


def _prix_affiche(ch):
    return (prix(ch["total"]) + (" (retenue)" if ch["v"] is RETENUE else "")
            + (", incomplet : voir Contrôles" if ch["refusees"] else ""))


def _rendus(ch):
    if ch["v"] is RETENUE:
        return rendus_meuble(RENDUS_SITE, "c", RENDUS, titre="Rendus 3D")
    return SANS_RENDU


SANS_RENDU = ("<h2>Rendus 3D</h2><p>Pas d'image réaliste de cette composition : seule la composition C, retenue, a les siennes. "
              'L\'onglet <a href="#3d">3D</a> montre celle-ci.</p>')


def vues(variante: str) -> dict[str, Vue]:
    if variante == "metod":
        return vues_metod()
    chs = chiffrages()
    ch = next((c for c in chs if c["v"]["cle"].lower() == variante), None)
    if ch is None:
        raise ValueError(f"salon/enfilade : composition « {variante} » inconnue")
    return {
        **_plans(ch),
        "3d": vue_3d(ch["m"], "Enfilade du mur ouest", _prix_affiche(ch), OUVERTS),
        "decoupe": vue_lecture("decoupe", _decoupe(ch)),
        "montage": vue_lecture("montage", _montage(ch)),
        "achats": vue_lecture("achats", _achats(ch, sections_achats(ch["m"], ch))),
        "controles": vue_controles(ch["m"], controles(ch)),
        "explication": vue_lecture("explication", (
            _tete(ch) + _chiffres(ch, len(etapes_montage(ch["v"], ch["g"]))) + _meuble(ch) + _rendus(ch)
            + _construction(ch) + _materiaux(chs, "" if ch["v"] is RETENUE else ch["v"]["cle"]) + _comparaison(ch) + _metod(ch)
            + a_verifier([escape(p) for p in _points(ch, chs)], titre="Points à valider") + SOURCE)),
    }


SOURCE = note_source("Cotes et données du meuble : meubles/enfilade.py, dans le repère du salon (pieces/salon/piece.py). Plan du "
                     'salon : <a href="../amenagement/">Salon, aménagement</a>.')


# ------------------------------------------------------------------ les vues de METOD
def metod_svgs(m):
    """{repère : dessin} : ce que les volumes de metod_3d permettent de dessiner, avec les cotes connues."""
    lx, ly, lz = hors_tout(m.planches)
    k, jour, zc = 3.2, round(NORD - EP, 1), METOD_CAISSON["pieds"] + METOD_CAISSON["h"]
    U, V = (lambda y: (240 + EP - y) * k), (lambda z: (lz - z) * k)
    face = [rect(U(-EP - jour), V(lz + 8), U(-EP - jour - 5), V(0), "mur-h"), text(U(-EP - jour - 2.5), V(0) + 15, "mur nord", "tx muted"),
            f'<line class="floorl" x1="-30" y1="{f(V(0))}" x2="{f(U(-EP - jour - 5))}" y2="{f(V(0))}"/>']
    face += projeter(m, m.planches, "face", U, V)
    for i, contenu in enumerate(c for _, c in MODULES):
        face += [cote_h(U(80 * i + 80), U(80 * i), V(0) + 36, "caisson 80"), text(U(80 * i + 40), V(0) + 15, f"M{i + 1}, {contenu}", "ts")]
    face += [cote_h(U(240 + EP), U(-EP), V(0) + 58, f"{cote(ly)}, joues de {cote(EP)} comprises"),
             cote_h(U(-EP), U(-EP - jour), V(lz) - 16, cote(jour)),
             cote_v(V(0), V(METOD_CAISSON["pieds"]), -14, f'plinthe {cote(METOD_CAISSON["pieds"])}'),
             cote_v(V(METOD_CAISSON["pieds"]), V(zc), -14, f'caisson {cote(METOD_CAISSON["h"])}'),
             cote_v_mince(V(zc), V(lz), -30, cote(METOD_MIXTE["dessus"]), True), cote_v(V(0), V(lz), -46, cote(lz))]
    vues_ = {"elevation": svg(f"-76 {f(V(lz) - 34)} {f(U(-EP - jour - 5) + 106)} {f(lz * k + 34 + 70)}", "".join(face), (
        "Élévation de la composition METOD : trois caissons de 80, façades, joues et plan en chêne, plinthe anthracite."))}
    k2, coupes = 4.4, []
    for i, (mod, y, titre) in enumerate((("M1", 20, "Coupe par M1 : porte, tablettes"), ("M2", 120, "Coupe par M2 : tiroirs"))):
        X = lambda x, i=i: 30 + i * (lx + 34) * k2 + x * k2  # noqa: E731
        Z = lambda z: (lz - z) * k2  # noqa: E731
        coupes += [rect(X(-5), Z(lz + 6), X(0), Z(0), "mur-h"),
                   f'<line class="floorl" x1="{f(X(-5))}" y1="{f(Z(0))}" x2="{f(X(lx + 10))}" y2="{f(Z(0))}"/>']
        coupes += projeter(m, [p for p in m.planches if p.ou == mod or p.piece in ("Plan de travail", "plinthe")], "profil", X, Z, coupe=y)
        coupes += [text(X(lx / 2), Z(lz) - 14, titre, "tb"), cote_h(X(0), X(METOD_CAISSON["prof"]), Z(0) + 16, cote(METOD_CAISSON["prof"])),
                   cote_h(X(0), X(lx), Z(0) + 34, cote(lx)), cote_v(Z(0), Z(lz), X(lx) + 34, cote(lz))]
    vues_["profil"] = svg(f"0 {f(-40)} {f(30 + 2 * (lx + 34) * k2)} {f(lz * k2 + 90)}", "".join(coupes), (
        "Deux coupes de profil de la composition METOD ; hauteur des tablettes et boîtes de tiroir simplifiées."))
    W = lambda x: x * k  # noqa: E731
    haut = [boite(U(-EP - jour), W(-5), U(240 + EP + 7), W(0), "mur-h"), boite(U(-EP - jour - 5), W(-5), U(-EP - jour), W(lx + 45), "mur-h")]
    haut += projeter(m, [p for p in m.planches if p.piece != "Plan de travail"], "dessus", U, W)
    for mob in m.mobiles:
        siennes = [p for p in m.planches if p.mobile == mob.nom]
        if isinstance(mob, Tiroir) and not mob.nom.endswith("3"):
            continue
        for p in siennes[:1]:
            (x0, x1), (y0, y1), _ = mob.deplacer(p.bornes)
            haut.append(boite(U(y0), W(x0), U(y1), W(x1), "porteo"))
    haut += [text(U(120), W(lx + 30), "tiroir sorti de 50", "tx"), cote_h(U(-EP), U(240 + EP), W(-5) - 12, cote(ly)),
             cote_v(W(0), W(lx), U(240 + EP) - 16, cote(lx))]
    haut += [text(U(80 * i + 40), W(30), f"M{i + 1}", "tb inv") for i in range(3)]
    vues_["dessus"] = svg(f"-50 {f(W(-5) - 34)} {f(U(-EP - jour - 5) + 70)} {f(W(lx + 60) + 34)}", "".join(haut), (
        "Composition METOD vue de dessus, plan enlevé, portes ouvertes à 90° et tiroir sorti."))
    vues_["eclate"] = svg("0 0 640 170", text(320, 70, "Pas de vue éclatée pour METOD", "tb")
                          + text(320, 94, "Les caissons et les tiroirs se montent selon les notices IKEA, que cette page ne reprend pas.", "ts")
                          + text(320, 112, "Le curseur « Éclater » de l'onglet 3D écarte les pièces dessinées.", "ts"),
                          "Pas de vue éclatée pour la composition METOD")
    return {k_: s if k_ == "eclate" else en_cm(s, {"profil": k2}.get(k_, k)) for k_, s in vues_.items()}


MONTAGE_METOD = [
    "Monter les trois caissons METOD, leurs pieds et les tiroirs KNIVSHULT selon les notices IKEA.",
    "Chêne : débiter façades, joues et plan (onglet Découpe), poncer 120 puis 180, huiler deux couches toutes faces.",
    "Percer les coupelles Ø 35 des quatre portes, aux cotes de la notice UTRUSTA (non relevées ici).",
    "Sur place : aligner les trois caissons, les lier, régler les pieds au niveau, une équerre par caisson dans la cloison.",
    "Entailler le bas arrière des deux joues au droit de la plinthe du mur ouest (voir Contrôles), puis les visser depuis "
    "l'intérieur des caissons, vis 3,5 × 30.",
    "Poser le plan, à deux ; le visser par en dessous sur des équerres à trou oblong, sans colle.",
    "Poser portes, faces de tiroir et poussoirs ; clipser la plinthe en dernier.",
]


def _achats_metod():
    postes = METOD_MIXTE["postes"]
    sections = [SectionAchats(ou, [Achat(x["nom"], x["ref"], x["q"], x["pu"], note=(
        escape(x["note"]) + ("<br>" if x["note"] else "") + f"{x['st']}, {x['q']} × {euros(x['pu'])}"
        + (f', <a href="{escape(x["url"])}">fiche</a>' if x["url"] else ""))) for x in postes if x["ou"] == ou])
        for ou in dict.fromkeys(x["ou"] for x in postes)]
    return (f'<p class="chapo">Composition mixte : IKEA pour ce qui fait le système, chêne massif pour ce qui se voit. Prix TTC '
            f"relevés en ligne le {METOD_RELEVE} ; estimé = ordre de grandeur à relever en rayon.</p>"
            + achats(sections, titre="Achats et prix", arrondi=False)
            + f"<p><b>Total (composition METOD) : {euros(METOD_MIXTE['total'])}</b>. Pas de butée : les charnières UTRUSTA "
            "s'arrêtent à 95°, avant le mur.</p>")


def vues_metod():
    """La page de la composition METOD mixte. Ce que ses données ne donnent pas y est dit, jamais remplacé par C."""
    m, retenue = metod_3d(), next(c for c in chiffrages() if c["v"] is RETENUE)
    ch, dessins = chiffrage(m), metod_svgs(m)
    lignes = debit(m, ch["ps"])
    iso = lambda ouverts, nom: iso_svg(volumes(m, ouverts), escape(f"Composition METOD {nom}, vue iso", quote=True))  # noqa: E731
    noms = {"elevation": "Élévation", "profil": "Profils", "dessus": "Dessus", "eclate": "Éclatée"}
    plans = vues_plans([DessinMeuble(k, nom, dessins[k], mesure=k != "eclate") for k, nom in noms.items()]
                       + [DessinMeuble("iso", "Vue iso", iso((), "fermée"), mesure=False, iso=True),
                          DessinMeuble("ouverte", "Iso ouverte", iso(OUVERTS, "ouverte"), mesure=False, iso=True)],
                       titre="Enfilade du mur ouest", formule=(
                           f"{cote(METOD_MIXTE['l'])} = 3 × 80 + 2 joues de {cote(EP)}, centré sur le mur ({cote(NORD - EP)} libres de chaque côté)"),
                       legende="<p>Cotes hors tout connues ; tablettes et boîtes de tiroir simplifiées.</p>")
    alertes = controler(m, obstacles(), ch) + [
        Alerte("verifier", "Façades de chêne sur quincaillerie IKEA", "Charnières UTRUSTA sur une porte de 1,8 (les portes IKEA font "
               "1,6) et fixation des faces sur les tiroirs KNIVSHULT : à essayer en magasin."),
        Alerte("conseil", "Tablettes : flèche non calculée", "IKEA donne la tablette UTRUSTA pour 40 kg ; sa matière exacte n'est pas "
               "publiée.", (("fiche UTRUSTA", UTRUSTA_40),))]
    return {
        **plans,
        "3d": vue_3d(m, "Enfilade du mur ouest", prix(METOD_MIXTE["total"]), OUVERTS),
        "decoupe": vue_lecture("decoupe", (
            "<p>Seules les pièces de chêne se coupent : façades, joues et plan. Les caissons, les tablettes et les tiroirs "
            "arrivent aux cotes IKEA. Cotes des façades à vérifier sur la notice METOD.</p>"
            + tableau(m, ch, lignes) + "<h2>Plan de découpe</h2>" + plans_de_decoupe(m, ch))),
        "montage": vue_lecture("montage", (
            "<p><b>Montage non déroulé.</b> Il manque les notices IKEA (caissons, tiroirs, charnières) : les étapes ci-dessous "
            "donnent l'ordre, pas les cotes de perçage.</p>"
            + etapes([Etape("", f"<p>{escape(e)}</p>") for e in MONTAGE_METOD], titre="Ordre du montage"))),
        "achats": vue_lecture("achats", _achats_metod()),
        "controles": vue_controles(m, sorted(alertes, key=lambda a: list(NIVEAUX).index(a.niveau))),
        "explication": vue_lecture("explication", (
            tete(f"Le même meuble sur trois caissons de cuisine IKEA METOD de 80, avec façades, joues et plan en chêne massif : "
                 f"{cote(METOD_MIXTE['l'])} × {cote(METOD_MIXTE['p'])} × {cote(METOD_MIXTE['h'])}, environ "
                 f"{round(METOD_MIXTE['total'], -1):.0f} €. « Cette enfilade » désigne ci-dessous la composition C, retenue.")
            + SANS_RENDU + _metod(retenue) + _materiaux(chiffrages()) + SOURCE)),
    }


# Construit à la première lecture : les vues lisent le plan du salon, qui importe ce module.
def _document():
    from commun.modele import Changement, Document, Variante
    noms = [(v["cle"].lower(), f"{v['cle']} : {v['court']}") for v in sorted(VARIANTES, key=lambda v: v is not RETENUE)]
    variantes = tuple(Variante(id_, nom, VERSION, tuple(Changement(*c) for c in CHANGEMENTS) if i == 0 else ())
                      for i, (id_, nom) in enumerate(noms + [("metod", "3 × METOD, mixte")]))
    return Document("salon", "enfilade", "Enfilade", "construction", variantes, vues, css=CSS_DESSINS)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
