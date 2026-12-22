"""Les dégagements de la chambre-bureau, calculés : ce qui reste autour des meubles, et ce que les règles sourcées en disent.

`mesurer` et `verification` servent aux trois propositions de la page Rangements ; `alertes` juge l'aménagement retenu (p1.py) et
donne les solutions quand une règle n'est pas tenue. Rien n'est corrigé ici.
"""
import itertools
import math

from commun.blocs import nombre
from commun.meuble_controles import Alerte
from meubles import armoire_bureau as armoire
from meubles import lit_bureau as lit
from meubles import penderie_pax as pax
from pieces.bureau import piece as M
from pieces.bureau.amenagement import p1
from pieces.entree import piece as entree

PASSAGE = 60                             # passage d'une personne, le long d'un lit, devant une armoire qu'on ouvre
HABILLER = 100                           # devant une armoire, pour s'habiller
SAINT_GOBAIN = ("La Maison Saint-Gobain, aménager sa chambre",
                "https://www.lamaisonsaintgobain.fr/chambres/conseils/decoration-de-la-chambre/comment-amenager-sa-chambre")
COOHOM_CHAISE = ("Coohom, standards des petites chambres",
                 "https://www.coohom.com/article/furniture-size-standards-for-small-bedrooms-what-the-industry-recommends")
COOHOM_PASSAGE = ("Coohom, mobilier d'une petite chambre",
                  "https://www.coohom.com/article/how-to-choose-the-right-furniture-size-for-a-9x11-bedroom")
LEBONTRI = ("LeBonTri, choisir son armoire", "https://lebontri.fr/blog/rangement/meilleure-armoire")


def n(v):
    """Une cote calculée, au millimètre : « 52,4 », « 80 »."""
    return nombre(round(v, 1))


def largeur_porte():
    return M.PORTE["b"] - M.PORTE["a"]


def largeur_porte_entree():
    """La même porte, dans la page de l'entrée."""
    p = next(p for p in entree.PORTES if p["nom"] == "ouest")
    return p["b"] - p["a"]


def place_chaise(bureau):
    """(x0, y0, x1, y1) de la place de la chaise reculée, devant un bureau posé au mur nord."""
    xm = (bureau["x0"] + bureau["x1"]) / 2
    return xm - p1.LARGEUR_CHAISE / 2, bureau["y1"], xm + p1.LARGEUR_CHAISE / 2, bureau["y1"] + bureau["recul"]


def mesurer(bureau, armoire_, fond, vantail=None):
    """Ce qui reste, en cm, autour d'un bureau et d'une armoire posés au mur nord. `fond` : y du premier meuble au sud (le lit) ;
    `vantail` : épaisseur prise au mur est par une porte coulissante, None pour la porte battante."""
    po, chaise = M.PORTE, place_chaise(bureau)
    m = dict(chaise_fond=fond - chaise[3], bureau_armoire=armoire_["x0"] - bureau["x1"], armoire_fond=fond - armoire_["y1"])
    if vantail is None:
        m |= dict(porte_fond=fond - po["b"],                       # du vantail ouvert à 90° au lit
                  armoire_porte=po["a"] - armoire_["y1"],          # de l'armoire à ce que la porte balaie
                  armoire_vantail=po["b"] - armoire_["y1"],        # de l'armoire à la porte ouverte
                  chaise_porte=M.L - largeur_porte() - chaise[2])  # de la chaise reculée au bout de la porte ouverte
    else:
        m |= dict(chaise_porte=M.L - vantail - chaise[2])
    return m


def verification(m, lit_, coulissante=False, chaise=""):
    """{règle: (texte, tenue)} pour le tableau de la page Rangements ; `lit_` : (largeur du passage, où). Tenue : True, False,
    ou None si la règle ne tient que porte de la pièce fermée."""
    def etat(serre, large):
        return True if serre >= PASSAGE else None if large >= PASSAGE else False
    passe = m["chaise_porte"]
    res = {"lit": (f"{n(lit_[0])} {lit_[1]}", lit_[0] >= PASSAGE),
           "chaise": (f"{n(p1.RECUL)}{chaise}", m["chaise_fond"] >= 0 and passe >= 0)}
    if coulissante:
        res["armoire"] = (f"{n(m['armoire_fond'])} jusqu'au lit", m["armoire_fond"] >= PASSAGE)
        res["passage"] = (f"{n(passe)} entre la chaise reculée et la porte", passe >= PASSAGE)
    else:
        res["armoire"] = (f"{n(m['armoire_porte'])} quand la porte de la pièce passe, {n(m['armoire_vantail'])} une fois ouverte, "
                          f"{n(m['armoire_fond'])} fermée", etat(m["armoire_porte"], m["armoire_fond"]))
        res["passage"] = (f"{n(passe)} entre la chaise reculée et la porte ouverte", etat(passe, m["chaise_fond"]))
    return res


MESURES = mesurer(p1.BUREAU, p1.ARMOIRE, p1.LIT["y0"])


# ------------------------------------------------------------------ ce qui est impossible
def _rect(m):
    return m["x0"], m["y0"], m["x1"], m["y1"]


def _commun(a, b):
    """Aire commune à deux rectangles (x0, y0, x1, y1)."""
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def _sol():
    """Le sol en rectangles qui ne se recouvrent pas : la pièce, le décroché, son retour au sud."""
    de = M.DECROCHE
    return (0, 0, M.L, M.P), (de["x"], de["y0"], 0, de["y1"]), (de["x_sud"], de["y1"], 0, M.P)


def _dans_la_porte(r):
    """Le rectangle entre-t-il dans le quart de cercle que la porte balaie ?"""
    x0, y0, x1, y1 = r
    gx, gy = M.L, M.PORTE["b"]                    # paumelles
    if y0 >= gy:
        return False
    dx, dy = max(0, gx - x1, x0 - gx), max(0, y0 - gy, gy - y1)
    return math.hypot(dx, dy) < largeur_porte() - 1e-6


def impossibles(meubles=None):
    """Un meuble hors de la pièce, deux meubles au même endroit, un meuble dans le passage de la porte, une chaise sans place."""
    meubles, res = {nom: _rect(m) for nom, m in (meubles or p1.MEUBLES).items()}, []
    for nom, r in meubles.items():
        dehors = (r[2] - r[0]) * (r[3] - r[1]) - sum(_commun(r, s) for s in _sol())
        if dehors > 0.5:
            res.append(Alerte("bloquant", f"{nom} ne tient pas dans la pièce", f"{n(dehors / 100)} dm² passent dans un mur."))
        if _dans_la_porte(r):
            res.append(Alerte("bloquant", f"{nom} bloque la porte", "La porte de la pièce le touche en s'ouvrant."))
    for (a, r), (b, s) in itertools.combinations(meubles.items(), 2):
        if _commun(r, s) > 0.5:
            res.append(Alerte("bloquant", f"{a} et {b[0].lower() + b[1:]} se chevauchent", f"Sur {n(_commun(r, s) / 100)} dm²."))
    if MESURES["chaise_fond"] < 0:
        res.append(Alerte("bloquant", "La chaise ne peut pas reculer", f"Il manque {n(-MESURES['chaise_fond'])} avant le lit."))
    if H_ARMOIRE_LIBRE < 0:
        res.append(Alerte("bloquant", "L'armoire est plus haute que la pièce", f"Il manque {n(-H_ARMOIRE_LIBRE)}."))
    return res


H_ARMOIRE_LIBRE = M.H - p1.ARMOIRE["h"]


# ------------------------------------------------------------------ les règles, sur l'aménagement retenu
def _juge(ok, titre, detail, options, *sources):
    return Alerte("ok" if ok else "verifier", titre, detail + ("" if ok else " " + options), sources)


def alertes():
    m, w, w2 = MESURES, largeur_porte(), largeur_porte_entree()
    ecart = w2 - w
    tete, mur = p1.TETE["y0"], M.PORTE["b"] + w                       # bout de la porte rabattue contre le mur est
    a_fond = (f"l'ouvrir à fond contre le mur est, il reste {n(tete - mur)} avant la tablette, si charnières et poignée le permettent" if tete - mur > 0
              else "l'ouvrir à fond contre le mur est ne marche pas, la tablette est devant")
    porte = f"{a_fond} ; la faire coulisser, avec des travaux (proposition P2)."
    cadre = [m["porte_fond"] - c for c in lit.CADRE]
    return impossibles() + [
        _juge(m["armoire_porte"] >= PASSAGE, f"Devant l'armoire : {n(m['armoire_porte'])} quand la porte de la pièce passe",
              f"{PASSAGE} à 70 conseillés pour ouvrir une armoire, {HABILLER} pour s'habiller. Une fois la porte ouverte, il reste "
              f"{n(m['armoire_vantail'])} ; fermée, {n(m['armoire_fond'])}. Seul risque : quelqu'un entre pendant qu'on est devant l'armoire.",
              f"Solutions : fermer la porte pour se servir de l'armoire ; {porte}", LEBONTRI),
        _juge(m["chaise_porte"] >= PASSAGE, f"Entre la chaise reculée et la porte ouverte : {n(m['chaise_porte'])}",
              f"{PASSAGE} conseillés pour passer, la chaise comptée pour {n(p1.LARGEUR_CHAISE)} de large. C'est le chemin de la porte au lit quand quelqu'un est au bureau. Porte fermée, il reste "
              f"{n(m['chaise_fond'])} derrière la chaise.",
              f"Solutions : fermer la porte quand quelqu'un travaille ; {porte} Ou l'accepter, le lit ne sert que quelques nuits par an.", COOHOM_PASSAGE),
        _juge(min(cadre) >= PASSAGE, f"Le long du lit : {n(m['porte_fond'])}, porte ouverte",
              f"{PASSAGE} au moins, 70 si possible. Avec un vrai cadre de lit, {n(min(cadre))} à {n(max(cadre))}.",
              "Solutions : choisir un lit sans débord ; réduire la largeur du lit.", SAINT_GOBAIN),
        _juge(m["chaise_fond"] >= 0 and m["chaise_porte"] >= 0, f"La chaise recule de {n(p1.RECUL)} sans toucher ni la porte ni le lit",
              f"{p1.RECUL} conseillés. Il reste {n(m['chaise_fond'])} jusqu'au lit.", "Solution : un bureau moins profond.",
              COOHOM_CHAISE),
        _juge(ecart == 0, f"Porte de la pièce : {n(w)} ici, {n(w2)} dans la page de l'entrée",
              "Même valeur dans les deux pages." if ecart == 0 else
              f"Valeur supposée. À {n(w2)}, avec les charnières à la même place, il resterait {n(m['armoire_porte'] - ecart)} devant l'armoire et "
              f"{n(m['chaise_porte'] - ecart)} à côté de la chaise.", "À mesurer : le passage libre, sans compter le cadre."),
        _supposes(m, w, w2),
    ]


def supposes(m, porte, armoire_p, cadre):
    """Ce qui reste avec une porte, une profondeur d'armoire et un cadre de lit supposés, paumelles à la même place."""
    dp, da = porte - largeur_porte(), armoire_p - armoire.P
    return dict(armoire_porte=m["armoire_porte"] - dp - da, chaise_porte=m["chaise_porte"] - dp, porte_fond=m["porte_fond"] - cadre,
                chaise_fond=m["chaise_fond"] - cadre)


def _supposes(m, w, w2):
    """Les mêmes passages avec les portes de l'armoire et un cadre de lit, pour les deux largeurs de porte."""
    cadre, textes, cas = max(lit.CADRE), [], []
    for porte in dict.fromkeys((w, w2)):
        s = supposes(m, porte, armoire.P_PAX, cadre)
        cas.append(s)
        textes.append(f"porte de {n(porte)} : {n(s['armoire_porte'])} devant l'armoire, {n(s['chaise_porte'])} à côté de la chaise")
    s = cas[0]
    return Alerte("ok" if min(v for c in cas for v in c.values()) >= PASSAGE else "verifier",
                  f"Avec les portes de l'armoire et un cadre de lit : {n(min(c['armoire_porte'] for c in cas))} au plus juste",
                  f"Supposé : armoire de {n(armoire.P_PAX)} (une PAX de {n(pax.CAISSON)} et ses portes), cadre de {n(cadre)} en plus du matelas. "
                  f"{' ; '.join(textes).capitalize()}. Dans les deux cas, {n(s['porte_fond'])} le long du lit et {n(s['chaise_fond'])} derrière la chaise.",
                  (("IKEA, caisson PAX", pax.PAX),))
