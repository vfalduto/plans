# Chambre, aménagement : lit, chevets, plan sur deux commodes. La pièce est dans ../piece.py.
#
# Les meubles sont dans meubles/*_chambre.py, un fichier chacun ; ici, leur place dans la pièce, les objets, les passages et les
# changements. Toute modification se fait là, jamais dans le HTML.
#
# Cotes en cm : x vers l'est depuis le nu du mur ouest, y vers le sud depuis le nu du mur nord, z depuis le sol fini.
# Les meubles sont des dicts x0, x1, y0, y1 (plan) et z0, z1 (hauteurs) ; une valeur absente est une valeur que la
# page ne donne pas.

from commun.modele import Changement, Document, Variante
from meubles import chevets_chambre as chevets
from meubles import commode_chambre as commode
from meubles import lit_chambre as lit
from meubles import niche_chambre as niche
from meubles import plan_chambre as plan
from meubles import tete_lit_chambre as tete
from pieces.chambre.amenagement import dessin
from pieces.chambre.piece import (CAMERAS, CLIM, DECROCHE, EP, FENETRE, H, H_PORTE, ID, L, NOM, P, PLACARD, PORTE,  # noqa: F401
                                  PORTES, POSITION, SOL, SURFACE)
from pieces.chambre.pose import Pose, net

VERSION = "V2.5"

# versions figées : (version, chemin sous site/)
FIGEES_ANCIENNES = (("V1.2", "archives/chambre-amenagement-v1.2.html"),)

CHANGEMENTS = [
    ("V2.5", "23/12/2026", "Onglet 3D : de vraies formes à la place des cubes, pour la literie, la tête de lit, les chevets, les commodes, le plan, la niche, les patères, les vêtements, les appliques, les prises, la climatisation, la fenêtre et les portes. Portes et tiroirs s'ouvrent comme avant. Aucune cote ni aucun choix ne change ; les formes sont indicatives."),
    ("V2.4", "22/12/2026", "Onglet Contrôles : passages autour du lit, porte, placard, tiroirs, fenêtre, climatisation, appuis, flèche et sens du fil du plan, niche, tête de lit, fixations, et ce qui manque à chaque fiche. Chaque défaut est donné avec ses solutions. Rien n'a été corrigé."),
    ("V2.3", "22/12/2026", "Onglet 3D : la pièce, ses meubles et tout ce qui s'ouvre (porte du couloir, vantaux du placard, fenêtre coulissante, tiroirs des commodes). Les murs devant s'effacent ; toucher un élément donne ses mesures. L'intérieur des commodes, les poignées, la couette et les vêtements sont indicatifs."),
    ("V2.2", "22/12/2026", "Un fichier par meuble : plan du mur est et sa joue, niche à pantalons, tête de lit, lit, chevets, commode. Le plan, les élévations et les textes lisent leurs cotes dans ces fichiers. Aucune cote, aucun dessin ne change. Rien n'a de plan de fabrication : chaque fichier dit ce qui manque."),
    ("V2.1", "04/10/2026", "Précisions du client. Lit sur sommier sans cadre : 160 × 200, pieds 22, sommier 25, matelas 35 (dessus à 82) ; tête de lit fixée au mur (168 × 4, de 50 à 140). Le pied du lit passe à 47 cm, 75 entre le lit et le plan. Chevets à 70 de haut, appliques à 140, prises à 85. Pas de radiateur ; ajout de la clim au plafond, mur nord, contre le décroché."),
    ("V2", "04/10/2026", "Demande du client : tout le mur est, sous la fenêtre, devient un plan de 241 × 42 posé sur deux commodes de 80 × 40 (dessus à 85) et sur une joue au nord. Patères réduites à 3, au-dessus du plan, au nord de la fenêtre. Niche à pantalons sous le plan (2 barres fixes, 6 pantalons). Chevet est réduit à 30 × 35 pour les tiroirs. Plus de variantes A/B : la V1.2 est archivée (archive/chambre-amenagement-v1.2.html)."),
    ("V1.2", "04/10/2026", "Correction du placard (relevé du client) : 164 de long, porte de 155 ; il n'y a donc pas de pan de mur libre à côté de la porte. La variante A devient un compartiment valet de 40 cm au nord du placard, avec cloison, 3 patères à 165 et une tablette, à la place du banc et des patères sur le mur."),
    ("V1.1", "04/10/2026", "Fenêtre comme celle de la cuisine : coulissante, sans battant (vantail fixe au nord, mobile au sud qui glisse vers le nord), allège 106, linteau 215. Décroché de 13 × 10 dans l'angle nord-est : la commode descend à y 12 → 97, sous l'allège. Ajout d'un coin pour les vêtements portés, en deux variantes : A, valet à l'entrée (banc 40 × 35 et 3 patères sur le trumeau du placard) ; B, 5 patères au-dessus de la commode."),
    ("V1", "04/10/2026", "Première proposition à partir du relevé : lit 160 × 200 tête au mur sud, centré entre le placard et le mur est (115 cm de chaque côté, 41 au pied), deux chevets 40 × 35, commode 85 × 40 au mur est au nord de la fenêtre. Plan et trois élévations (sud, est, ouest)."),
]

# ------------------------------------------------------------------ la place des meubles
# Chaque meuble est décrit une seule fois dans meubles/ ; ici, on le pose contre son mur, et le plan, les élévations, les
# textes, la 3D et les contrôles lisent les dicts ci-dessous.
_axe = (PLACARD["x1"] + L) / 2           # le lit : centré entre le placard et le mur est
_lit_o, _lit_e = _axe - lit.L / 2, _axe + lit.L / 2
_ch = chevets.CHEVETS
POSES = {
    "tete": Pose("x", _lit_o - tete.DEBORD, P, -1),
    "lit": Pose("x", _lit_o, P - tete.EP, -1),
    "chevet_ouest": Pose("x", _lit_o - _ch["ouest"]["ecart"] - _ch["ouest"]["l"], P, -1),
    "chevet_est": Pose("x", _lit_e + _ch["est"]["ecart"], P, -1),
    "plan": Pose("y", DECROCHE["y1"], L, -1),
    "niche": Pose("y", DECROCHE["y1"], L, -1),
    **{nom: Pose("y", DECROCHE["y1"] + y, L, -1) for nom, y in zip(("commode_nord", "commode_sud"), plan.Y_COMMODES, strict=True)},
}

# ------------------------------------------------------------------ ① le lit
# Sommier sur pieds, sans cadre, tête contre la tête de lit murale.
LIT = POSES["lit"].emprise((0, lit.P), (0, lit.L), (0, lit.Z1)) | dict(pieds=lit.PIEDS, sommier=lit.SOMMIER, matelas=lit.MATELAS)
TETE = POSES["tete"].emprise((0, tete.EP), (0, tete.L), (tete.Z0, tete.Z1))
COUETTE = {k: v for k, v in POSES["lit"].emprise(*lit.couette(), (0, 0)).items() if k != "z1"}
OREILLERS = [POSES["lit"].emprise(*o) for o in lit.oreillers()]

# ------------------------------------------------------------------ ② chevets, appliques, prises
CHEVET_OUEST, CHEVET_EST = (POSES[f"chevet_{c}"].emprise((0, chevets.P), (0, _ch[c]["l"]), (0, chevets.Z1)) for c in ("ouest", "est"))
# Appliques (h 140, corps de 8 × 8 de z 135 à 143) et prises (h 85, 10 × 4 de z 83 à 87), au-dessus de chaque chevet.
_milieux = tuple(net((c["x0"] + c["x1"]) / 2) for c in (CHEVET_OUEST, CHEVET_EST))
APPLIQUES = dict(x=_milieux, h=140, l=8, z0=135, z1=143)
PRISES = dict(x=_milieux, h=85, l=10, z0=83, z1=87)

# ------------------------------------------------------------------ ③ plan sur deux commodes, mur est
# Pas de z0 pour le plan : la fiche dit « h 85 » et l'épaisseur est ep.
PLAN = {k: v for k, v in POSES["plan"].emprise((0, plan.P), (0, plan.L), (plan.Z0, plan.Z1)).items() if k != "z0"} | dict(ep=plan.EP)
COMMODE_NORD, COMMODE_SUD = (POSES[f"commode_{c}"].emprise((0, commode.P), (0, commode.L), (0, commode.Z1)) for c in ("nord", "sud"))
# Tiroirs : séparations (z) et poignées (z du bas) vues en élévation.
COMMODE = dict(tiroirs=len(commode.POIGNEES), separations=commode.SEPARATIONS, poignees=commode.POIGNEES,
               poignee_l=commode.POIGNEE["l"], poignee_h=commode.POIGNEE["h"])
# Joue au nord des commodes, qui porte le plan.
JOUE = POSES["plan"].emprise((0, commode.P), (0, plan.EP_JOUE), (0, plan.Z0))
# ------------------------------------------------------------------ ④ niche à pantalons et patères
# Deux barres fixes parallèles au mur, décalées : (x, h), devant (côté pièce) puis derrière.
NICHE = POSES["niche"].emprise((0, commode.P), niche.Y, (0, plan.Z0)) | dict(
    barres=tuple((POSES["niche"].point(x, 0)[0], z) for x, z in niche.BARRES), pantalons=niche.PANTALONS)
PATERES = dict(x=439.5, y=(28, 48, 68), z=165)
# Zone de débattement d'un tiroir ouvert de la commode nord (pas un meuble).
TIROIR_OUVERT = {k: v for k, v in POSES["commode_nord"].emprise(
    (commode.P, commode.P + commode.COURSE), (commode.MARGE_TIROIR, commode.L - commode.MARGE_TIROIR), (0, 0)).items() if k != "z1"}

# Cercle au centre du lit dans le plan, que la page n'explique pas.
LAMPE = dict(cx=244, cy=149, r=5)


def passages(M):
    """Les six passages cotés du plan, dont les bouts sont tirés des meubles du module M (le module `document`)."""
    return [
        dict(a=(250, 0), b=(250, M.LIT["y0"])),                                    # pied du lit
        dict(a=(M.PLACARD["x1"], 180), b=(M.LIT["x0"], 180)),                      # placard → lit
        dict(a=(M.PLACARD["x1"], 226), b=(M.CHEVET_OUEST["x0"], 226)),             # placard → chevet ouest
        dict(a=(M.LIT["x1"], 70), b=(M.PLAN["x0"], 70)),                           # lit → plan
        dict(a=(M.LIT["x1"], 185), b=(M.TIROIR_OUVERT["x0"], 185)),                # lit → tiroir ouvert
        dict(a=(M.CHEVET_EST["x1"], 233), b=(M.TIROIR_OUVERT["x0"], 233)),         # chevet est → tiroir
    ]


# ------------------------------------------------------------------ meubles touchables du plan
# Une zone par meuble, son id stable ; carte : rang de la carte « Principe » (vues.PRINCIPES) qui fait sa fiche ;
# coupe : l'élévation où il se voit. Un bord donné ici remplace celui du meuble : la zone « commodes » part du nu nord
# de la commode nord, la zone « niche » prend le plan qui la couvre. cotes="largeur" : la fiche donne largeur (x) ×
# profondeur (y), comme la page pour le lit (« 160 × 200 ») et les chevets (« 30 × 35 »), au lieu du grand côté
# d'abord.
ZONES = (
    dict(id="lit", meuble="LIT", carte=0, coupe="sud", cotes="largeur"),
    dict(id="chevet_ouest", meuble="CHEVET_OUEST", carte=1, coupe="sud", cotes="largeur"),
    dict(id="chevet_est", meuble="CHEVET_EST", carte=1, coupe="sud", cotes="largeur"),
    dict(id="commodes", meuble="PLAN", y0=COMMODE_NORD["y0"], carte=2, coupe="est"),
    dict(id="niche", meuble="NICHE", x0=PLAN["x0"], y0=PLAN["y0"], carte=3, coupe="est"),
)


def _document():
    # import ici : vues importe ce module
    from pieces.chambre.amenagement import vues
    changements = tuple(Changement(*c) for c in CHANGEMENTS)
    return Document(piece="chambre", id="amenagement", nom="Aménagement", type="amenagement",
                    variantes=(Variante("", "Principale", VERSION, changements, FIGEES_ANCIENNES),),
                    generer=vues.vues, css=dessin.CSS)


def __getattr__(nom):
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = _document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
