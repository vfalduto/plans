# Cuisine, aménagement : le document (construire_document) et la déclaration du cache de ses rendus.
#
# rendu.py (Blender) assemble les volumes que pieces/cuisine/volumes.py tire du modèle : les trois entrent dans
# l'empreinte, avec 3d/rendu.py.
#
# Toute variable en capitales de ce module (sauf celles de commun.rendu_cache.EXCLUES) doit être une donnée
# sérialisable : nommer _x ce qui n'en est pas une.

import os

from commun.rendu_cache import CacheRendu

# une seule variante, d'id vide : rendus/<caméra>.jpg, `-` en ligne de commande
CACHE_RENDU = CacheRendu(variantes={"": ("pieces.cuisine.piece", "pieces.cuisine.modele")},
                         code=("pieces/cuisine/amenagement/rendu.py", "pieces/cuisine/volumes.py",
                               "pieces/cuisine/matieres.py", "3d/rendu.py"),
                         # essai plus réaliste (realiste.py), en aperçu seulement : CUISINE_REALISTE=1 just rendu-apercu …
                         script=f"pieces/cuisine/amenagement/{'realiste' if os.environ.get('CUISINE_REALISTE') else 'rendu'}.py",
                         sortie=("CUISINE_SORTIE", "cache/cuisine"),
                         apercu="CUISINE_APERCU", png="cuisine-{camera}.png")

# versions figées : (version, chemin sous site/)
FIGEES = (("V11.49", "archives/cuisine-v11.49.html"), ("V12.7", "archives/cuisine-v12.7.html"))


def _texte_changement(texte: str) -> str:
    """Point médian remplacé par une virgule, rien d'autre : un changement est de l'histoire (V13.30 cite encore
    l'ancre de l'ancienne page)."""
    return texte.replace(" · ", ", ")


def construire_document():
    """Le Document de la cuisine/aménagement (exposé en `DOCUMENT` à la bascule, tâche 11)."""
    from commun.modele import Annexe, Changement, Document, Variante
    from pieces.cuisine import modele as m
    from pieces.cuisine.amenagement import dessins, imprimable, options, vues
    changements = tuple(Changement(v, d, _texte_changement(t)) for v, d, t in m.CHANGEMENTS)
    return Document(piece="cuisine", id="amenagement", nom="Aménagement", type="amenagement",
                    variantes=(Variante("", "Principale", m.VERSION, changements, FIGEES),), generer=vues.vues,
                    options=options.OPTIONS, css=dessins.CSS_DESSINS,
                    annexes=(Annexe("imprimable.html", imprimable.page),))


def __getattr__(nom):
    # DOCUMENT construit au premier accès : le cache de rendu lit ce module sans charger les vues
    if nom == "DOCUMENT":
        globals()["DOCUMENT"] = construire_document()
        return globals()["DOCUMENT"]
    raise AttributeError(f"module {__name__!r} has no attribute {nom!r}")
