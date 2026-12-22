"""Vues de l'aménagement de la chambre-bureau (une seule variante, d'id vide) : la proposition P1 de la page Rangements.

Plan et élévations dessinent les meubles posés par p1.py ; chaque chiffre des textes vient d'eux, du relevé (piece.py) ou des
dégagements calculés (degagements.py). La 3D vient de vue3d.py. Pas de rendus : onglets
grisés.
"""
from html import escape

from commun.blocs import (Carte, Coupe, Lieu, Zone, a_verifier, chiffres, cotes_meuble, principes, tete, vue_coupes, vue_lecture, vue_plan,
                          zones_svg)
from commun.meuble_controles import NIVEAUX
from commun.modele import Vue
from meubles import armoire_bureau as armoire
from meubles import lit_bureau as lit
from meubles import table_bureau as table
from meubles import tete_lit_bureau as tablette
from pieces.bureau import piece as M
from pieces.bureau.amenagement import degagements as D
from pieces.bureau.amenagement import dessin, elevations, p1, rangements, vue3d
from pieces.bureau.amenagement.degagements import n

LIEU = Lieu(M.SOL, M.PORTES, "Position dans la chambre-bureau")
# Pages à part (annexes du document).
LIENS = (("rangements.html", "Rangements : les trois propositions"), ("variantes.html", "Premières propositions"),
         ("mesures.html", "Relevé des mesures"))

_R, _M = M.RELEVE, D.MESURES
_VIDE = _M["bureau_armoire"]


def _dims(m):
    """« largeur (x) × profondeur (y) »."""
    return f'{n(m["x1"] - m["x0"])} × {n(m["y1"] - m["y0"])}'


CHAPO = (f"Un bureau tous les jours, une chambre d'amis quelques nuits par an. Le bureau de {_dims(p1.BUREAU)} est au mur nord, la fenêtre à "
         f"gauche ; une armoire de {_dims(p1.ARMOIRE)} occupe l'angle près de l'entrée ; le lit coffre de {n(lit.L)} × {n(lit.P)} longe le mur sud, "
         f"avancé de {n(tablette.P)} pour une tête de lit-tablette ; la valise se pose dans le décroché. C'est la proposition P1, sans travaux, "
         "choisie dans l'esprit le 22/12/2026 : les détails restent à valider. "
         "L'historique est sur sa propre page (<a href=\"historique.html\">Changements</a>).")

BUREAU = (f"Bureau {_dims(p1.BUREAU)}",
          f"Celui qui existe déjà, cotes de mémoire. Contre le mur nord et le mur de la fenêtre : la lumière vient de la gauche. La chaise recule de "
          f"{n(p1.RECUL)} ; il reste alors {n(_M['chaise_fond'])} jusqu'au lit. Le bureau passe devant les "
          f"{n(p1.BUREAU['y1'] - M.FENETRE['y0'])} premiers centimètres de la fenêtre : si elle s'ouvre vers l'intérieur, son battant passe "
          "au-dessus du plateau. Type et hauteur à relever.")
ARMOIRE = (f"Armoire {_dims(p1.ARMOIRE)}",
           f"Peu profonde, pour laisser tourner la porte de la pièce. Haute de {n(armoire.Z1)}, deux portes de {n(armoire.PORTES[0])} et "
           f"{n(armoire.PORTES[1])}, une tringle de face. À fixer au mur. Il reste {n(_VIDE)} de vide entre elle et le bureau.")
LIT = (f"Lit coffre {n(lit.L)} × {n(lit.P)}",
       f"En long contre le mur sud, tête à l'est. On le prend par son grand côté nord, {n(_M['porte_fond'])} devant la porte ouverte ; à deux, "
       f"celui du fond passe par-dessus. Le coffre de {n(lit.COFFRE)} de haut, sous le sommier, sert de rangement. Dessiné à la taille du matelas : "
       f"un cadre ajoute {n(lit.CADRE[0])} à {n(lit.CADRE[1])}.")
TETE = ("Tête de lit-tablette",
        f"Un volume de {n(tablette.P)} de profondeur et {n(tablette.Z1)} de haut entre le lit et le mur est : la place du téléphone et de la lampe. "
        "Seul son volume est dessiné, il n'a pas de plan de fabrication.")
VALISE = ("Valise dans le décroché",
          f"Au pied du lit, {n(rangements.COIN[0])} × {n(rangements.COIN[1])} hors de tout trajet. Rien n'y est posé à demeure.")


def _fiche(texte, module):
    """Le texte d'un meuble, puis ce que sa fiche ne sait pas."""
    return f"{texte}<br><b>État</b> : {module.ETAT}.<br><b>Ce qui manque</b> : {' ; '.join(module.MANQUE)}."


def _zones():
    return [Zone(id=k, titre=titre, emprise=tuple(m[c] for c in ("x0", "y0", "x1", "y1")), cotes=cotes_meuble(m), texte=_fiche(texte, module), coupe=coupe)
            for k, (titre, texte), m, module, coupe in (
                ("bureau", BUREAU, p1.BUREAU, table, "nord"), ("armoire", ARMOIRE, p1.ARMOIRE, armoire, "nord"),
                ("lit", LIT, p1.LIT, lit, "sud"), ("tete", TETE, p1.TETE, tablette, "est"))]


ALT = (f"Plan vu de dessus, 1 unité = 1 cm, nord en haut. On entre par le couloir à l'est ; la porte s'ouvre dans la pièce, paumelles au sud. "
       f"Au mur nord, le bureau de {_dims(p1.BUREAU)} contre le mur de la fenêtre et l'armoire de {_dims(p1.ARMOIRE)} contre le mur du couloir. "
       f"Au sud, le lit de {n(lit.P)} de long, tête à l'est contre une tablette de {n(tablette.P)}. La valise est dans le décroché du mur ouest.")

_est, _ouest = M.P, M.P_OUEST
_sud = M.L - M.DECROCHE["x_sud"]
POINTS = [
    f"<b>Porte</b> : {n(D.largeur_porte())} ici, {n(D.largeur_porte_entree())} dans la page de l'entrée. Valeur gardée, supposée : mesurer le passage "
    "libre, sans le cadre. Regarder aussi si elle peut s'ouvrir au-delà de 90°.",
    f"<b>Bureau</b> : {_dims(p1.BUREAU)} de mémoire ; sa hauteur aussi est à mesurer.",
    "<b>Fenêtre</b> : type d'ouverture, hauteur du bas et du haut. Les élévations reprennent celles de la chambre.",
    f"<b>Hauteurs</b> : plafond ({n(M.H)}) et porte ({n(M.H_PORTE)}) supposés. L'armoire fait {n(armoire.Z1)}.",
    "<b>Radiateur, prises, interrupteur, plinthes</b> : non relevés. Un radiateur sous la fenêtre ou une prise derrière l'armoire "
    "changerait le plan.",
    f"<b>Équerre</b> : le côté est ({n(_est)}) dépasse le côté ouest ({n(_ouest)}) de {n(_est - _ouest)}. Le plan garde l'est ; si l'ouest est le "
    f"bon, il y a {n(_est - _ouest)} de moins devant le lit. Le mur sud relevé fait {n(_R['E'])}, celui du plan {n(_sud)}. Les diagonales trancheraient.",
    f"<b>Surface</b> : {f'{M.SURFACE:.2f}'.replace('.', ',')} m² d'après le relevé, 9,20 au DPE.",
    f"<b>Épaisseur des murs</b> : lue au trait sur le plan du logement (façade {n(M.EP['o'])}, mur sud {n(M.EP['s'])}, cloisons {n(M.EP['e'])}). Sans effet "
    "dans la pièce.",
]


def _degagements():
    """Les règles de dégagement, tenues ou non, avec leurs solutions."""
    alertes, corps = D.alertes(), ["<h2>Dégagements</h2>"]
    for k, nom in NIVEAUX.items():
        lignes = "".join(f"<li><b>{escape(a.titre)}</b><br>{escape(a.detail)}"
                         + "".join(f'<small>Source : <a href="{escape(u)}">{escape(t)}</a></small>' for t, u in a.sources) + "</li>"
                         for a in alertes if a.niveau == k)
        if lignes:
            corps.append(f'<h3>{"Règle tenue" if k == "ok" else nom}</h3><ul class="liste alertes {k}">{lignes}</ul>')
    return "".join(corps)


def _manques():
    return [f"<b>{nom}</b> ({module.ETAT}) : {' ; '.join(module.MANQUE)}."
            for nom, module in (("Bureau", table), ("Armoire", armoire), ("Lit", lit), ("Tête de lit-tablette", tablette))]


def vues(variante: str) -> dict[str, Vue]:
    zones = _zones()
    plan = dessin.plan_svg(ALT, meubles=rangements.meubles_svg(rangements.proposition(rangements.RETENUE)), zones=zones_svg(zones))
    stats = [(f'{M.SURFACE:.1f} m²'.replace(".", ","), "surface au sol"),
             (f'{n(M.L)} × {n(M.P)}', "largeur × longueur relevées (cm)"),
             (n(_M["porte_fond"]), "de la porte ouverte au lit (cm)"),
             (n(_M["chaise_fond"]), "derrière la chaise reculée (cm)")]
    cartes = [Carte(BUREAU[0], BUREAU[1], "bureau"), Carte(ARMOIRE[0], ARMOIRE[1], "armoire"), Carte(LIT[0], LIT[1], "lit"),
              Carte(TETE[0], TETE[1], "tete"), Carte(*VALISE)]
    coupes = [Coupe(k, nom, f"Élévation du {nom.lower()}", scene=dessiner(), trait=elevations.TRAITS[k])
              for k, (nom, dessiner) in elevations.ELEVATIONS.items()]
    return {
        "plan": vue_plan(plan, zones, dessin.legende(), calques=(("cotes", "Cotes"), ("passages", "Passages et trajets"))),
        "coupes": vue_coupes(coupes, LIEU),
        "iso": Vue("iso", [], vide="Pas encore rendu"),
        "3d": vue3d.vue(),
        "camera": Vue("camera", [], vide="Pas encore rendu"),
        "explication": vue_lecture("explication", tete(CHAPO, liens=LIENS) + chiffres(stats) + principes(cartes) + _degagements()
                                   + a_verifier(_manques(), titre="Ce qui manque aux meubles")
                                   + a_verifier(POINTS, titre="À relever sur place")),
    }
