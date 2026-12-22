"""Ce qui n'est pas prêt à construire : la colonne C1, élargie pour le lave-vaisselle mais dont le support reste à concevoir, et
la porte coulissante du cellier, à essayer d'abord (demandes du propriétaire, 22/12/2026).

Chaque texte est écrit ici une seule fois, ses cotes viennent du modèle ; les marques sont posées sur le plan, la coupe C, la
version imprimable et la 3D.
"""
from pieces.cuisine import modele as M
from pieces.cuisine.dessin import f, rect, text, virg

ID, ID_PORTE = "c1", "porte-cellier"
MARQUE, MARQUE_PORTE = "à retravailler", "à essayer avant de construire"
IKEA = 60                    # largeur d'une colonne IKEA
_C1 = next(b for b in M.MEUBLES if b.nom == "caisson_c1")


def texte() -> str:
    """L'explication courte pour C1, en texte simple (sans balise)."""
    large = _C1.y1 - _C1.y0
    return (f"À retravailler : C1 passe à {virg(large)} ({virg(large - 2 * M.EP_METOD)} dedans) pour le lave-vaisselle "
            f"({virg(M.LV['l'])}, place de {virg(M.LV['niche_l'][0])} demandée). Une colonne IKEA de {IKEA} n'a que "
            f"{virg(IKEA - 2 * M.EP_METOD)} dedans (déduit) : celle-ci est à faire sur mesure. Le lave-vaisselle reste en hauteur ; "
            "le support qui le porte est à concevoir. Ne rien commander pour C1 avant.")


def texte_porte() -> str:
    """L'explication courte pour la porte du cellier, en texte simple."""
    p = M.PORTE
    return (f"Proposition à décider, et à essayer avant de construire : aucune notice lue ne couvre deux portes de {virg(p['l'])} de large et {virg(p['h'])} de "
            "haut, l'une entraînant l'autre. L'essai et ses limites sont dans l'Explication. Ni le petit mur ni C1 ne sont construits.")


def marque(x0, y0, x1, y1, ym, lien="", mot=MARQUE, xm=None, sujet="C1") -> str:
    """Contour tireté et étiquette centrée à la hauteur `ym` (et à `xm`, sinon au milieu) ; `lien` : l'adresse de l'explication."""
    xm = (x0 + x1) / 2 if xm is None else xm
    large = 3.6 * len(mot)
    corps = (rect(x0, y0, x1, y1, "reprise-c")
             + f'<rect class="reprise-e" x="{f(round(xm - large / 2, 1))}" y="{f(ym - 5)}" width="{f(round(large, 1))}" height="10" rx="2"/>'
             + text(xm, ym + 2.4, mot, "reprise-t"))
    if lien:
        corps = f'<a href="{lien}" aria-label="{sujet}, {mot} : voir pourquoi">{corps}</a>'
    return f'<g class="reprise">{corps}</g>'


def marque_plan() -> str:
    """Les deux marques du plan : C1, et l'entrée du cellier (petit mur, portes)."""
    return (marque(M.COL_X, _C1.y0, _C1.x1, _C1.y1, _C1.y0 + 12)
            + marque(M.X_CLOISON - 1, 0, M.X_CELLIER + 1, M.BAIE_Y1 - 1, 102, mot=MARQUE_PORTE, xm=M.X_CLOISON - 54))


def marque_coupe() -> str:
    """Sur la coupe C (l'horizontale est y) ; chacune mène à sa fiche sur le plan."""
    return (marque(_C1.y0, -M.COL_Z1, _C1.y1, -M.SOCLE_COL, -M.COL_Z1 + 40, f"#plan?k={ID}")
            + marque(M.LIGNE_CELLIER, -M.H_LINTEAU, M.BAIE_Y1 - 1, 0, -M.H_LINTEAU + 26, f"#plan?k={ID_PORTE}", MARQUE_PORTE,
                     xm=57, sujet="Porte du cellier"))
