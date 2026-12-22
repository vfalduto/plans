"""Le banc de l'entrée, version principale : tout ce qui lui est propre est ici, une seule fois.

Sur le mur nord, sous le tableau électrique : on s'y assoit pour se chausser, le dessous est ouvert. Chêne massif de 2,6, coupé dans
un seul plan de travail. Posé, jamais fixé : on doit pouvoir l'écarter pour atteindre le tableau. Guide : docs/meubles.md.

Dans l'ordre : ① les cotes ; ② les planches ; ③ panneau, quincaillerie, prix ; ④ la tenue ; ⑤ la place dans le couloir ;
⑥ les dessins ; ⑦ le montage et les textes ; ⑧ le document entree/banc-entree (l'adresse suit le nom de ce fichier).

Cotes en cm. Repère du meuble : x du mur nord vers la pièce, y vers l'est depuis le bout ouest, z depuis le sol fini.
"""
import math
from html import escape

from commun.dessin import f, text
from commun.meuble import PHYSIQUE, Charge, Cotes, Meuble, Planche, chiffrage, cote, debit, poids, volumes
from commun.meuble_controles import NIVEAUX, Alerte, Obstacle, controler
from commun.meuble_dessins import CSS as CSS_DESSINS
from commun.meuble_dessins import boite, cote_h, cote_v, en_cm, iso_svg, svg
from pieces.entree.piece import PLINTHE_MUR
from pieces.entree.pose import Pose

NATURE, ETAT = "fabriqué", "plan de fabrication fait, pas encore construit"
VERSION, RELEVE = "V1.1", "22/12/2026"

# ================================================================== ① cotes
COTES = Cotes()
L = COTES("Longueur", 95, "choisie", "entre les portes de la cuisine et du WC")
P = COTES("Profondeur", 38, "choisie")
Z1 = COTES("Hauteur de l'assise", 45, "choisie")
EP = COTES("Épaisseur du chêne", 2.6, "fiche", "plan de travail de 26 ; à lire au pied à coulisse avant de couper la traverse")
TRAVERSE = dict(x0=2, z0=30)             # sous l'assise, à 2 du mur : ses vis restent loin du bord des joues
ENTAILLE = dict(x=2, z=9)                # au bas des joues, contre le mur : la plinthe des murs y passe
COTES("Plinthe des murs, derrière le banc", f"{cote(PLINTHE_MUR['h'])} × {cote(PLINTHE_MUR['ep'])}", "supposée",
      f"l'entaille des joues fait {ENTAILLE['z']} de haut et {ENTAILLE['x']} de profond : mesurer la plinthe avant de la couper", critique=True)

# perçages : une seule source pour le dessin et le montage
TOURILLON = dict(d=1, long=4, assise=1.6, joue=2.5)           # Ø 10 × 40 ; profondeurs dans l'assise et dans la pièce debout
TOURILLONS_JOUE = (8, 16.5, 25, 33.5)                         # x, dans le haut de chaque joue
# M6 × 80, tête plate (ou rondelle) Ø 15 ; barillet : distance de son axe au bout de la traverse, puis sa longueur et le trou le plus profond permis
VIS = dict(d=0.7, long=8, tete=1.5, lamage=1, z=(33, 39.4), barillet=5, barillet_long=1.47, trou_max=2.1)
PATINS = dict(d=2, bord=0.5)                                  # feutre Ø 20 supposé ; bord : du patin avant au bord avant de la joue
PATINS_X = (ENTAILLE["x"] + PATINS["bord"] + PATINS["d"] / 2, 20, P - PATINS["bord"] - PATINS["d"] / 2)   # leurs milieux, depuis le mur

MANQUE = ()                                                   # rien : débit, achats et montage sont dans ce fichier

_dessous = round(Z1 - EP, 1)
_L = round(L - 2 * EP, 1)                                     # la traverse, entre les joues
TOURILLONS_TRAVERSE = (15, round(_L / 2, 1), round(_L - 15, 1))   # depuis un bout de la traverse


# ================================================================== ② les planches
def _joue(nom, y):
    e = ENTAILLE
    return Planche("Joue", nom, "", (0, P), y, (0, _dessous), "z", "banc", "PT26", "chene", "fil debout ; entaille au bas, contre le mur",
                   morceaux=(((e["x"], P), y, (0, e["z"])), ((0, P), y, (e["z"], _dessous))))


def fiche():
    t = TRAVERSE
    ps = [Planche("Assise", "assise", "", (0, P), (0, L), (_dessous, Z1), "y", "banc", "PT26", "chene", "fil dans la longueur"),
          _joue("joue 1", (0, EP)), _joue("joue 2", (round(L - EP, 1), L)),
          Planche("Traverse", "traverse", "", (t["x0"], round(t["x0"] + EP, 1)), (EP, round(L - EP, 1)), (t["z0"], _dessous), "y", "banc", "PT26",
                  "chene", "fil dans la longueur ; à recouper après avoir mesuré l'épaisseur des joues")]
    return Meuble("Banc", NATURE, ps, etat=ETAT, cotes=COTES, charges=CHARGES, panneaux=PANNEAUX, quincaillerie=QUINC,
                  magasins=MAGASINS, groupes={"banc": ("B", "Banc")})


# ================================================================== ③ panneau, quincaillerie, prix
MAGASINS = {"lm": dict(nom="Leroy Merlin", url="https://www.leroymerlin.fr/"),
            "casto": dict(nom="Castorama", url="https://www.castorama.fr/")}
PANNEAUX = {"PT26": dict(
    nom="Plan de travail brut chêne lamellé 250 × 65 × 2,6", court="chêne 26", L=250, l=65, ep=EP, prix=109, ref="82582160", mag="lm",
    statut="relevé", bois=True, matiere="chene",
    url="https://www.leroymerlin.fr/produits/plan-de-travail-brut-chene-lamelle-l-250-xl-65cm-ep-26-mm-82582160.html")}


def _mm(cm):
    return cote(10 * cm)


def _q(poste, mag, prix, note, url=None, ref="à choisir"):
    return dict(poste=poste, ref=ref, mag=mag, prix=prix, statut="relevé" if url else "estimé", url=url, q=dict(fixe=1), note=note)


QUINC = [
    _q(f"Vis de liaison M6 × 80 à tête plate Ø {_mm(VIS['tete'])} et écrous barillet (4)", "lm", 6,
       f"la traverse aux joues, deux par bout ; tête plus petite : ajouter une rondelle Ø {_mm(VIS['tete'])}, comprise dans l'estimation"),
    _q(f"Bouchons de chêne Ø {_mm(VIS['tete'])} (4)", "lm", 4, "même diamètre que la tête ou la rondelle ; cachent les vis, posés à sec pour pouvoir les resserrer"),
    _q("Huile dure incolore, 0,5 L", "lm", 17.5, "deux couches, toutes faces"),
    _q("Abrasifs 120, 180, 240", "lm", 7.9, "ponçage avant l'huile"),
    _q("Tourillons striés hêtre Ø 10 × 40 (15)", "casto", 3.25, "8 pour les joues, 3 pour la traverse",
       "https://www.castorama.fr/15-tourillons-stries-hetre-10-mm-x-l-40-mm/3454975695445_CAFR.prd"),
    _q("Colle à bois Sintobois, 250 g", "casto", 9.99, "pas une colle à prise rapide : 11 tourillons à encoller seul ; lire le temps d'assemblage sur le flacon",
       "https://www.castorama.fr/colle-a-bois-sintobois-250g/3169988154017_CAFR.prd"),
    _q("Patins en feutre, assortiment de 80", "casto", 1.55, f"3 sous chaque joue, Ø {_mm(PATINS['d'])} environ ; le banc glisse sans rayer",
       "https://www.castorama.fr/lot-de-80-patins-en-feutre/3454976344700_CAFR.prd"),
]
OUTILS = ("Scie circulaire sur rail, ou découpe au magasin", "Scie sauteuse ou à main, pour l'entaille",
          "Gabarit de perçage pour tourillons, forets Ø 7 et Ø 10 avec bague de butée", f"Mèche plate Ø {_mm(VIS['tete'])}, pour loger les têtes de vis et les bouchons",
          "Clé six pans, 3 serre-joints de 60 au moins, équerre")

# ================================================================== ④ la tenue
CHARGES = [Charge("Assise", 160, "deux personnes de 80 kg")]
TABLEAU = "Si ses commandes les plus basses sont sous 1 m, le banc gêne l'accès : le raccourcir ou le décaler."
POUSSEE = 20                             # kg, supposés : on pousse le banc de côté, à hauteur d'assise
FT90 = 0.6                               # N/mm² : le chêne D30 tiré en travers du fil, valeur caractéristique de l'EN 338
FC90 = 8.0                               # N/mm² : le même chêne écrasé en travers du fil, valeur caractéristique
INRS = "https://inrs.fr/dam/inrs/CataloguePapier/TS/TI-TS852page12.pdf"


def poussee(kg=POUSSEE):
    """(kg dans une vis, N/mm² en travers du fil si la traverse était seulement collée), le banc poussé de côté de kg.
    Chaque joue reprend la moitié du moment ; une seule vis par bout travaille, l'autre bord de la traverse appuie."""
    moment = kg * 9.81 * 10 * Z1 / 2                          # N mm
    h = 10 * (_dessous - TRAVERSE["z0"])
    bras = 10 * min(max(VIS["z"]) - TRAVERSE["z0"], _dessous - min(VIS["z"]))
    return moment / bras / 9.81, 6 * moment / (10 * EP * h ** 2)



def sous_tete(kg):
    """N/mm² sous la tête d'une vis qui tire kg : la joue est écrasée en travers du fil."""
    return kg * 9.81 / (math.pi / 4 * 100 * (VIS["tete"] ** 2 - VIS["d"] ** 2))


def basculement(m):
    """kg assis tout au bord avant qui font lever l'arrière, comptés depuis le milieu du patin avant (son bord avant serait plus favorable)."""
    blocs = [b for p in m.planches for b in (p.morceaux or ((p.x, p.y, p.z),))]
    vol = [math.prod(b1 - b0 for b0, b1 in b) for b in blocs]
    centre = sum(v * sum(b[0]) / 2 for v, b in zip(vol, blocs)) / sum(vol)
    pivot = max(PATINS_X)
    return poids(m) * (pivot - centre) / (P - pivot)


def alertes(m, ch):
    kg, colle = poussee()
    masse = poids(m)
    pression, limite, charge = sous_tete(kg), basculement(m), sum(c.kg for c in CHARGES)
    propres = [
        Alerte("ok" if masse <= 15 else "verifier", f"Mobile : {masse:.0f} kg, posé sans fixation",
               f"L'entaille des joues laisse passer la plinthe : rien n'accroche au mur. Limite retenue : 15 kg pour une personne, valeur "
               "acceptable de la norme NF X35-109 d'après un article de l'INRS, lu en résumé de recherche.", (("INRS, Travail et Sécurité n° 852", INRS),)),
        Alerte("ok" if limite >= charge else "verifier", f"Vers l'avant : bascule à partir de {limite:.0f} kg assis tout au bord",
               f"Compté depuis le milieu du patin avant, à {cote(P - max(PATINS_X))} du bord, pour les {charge} kg de charge supposée. "
               "Un patin plus en arrière ferait basculer le banc plus tôt. Vers l'arrière, le mur l'arrête."),
        Alerte("ok" if pression <= FC90 else "verifier", f"Sous la tête des vis : {cote(pression, 1)} N/mm²",
               f"Tête ou rondelle de {_mm(VIS['tete'])} mm, pour {kg:.0f} kg dans la vis. Le chêne s'écrase en travers du fil à {cote(FC90)} "
               "(valeur caractéristique) ; une tête de 10 mm dépasserait.", (PHYSIQUE["chene"]["source"],)),
        Alerte("conseil", f"Poussé de côté : {kg:.0f} kg dans une vis",
               f"Pour une poussée supposée de {POUSSEE} kg à hauteur d'assise. La même traverse seulement collée tirerait les joues en travers du fil : "
               f"{cote(colle, 2)} N/mm², pour {cote(FT90)} au plus dans la norme. D'où les vis traversantes, dont la tête appuie sur la joue. "
               "Le joint collé entre l'assise et les joues n'est pas compté : une fente fine peut s'y ouvrir à l'avant, l'assise reste posée sur les joues. "
               "Soulever le banc pour le déplacer, ne pas le traîner chargé.", (PHYSIQUE["chene"]["source"],)),
        Alerte("verifier", "Tableau électrique au-dessus", "Le banc reste mobile, mais un électricien doit confirmer qu'il peut rester à cette place : "
               "la norme elle-même n'a pas été lue. " + TABLEAU),
    ]
    return sorted(controler(m, obstacles(), ch) + propres, key=lambda a: list(NIVEAUX).index(a.niveau))


# ================================================================== ⑤ la place dans le couloir
POSE = Pose("x", 92, 0, 1)
_x0, _x1, _y0, _y1, *_ = POSE.boite((0, P), (0, L), (0, Z1))
BANC = dict(x0=_x0, x1=_x1, y0=_y0, y1=_y1, z1=Z1, ep=EP)
_VOLUMES = {"assise": "banc_plateau", "joue 1": "banc_joue_o", "joue 2": "banc_joue_e", "traverse": "banc_traverse"}
CORPS = [POSE.bloc("banc", _VOLUMES[p.nom], p.x, p.y, p.z, "① banc" if p.nom == "assise" else "") for p in fiche().planches]


def obstacles():
    """Les murs, les plinthes et les autres meubles du couloir, dans le repère du banc."""
    from pieces.entree import piece
    from pieces.entree.amenagement import document
    dans = [(b.nom.replace("_", " "), (b.x0, b.x1, b.y0, b.y1, b.z0, b.z1)) for b in
            [b for b in piece.ENVELOPPE if b.role != "porte"] + [b for b in document.MEUBLES if b.role not in ("banc", "tableau")]]
    dans += [("plinthe des murs", b) for *_, b in piece.plinthes_murales()]
    return [Obstacle(nom, (y0, y1), (x0 - POSE.debut, x1 - POSE.debut), (z0, z1)) for nom, (x0, x1, y0, y1, z0, z1) in dans]


# ================================================================== ⑥ les dessins
K = 5


def _rond(u, v, d):
    return f'<circle cx="{f(u)}" cy="{f(v)}" r="{f(d * K / 2)}" class="upper"/>'


def face_svg():
    U, V, t = (lambda y: y * K), (lambda z: (Z1 - z) * K), TRAVERSE
    o = [boite(U(EP), V(_dessous), U(L - EP), V(t["z0"]), "shelfc loin"), boite(0, V(_dessous), U(EP), V(0), "shelfc"),
         boite(U(L - EP), V(_dessous), U(L), V(0), "shelfc"), boite(0, V(Z1), U(L), V(_dessous), "shelfc"),
         text(U(L / 2), V((t["z0"] + _dessous) / 2) + 3, "traverse, au fond", "ts"),
         cote_h(0, U(L), V(0) + 34, cote(L)), cote_h(U(EP), U(L - EP), V(0) + 16, cote(_L)), cote_v(V(0), V(Z1), -26, cote(Z1)),
         cote_v(V(0), V(t["z0"]), U(L) + 20, cote(t["z0"])), cote_v(V(t["z0"]), V(_dessous), U(L) + 20, cote(_dessous - t["z0"]))]
    return en_cm(svg(f"-60 -20 {f(U(L) + 110)} {f(V(0) + 70)}", "".join(o), f"Banc de face : {cote(L)} de long, {cote(Z1)} de haut"), K)


def joue_svg():
    """Une joue, vue de dehors, le mur à gauche : l'entaille, les deux vis et les tourillons du haut."""
    U, V, e, t = (lambda x: x * K), (lambda z: (Z1 - z) * K), ENTAILLE, TRAVERSE
    xv = t["x0"] + EP / 2
    o = [boite(0, V(_dessous), U(P), V(e["z"]), "shelfc"), boite(U(e["x"]), V(e["z"]), U(P), V(0), "shelfc"),
         boite(0, V(Z1), U(P), V(_dessous), "shelfc"), boite(U(t["x0"]), V(_dessous), U(t["x0"] + EP), V(t["z0"]), "upper"),
         *(boite(U(x - PATINS["d"] / 2), V(0), U(x + PATINS["d"] / 2), V(-0.4), "upper") for x in PATINS_X),
         *(_rond(U(xv), V(z), VIS["tete"]) for z in VIS["z"]),
         *(boite(U(x - 0.5), V(_dessous + TOURILLON["assise"]), U(x + 0.5), V(_dessous - TOURILLON["joue"]), "upper") for x in TOURILLONS_JOUE),
         text(U(P / 2 + 2), V(20), "joue, fil debout", "ts"), text(U(P / 2 + 2), V(6), f"entaille {cote(e['x'])} × {cote(e['z'])} pour la plinthe", "ts"),
         cote_h(0, U(P), V(0) + 18, cote(P)), cote_v(V(0), V(_dessous), U(P) + 20, cote(_dessous)), cote_v(V(0), V(e["z"]), -12, cote(e["z"])),
         cote_v(V(0), V(VIS["z"][0]), -34, cote(VIS["z"][0])), cote_v(V(VIS["z"][0]), V(VIS["z"][1]), -34, cote(VIS["z"][1] - VIS["z"][0]))]
    return en_cm(svg(f"-70 -20 {f(U(P) + 120)} {f(V(0) + 55)}", "".join(o), "Une joue : entaille, vis de la traverse et tourillons de l'assise"), K)


def dessous_svg():
    """Le dessous de l'assise, le mur en haut : les trous des tourillons."""
    U, V, t = (lambda y: y * K), (lambda x: x * K), TRAVERSE
    xt = t["x0"] + EP / 2
    ys = [EP + y for y in TOURILLONS_TRAVERSE]
    o = [boite(0, 0, U(L), V(P), "shelfc"), boite(0, 0, U(EP), V(P), "upper"), boite(U(L - EP), 0, U(L), V(P), "upper"),
         boite(U(EP), V(t["x0"]), U(L - EP), V(t["x0"] + EP), "upper"),
         *(_rond(U(y), V(x), 1) for y in (EP / 2, L - EP / 2) for x in TOURILLONS_JOUE), *(_rond(U(y), V(xt), 1) for y in ys),
         text(U(L / 2), V(P / 2), "dessous de l'assise, fil dans la longueur", "ts")]
    bords = (0, *TOURILLONS_JOUE)
    o += [cote_v(V(a), V(b), -14, cote(b - a)) for a, b in zip(bords, bords[1:])]
    o += [cote_h(U(a), U(b), V(P) + 18, cote(b - a)) for a, b in zip((0, *ys), ys)] + [cote_v(0, V(xt), U(L) + 16, cote(xt))]
    return en_cm(svg(f"-50 -14 {f(U(L) + 100)} {f(V(P) + 45)}", "".join(o), "Dessous de l'assise : place des onze tourillons"), K)


# ================================================================== ⑦ montage et textes
def etapes_montage():
    v, t = VIS, TOURILLON
    def xs(c):
        *debut, fin = map(cote, c)
        return " ; ".join(debut) + f" et {fin}"
    return (
        ("Couper", f"L'assise, les deux joues et la traverse, selon l'onglet Découpe. Vérifier que le fil est debout dans les joues. Mesurer "
         f"l'épaisseur réelle des joues : la traverse fait {cote(L)} moins deux fois cette épaisseur, {cote(_L)} si elle est de {cote(EP)}."),
        ("Entailler les joues", f"Au bas, côté mur : {cote(ENTAILLE['x'])} de profond, {cote(ENTAILLE['z'])} de haut. Mesurer d'abord la plinthe en place."),
        ("Percer les joues pour les vis", f"À {cote(TRAVERSE['x0'] + EP / 2)} du bord côté mur, à {xs(v['z'])} du bas. Dehors, creuser d'abord "
         f"{cote(v['lamage'])} de profond en Ø {_mm(v['tete'])}, le diamètre de la tête plate ou de la rondelle, puis traverser en Ø 7. Une cale dessous évite les éclats."),
        ("Percer la traverse", f"Dans chaque bout, au milieu de l'épaisseur, à {xs(z - TRAVERSE['z0'] for z in v['z'])} du bas : Ø 7, 7 de profond. "
         f"Sur la face côté mur, à {cote(v['barillet'])} du bout : Ø 10 pour l'écrou barillet. Profondeur : {cote(EP / 2)} plus la moitié de la longueur du barillet acheté, "
         f"soit {cote(EP / 2 + v['barillet_long'] / 2)} pour un barillet de {cote(v['barillet_long'], 2)} ; jamais plus de {cote(v['trou_max'])}. Essayer d'abord dans une chute."),
        ("Percer pour les tourillons", f"Dans le haut des joues, à {xs(TOURILLONS_JOUE)} du bord côté mur, au milieu de l'épaisseur : Ø 10, {cote(t['joue'])} de "
         f"profond. Dans le dessus de la traverse, à {xs(TOURILLONS_TRAVERSE)} d'un bout : pareil. Sous l'assise, aux places du dessin : {cote(t['assise'])} "
         f"de profond, pas plus, avec la bague de butée ; il reste {cote(EP - t['assise'])} de bois au-dessus."),
        ("Monter à blanc", "Sans colle, tout le banc. Vérifier l'équerre et que les joints ferment. Démonter."),
        ("Poncer et huiler", "Casser les arêtes, poncer à 120, 180 puis 240. Huiler deux couches sur toutes les faces, sauf là où ça se colle : "
         "bouts des joues, dessus de la traverse et leur place sous l'assise."),
        ("Visser les joues à la traverse", "Banc couché, les joues prennent la traverse entre elles : les vis se serrent de dehors, rien ne gêne la clé. "
         "D'abord ces vis, ensuite l'assise : les deux assemblages n'entrent pas dans le même sens."),
        ("Coller l'assise", "Encoller le haut des joues, le dessus de la traverse et les 11 tourillons, descendre l'assise d'un coup, serrer par-dessus avec "
         "3 serre-joints. Contrôler les diagonales. L'assise et les joues gonflent dans le même sens, la profondeur : la colle ne bloque rien."),
        ("Finir", "Resserrer les vis, enfoncer les bouchons à sec. Coller trois patins sous chaque joue, au milieu de son épaisseur : "
         f"le premier à {cote(PATINS['bord'])} du bord avant, 1 au plus, sinon le banc bascule quand on s'assoit au bord ; un vers le milieu ; un juste devant l'entaille."),
        ("Poser", "Pousser contre le mur, la plinthe dans l'entaille. Ne rien visser au mur. Essai : l'écarter seul, puis ouvrir le tableau en entier."),
    )


def _reste(ch):
    """Ce que la chute du plan permet encore : le plateau du meuble à chaussures, s'il y tient."""
    from meubles import meuble_chaussures as c
    (pan,) = ch["cal"]["PT26"]
    dernier = pan["bandes"][-1]
    if PANNEAUX["PT26"]["L"] - dernier["x"] >= c.L and PANNEAUX["PT26"]["l"] - dernier["y"] >= c.P and c.PLATEAU == EP:
        return (f"<p>Garder la chute du bas : le plateau du meuble à chaussures, {cote(c.L)} × {cote(c.P)}, y tient, dans la même épaisseur. Il n'est pas compté ici.</p>")
    return ""


def _explication(m, ch):
    from commun.blocs import a_verifier, chiffres, euros, note_source, tete
    kg, colle = poussee()
    return (
        tete("Un banc en chêne massif pour se chausser, sous le tableau électrique. Quatre pièces, coupées dans un seul plan de travail ; il est posé, "
             'jamais fixé. Sa place : <a href="../amenagement/">le plan de l\'entrée</a>.')
        + chiffres([(f"{cote(L)} × {cote(P)} × {cote(Z1)}", "longueur, profondeur, hauteur"), (f"{poids(m):.0f} kg", "à déplacer seul"),
                    (euros(ch["total"]), "bois, vis, colle et huile"), (f"{len(etapes_montage())}", "étapes de montage")])
        + "<h2>Comment il tient</h2><ul class=\"liste\">"
        "<li><span><b>L'assise repose sur les joues</b>, sur toute leur largeur. Les tourillons la calent, ils ne portent pas le poids.</span></li>"
        f"<li><span><b>La traverse empêche le banc de se coucher de côté.</b> Elle est vissée à travers les joues : seulement collée, elle tirerait le chêne en "
        f"travers du fil, là où il est faible ({cote(colle, 2)} N/mm² pour {cote(FT90)} au plus, sous {POUSSEE} kg de poussée supposés).</span></li>"
        "<li><span><b>Le sens du fil</b> : debout dans les joues, qui portent ; dans la longueur pour l'assise et la traverse, qui plient. L'assise et les joues "
        "gonflent ensemble dans la profondeur, sans se fendre.</span></li>"
        f"<li><span><b>Il reste mobile</b> : pas de vis au mur, une entaille pour la plinthe, {poids(m):.0f} kg.</span></li></ul>"
        + a_verifier([
            "<b>Plinthe des murs</b> : sa taille est supposée ; la mesurer avant de couper l'entaille.",
            "<b>Tableau électrique</b> : place à relever ; faire confirmer par un électricien qu'un banc mobile peut rester dessous. " + TABLEAU,
            "<b>Prix et stock</b> : lus dans des résultats de recherche ou estimés, pas en magasin.",
            "<b>Solidité</b> : la flèche et la poussée sont calculées, avec des charges supposées. S'asseoir dessus doucement avant de s'en servir."])
        + note_source("Cotes et données : meubles/banc_entree.py."))


def vues(variante=""):
    from commun.blocs import achats, euros, vue_lecture
    from commun.blocs_construction import DessinMeuble, Etape, etapes, vues_plans
    from commun.meuble_pages import plans_de_decoupe, sections_achats, tableau, vue_3d, vue_controles
    m = fiche()
    ch = chiffrage(m)
    outils = "<ul>" + "".join(f"<li>{escape(o)}</li>" for o in OUTILS) + "</ul>"
    return {
        **vues_plans([DessinMeuble("elevation", "Face", face_svg()), DessinMeuble("joue", "Joue", joue_svg()),
                      DessinMeuble("dessous", "Dessous", dessous_svg()),
                      DessinMeuble("iso", "Vue iso", iso_svg(volumes(m), "Le banc en vue iso", echelle=4), mesure=False, iso=True)],
                     titre="Banc de l'entrée", formule=f"{cote(L)} = {cote(_L)} + 2 joues de {cote(EP)}"),
        "3d": vue_3d(m, "Banc de l'entrée", euros(ch["total"])),
        "decoupe": vue_lecture("decoupe", tableau(m, ch, debit(m, ch["ps"])) + plans_de_decoupe(m, ch) + _reste(ch)),
        "montage": vue_lecture("montage", etapes([Etape(t, f"<p>{escape(x)}</p>") for t, x in etapes_montage()], titre="Montage", outils=outils)),
        "achats": vue_lecture("achats", achats(sections_achats(m, ch), titre="Achats du banc", arrondi=False, note=(
            f"Prix du {RELEVE}, lus dans des résultats de recherche (avec un lien) ou estimés (sans lien) ; stock pas vérifié. Ils couvrent tout le banc, "
            "sans les outils ni la découpe. Le plan de travail est compté en entier."))),
        "controles": vue_controles(m, alertes(m, ch)),
        "explication": vue_lecture("explication", _explication(m, ch)),
    }


# ================================================================== ⑧ le document
CHANGEMENTS = [("V1.1", "22/12/2026", "Après relecture : têtes de vis Ø 15, profondeur du trou des écrous, place des patins avec un contrôle de basculement, "
                "colle à prise moins rapide, réserve sur la hauteur du tableau. Forme et dimensions inchangées."),
               ("V1.0", "22/12/2026", "Plan de fabrication du banc : chêne massif de 2,6 au lieu de 3, dimensions extérieures inchangées. Découpe, "
                "perçages, montage, achats et contrôles.")]


# Construit à la première lecture : les contrôles lisent le plan de l'entrée, qui importe ce module.
def __getattr__(nom):
    if nom == "DOCUMENT":
        from commun.modele import Changement, Document, Variante
        variantes = (Variante("", "Banc", VERSION, tuple(Changement(*c) for c in CHANGEMENTS)),)
        globals()["DOCUMENT"] = Document("entree", "banc-entree", "Banc", "construction", variantes, vues, css=CSS_DESSINS)
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
