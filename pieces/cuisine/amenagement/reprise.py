"""Ce qui reste à retravailler : la colonne C1, trop étroite pour le lave-vaisselle (demande du propriétaire, 22/12/2026).

Le texte est écrit ici une seule fois, ses cotes viennent du modèle ; la marque est posée sur le plan, la coupe C, la
version imprimable et la 3D. La solution n'est pas dessinée : elle sera vue avec l'ensemble de la cuisine.
"""
from pieces.cuisine import modele as M
from pieces.cuisine.dessin import f, rect, text, virg

ID = "c1"
MARQUE = "à retravailler"
_C1 = next(b for b in M.MEUBLES if b.nom == "caisson_c1")


def texte() -> str:
    """L'explication courte, en texte simple (sans balise)."""
    large = _C1.y1 - _C1.y0
    place = M.LV["niche_l"][0]
    voulu = place + 2 * M.EP_METOD
    return (f"À retravailler : le lave-vaisselle ({virg(M.LV['l'])}, place de {virg(place)} demandée) ne rentre pas dans une "
            f"colonne IKEA de {virg(large)} ({virg(large - 2 * M.EP_METOD)} dedans, déduit). Il reste en hauteur : C1 devra "
            f"passer à environ {virg(voulu)}, avec un support à concevoir. Piste : raccourcir le petit mur neuf de "
            f"{virg(M.CLOISON_Y1)} à {virg(M.CLOISON_Y1 - (voulu - large))}, pas encore construit, ce qui garde "
            f"l'ouverture à {virg(M.BAIE_Y1 - M.BAIE_Y0)}. Ne rien commander pour C1 ni construire ce mur avant.")


def marque(x0, y0, x1, y1, ym, lien="") -> str:
    """Contour tireté autour de C1 et étiquette centrée à la hauteur `ym` ; `lien` : l'adresse de l'explication."""
    xm = (x0 + x1) / 2
    corps = (rect(x0, y0, x1, y1, "reprise-c") + f'<rect class="reprise-e" x="{f(xm - 25)}" y="{f(ym - 5)}" width="50" height="10" rx="2"/>'
             + text(xm, ym + 2.4, MARQUE, "reprise-t"))
    if lien:
        corps = f'<a href="{lien}" aria-label="C1, {MARQUE} : voir pourquoi">{corps}</a>'
    return f'<g class="reprise">{corps}</g>'


def marque_plan() -> str:
    return marque(M.COL_X, _C1.y0, _C1.x1, _C1.y1, _C1.y0 + 12)


def marque_coupe() -> str:
    """Sur la coupe C (l'horizontale est y) ; mène à la fiche de C1 sur le plan."""
    return marque(_C1.y0, -M.COL_Z1, _C1.y1, -M.SOCLE_COL, -M.COL_Z1 + 40, f"#plan?k={ID}")
