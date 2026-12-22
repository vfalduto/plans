"""Vues de l'aménagement de la chambre (une seule variante, d'id vide).

`vues(variante)` rend le dictionnaire des vues du type « aménagement ». Le plan et les élévations viennent de dessin.py ;
le texte qui suivait chaque dessin est devenu son aria-label (`dessin.ALTS`). La 3D vient de vue3d.py. Iso et Caméra n'ont pas
de rendu : onglets grisés. Explication reprend le chapô, les chiffres clés, les six cartes « Principe » et les points
à vérifier de l'ancienne page chambre-amenagement.html (V2.1).
"""
from pathlib import Path

from commun.blocs import (Carte, Coupe, Lieu, Zone, a_verifier, chiffres, cotes_meuble, nombre, points_iso, principes,
                          tete, vue_camera, vue_coupes, vue_iso, vue_lecture, vue_plan, zones_svg)
from commun.modele import Vue
from meubles import chevets_chambre as chevets
from meubles import commode_chambre as commode
from meubles import lit_chambre as lit
from meubles import plan_chambre as plan
from meubles import tete_lit_chambre as tete_lit
from pieces.chambre import piece
from pieces.chambre.amenagement import controles, dessin, document, vue3d

RENDUS_SITE = Path(__file__).resolve().parents[3] / "site" / "chambre" / "amenagement" / "rendus"
LIEU = Lieu(piece.SOL, piece.PORTES, "Position dans la chambre")

# Murs compris (-10, -12, 453, 263), pour les points de vue iso.
ENVELOPPE = (-piece.EP["o"], -piece.EP["n"], piece.L + piece.EP["e"], piece.P + piece.EP["s"])
# Trait « Position » d'une élévation : le mur regardé.
TRAITS = {"est": ((piece.L, 0), (piece.L, piece.P)), "sud": ((0, piece.P), (piece.L, piece.P)),
          "ouest": ((0, 0), (0, piece.P))}

# Cartes « Principe » de l'Explication : leur meuble sur le plan (un id de document.ZONES), ou rien.
MEUBLES_CARTES = ("lit", "chevet_ouest", "commodes", "niche", "niche", "")
# Les deux chevets partagent la carte ② : leur fiche le précise.
SUFFIXES = {"chevet_ouest": ", ouest", "chevet_est": ", est"}

# ------------------------------------------------------------------ textes repris de l'ancienne page
# Mêmes mots ; chaque cote d'un meuble ou de la pièce est lue dans sa fiche ou dans piece.py, jamais recopiée.
_M = document
_n = nombre
_lit, _tete, _plan, _co, _ns = _M.LIT, _M.TETE, _M.PLAN, _M.COMMODE_SUD, _M.NICHE
_PIED = _lit["y0"]                       # passages, comme sur le plan
_EST = _plan["x0"] - _lit["x1"]
_TIROIR = _M.TIROIR_OUVERT["x0"] - _lit["x1"]
_OUEST = _M.CHEVET_OUEST["x0"] - _M.PLACARD["x1"]
_JEU_CHEVET = _M.TIROIR_OUVERT["x0"] - _M.CHEVET_EST["x1"]
_DEPASSE = _tete["z1"] - _lit["z1"]
_LIRE = _M.APPLIQUES["h"] - _lit["z1"]


def _dims(m):
    """« largeur (x) × profondeur (y) »."""
    return f'{_n(m["x1"] - m["x0"])} × {_n(m["y1"] - m["y0"])}'


def _long(m):
    """« longueur (y) × profondeur (x) » d'un meuble du mur est."""
    return f'{_n(m["y1"] - m["y0"])} × {_n(m["x1"] - m["x0"])}'


_devant, _derriere = sorted(_ns["barres"])
_CLIM = _M.CLIM
_commodes = commode.L * plan.COMMODES

# Chapô : seuls les deux liens changent (les points à vérifier sont dans cette vue ; l'historique a sa page).
CHAPO = (f"Un lit de {_dims(_lit)} sur sommier et pieds, sans cadre, tête au mur sud contre une tête de lit murale, centré "
         "entre le placard existant et le mur est. Tout le mur est, sous la fenêtre, est occupé par un plan posé sur "
         "deux commodes. Au nord de ce plan, le coin des vêtements déjà portés, ni propres ni sales : trois patères "
         f"au-dessus et une niche à pantalons en dessous. Le pied du lit laisse {_n(_PIED)} cm jusqu'au mur nord "
         '(voir <a href="#explication">Points à vérifier</a>). '
         "L'historique est sur sa propre page (<a href=\"historique.html\">Changements</a>).")

# Cartes « Principe » : (titre, texte HTML).
PRINCIPES = [
    (f"① Lit {_n(lit.L)}, tête au sud",
     f"Sommier {_dims(_lit)} de {_n(lit.SOMMIER)} sur pieds de {_n(lit.PIEDS)}, matelas de {_n(lit.MATELAS)} : dessus du matelas "
     f"à {_n(lit.Z1)}. Pas de cadre, donc pas de "
     f"débord : le lit occupe exactement {_dims(_lit)}. La tête de lit est un panneau fixé au mur ({_n(tete_lit.L)} × {_n(tete_lit.H)}, "
     f"{_n(tete_lit.EP)} d'épaisseur), de {_n(tete_lit.Z0)} à {_n(tete_lit.Z1)} de haut, pour dépasser de {_n(_DEPASSE)} au-dessus du matelas. "
     "Le lit est centré entre le "
     f"placard (x {_n(_M.PLACARD['x1'])}) et le mur est, et ne passe devant ni la porte, ni la fenêtre, ni la porte du placard."),
    ("② Chevets",
     f"Hauteur {_n(chevets.Z1)}, un peu sous le dessus du matelas ({_n(lit.Z1)}) : on y pose la main sans se relever. Côté ouest, "
     f"{_dims(_M.CHEVET_OUEST)} "
     f": il laisse {_n(_OUEST)} cm devant le placard. Côté est, {_dims(_M.CHEVET_EST)} pour laisser sortir les tiroirs de la commode sud "
     f"(il reste {_n(_JEU_CHEVET)} cm). Une applique de chaque côté de la tête de lit, à {_n(_M.APPLIQUES['h'])} (environ "
     f"{_n(5 * (_LIRE // 5))} au-dessus du matelas, "
     f"pour lire), et des prises à {_n(_M.PRISES['h'])}, juste au-dessus des chevets."),
    ("③ Plan sur deux commodes",
     f"Un plan de {_long(_plan)} × {_n(plan.EP)} (bois massif ou lamellé-collé) court du décroché jusqu'au mur sud, dessus à "
     f"{_n(plan.Z1)}, "
     f"sous l'allège de {_n(_M.FENETRE['allege'])}. Il est posé sur deux commodes de {_long(_co)}, h {_n(commode.Z1)} (tiroirs, sans "
     "plateau ou plateau "
     f"d'origine sous le plan), au sud, et au nord sur une joue de {_n(plan.EP_JOUE)} cm. Un tasseau le long du mur le tient en "
     "arrière. Il sert de commode, de vide-poche et de coiffeuse sous la fenêtre."),
    ("④ Vêtements portés : patères et pantalons",
     f"Le coin nord du meuble, entre le décroché et la fenêtre. Au-dessus du plan, trois patères à {_n(_M.PATERES['z'])} pour une "
     f"veste, une chemise, un pull. Sous le plan, une niche de {_n(_ns['y1'] - _ns['y0'])} cm avec deux barres fixes, parallèles au "
     "mur et "
     f"décalées (devant à {_n(_devant[1])}, derrière à {_n(_derriere[1])}) : on plie un pantalon en deux sur une barre, trois par "
     "barre, six en "
     "tout. Ils restent à plat, sans faux pli, et à l'air."),
    ("Pantalons : autres solutions",
     f"Si on veut cacher la niche, un porte-pantalons coulissant (cadre à barres sur coulisses, {_n(commode.P)} de profondeur) "
     f"fixé sous le plan, ou une porte sur la niche. Le cadre sort vers le lit sur {_n(commode.P)} cm et laisse {_n(_EST - commode.P)} "
     "cm de "
     "passage quand il est ouvert. Les barres fixes restent le plus simple et laissent mieux respirer."),
    ("Circulation",
     f"La porte s'ouvre dans l'angle nord-ouest et ne touche rien. On longe le pied du lit ({_n(_PIED)} cm) pour rejoindre "
     f"le côté est : {_n(_EST)} cm entre le lit et le plan, {_n(_TIROIR)} devant un tiroir ouvert. Le côté ouest dessert le placard."),
]

# Points à vérifier, HTML.
POINTS = [
    f"<b>Passage au pied du lit : {_n(_PIED)} cm.</b> On recommande 60 cm. C'est déjà le maximum avec un {_n(lit.P)} tête au sud "
    f"(sommier sans débord, tête de lit murale de {_n(tete_lit.EP)}). Un matelas et un sommier de 190 donneraient "
    f"{_n(_PIED + lit.P - 190)}.",
    f"<b>Devant les commodes : {_n(_EST)} cm, {_n(_TIROIR)} tiroir ouvert.</b> C'est juste pour se tenir devant un tiroir ouvert. "
    "Des commodes de 35 de profondeur sous un plan de 40 donneraient 5 cm de plus de chaque côté ; des tiroirs à "
    "sortie totale ne sortent pas plus loin.",
    "<b>Climatisation</b> : unité murale au plafond, sur le mur nord, contre le décroché (dessinée en cotes "
    f"types, {_dims(_CLIM)}, de {_n(_CLIM['z0'])} au plafond). Elle souffle vers le sud, donc vers le lit : régler les volets pour ne "
    "pas viser l'oreiller. Pas de radiateur : le plan filant ne masque rien.",
    f"<b>Commodes</b> : {_long(_co)}, h {_n(commode.Z1)} est une cote type ; avec un modèle du commerce, la hauteur du plan suit "
    f"(rester sous 100 pour garder {_n(_M.FENETRE['allege'] - 100)} cm sous l'allège). La niche au nord fait ce qu'il reste "
    f"({_n(plan.L)} − {plan.COMMODES} × {_n(commode.L)} − {_n(plan.EP_JOUE)} = "
    f"{_n(plan.L - _commodes - plan.EP_JOUE)}).",
    f"<b>Décroché nord-est</b> : {_n(_M.DECROCHE['x1'] - _M.DECROCHE['x0'])} le long du mur nord, "
    f"{_n(_M.DECROCHE['y1'] - _M.DECROCHE['y0'])} le long du mur est, d'après le relevé. Le plan "
    f"démarre à son nu (y {_n(_plan['y0'])}) ; s'il est plus profond, la niche se raccourcit d'autant.",
    f"<b>Placard</b> : {_n(_M.PLACARD['y1'] - _M.PLACARD['y0'] - _M.PLACARD['cloison'])} de long, porte de "
    f"{_n(_M.PLACARD['porte'][1] - _M.PLACARD['porte'][0])}. La profondeur retenue ({_n(_M.PLACARD['x1'])} au nu de la cloison) vient "
    f"de {_n(_M.L)} − "
    "393,7 ; la cote 50,3 du relevé est à confirmer.",
    "<b>Électricité</b> : position des prises et de l'interrupteur non relevée. Une prise au-dessus du plan est "
    "utile (lampe, chargeur).",
]


def _cotes(z, m):
    """Cotes de la fiche : `cotes_meuble` (grand côté d'abord), ou largeur (x) × profondeur (y) si la zone le déclare."""
    if z.get("cotes") != "largeur":
        return cotes_meuble(m)
    return f'{nombre(m["x1"] - m["x0"])} × {nombre(m["y1"] - m["y0"])}, h {nombre(m["z1"] - m.get("z0", 0))}'


def _zones(M):
    """Meubles touchables du plan, un par zone de `M.ZONES` ; un bord donné par la zone remplace celui du meuble."""
    zones = []
    for z in M.ZONES:
        m = getattr(M, z["meuble"])
        titre, texte = PRINCIPES[z["carte"]]
        zones.append(Zone(id=z["id"], titre=titre + SUFFIXES.get(z["id"], ""),
                          emprise=tuple(z.get(c, m[c]) for c in ("x0", "y0", "x1", "y1")), cotes=_cotes(z, m),
                          texte=texte, coupe=z["coupe"]))
    return zones


def _vue_plan(M):
    zones = _zones(M)
    svg = dessin.plan_svg(M, aria=dessin.ALTS["plan"], zones=zones_svg(zones))
    return vue_plan(svg, zones, dessin.legende())


def _vue_coupes(M):
    coupes = [Coupe(k, nom, f"Élévation du {nom.lower()}", scene=dessiner(M, aria=dessin.ALTS[k]), trait=TRAITS[k])
              for k, (nom, dessiner) in dessin.ELEVATIONS.items()]
    return vue_coupes(coupes, LIEU)


def _vue_explication(M):
    pl = M.PLAN
    stats = [(f'{nombre(pl["y1"] - pl["y0"])} × {nombre(pl["x1"] - pl["x0"])}',
              f'plan sur {len((M.COMMODE_NORD, M.COMMODE_SUD))} commodes, h {nombre(pl["z1"])}'),
             (f'{len(M.PATERES["y"])} + {len(M.NICHE["barres"]) * M.NICHE["pantalons"]}', "patères + pantalons"),
             (nombre(pl["x0"] - M.LIT["x1"]), "entre le lit et le plan (cm)"),
             (nombre(M.LIT["y0"]), "passage au pied du lit (cm)")]
    cartes = [Carte(t, x, m) for (t, x), m in zip(PRINCIPES, MEUBLES_CARTES, strict=True)]
    return vue_lecture("explication", tete(CHAPO) + chiffres(stats) + principes(cartes)
                       + a_verifier(POINTS, titre="Points à vérifier"))


def vues(variante: str) -> dict[str, Vue]:
    M = document
    return {
        "plan": _vue_plan(M),
        "coupes": _vue_coupes(M),
        "iso": vue_iso(RENDUS_SITE, variante, LIEU, points_iso(ENVELOPPE)),
        "3d": vue3d.vue(),
        "camera": vue_camera(RENDUS_SITE, variante, LIEU, piece.CAMERAS),
        "explication": _vue_explication(M),
        "controles": controles.vue(),
    }
