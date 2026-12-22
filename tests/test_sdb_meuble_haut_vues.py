"""Les dessins et les cinq vues du meuble haut ; rien ne se perd de l'ancienne page sdb-meuble-haut.html (V6.4)."""
import re
from html import escape

from commun.css_dessins import css_dessins
from commun.modele import Document, Variante, verifier
from pieces.sdb import iso, piece as P
from meubles import meuble_bas as B, meuble_haut as H
from tests.outils import RACINE
from tests.sdb_anciennes import FIXTURES, ancien, dessin, morceaux, sans_aria, texte

D = vues = H
V = vues.vues("")
VIEUX = (FIXTURES / "sdb-meuble-haut.html").read_text(encoding="utf-8")


def _scenes(v):
    return "".join(e.scene + e.fiche for e in v.elements) + v.fiche


def test_61_dessins_de_l_ancienne_page_repris():
    """Les 61 SVG de l'ancienne page : 1 iso, 9 cartes, 3 étapes, 1 éclatée, 23 faces, 6 calepinages, 1 perçage type,
    2 poses, 15 icônes."""
    assert len(re.findall(r"<svg", VIEUX)) == 61
    nouveau = "".join(_scenes(v) for v in V.values())
    compte = {"iso": nouveau.count('aria-label="Caisson haut, vue iso"'),
              "cartes": len(re.findall(r'class="vignette"', nouveau)),
              "faces": len(re.findall(r'<svg class="face"', nouveau)),
              "calepinages": len(re.findall(r'viewBox="-4 -4 ', nouveau)),
              "icones": len(re.findall(r'<svg class="ico"', _scenes(V["montage"])))}
    assert compte == {"iso": 1, "cartes": 9, "faces": 23, "calepinages": 6, "icones": 15}
    # 1 iso + 9 cartes + 3 étapes + 1 éclatée + 23 faces + 6 calepinages + 1 perçage type + 2 poses + 15 icônes = 61 ;
    # les 5 de plus sont les icônes des boutons de fiche : Découpe et Montage dans Plans, Plans, Découpe et
    # Montage dans Iso
    assert len(re.findall(r"<svg", nouveau)) == 61 + 5      


def test_dessins_comme_l_ancienne_page():
    assert sans_aria(D.iso_meuble("x")) == sans_aria(dessin(VIEUX, "Caisson haut"))
    assert sans_aria(D.dessin_etape(1)) == sans_aria(dessin(VIEUX, "Étape 8").replace("Étape 8", "Étape 1"))
    eclatee = re.findall(r'<svg[^>]*aria-label="Caisson haut".*?</svg>', VIEUX, re.S)[1]
    assert sans_aria(D.vue_eclatee("x")) == sans_aria(eclatee)
    assert D.percage_type() == dessin(VIEUX, "Perçage type")
    for rep in {p["rep"] for p in H.lignes_debit()}:
        nom = next(p["nom"] for p in H.lignes_debit() if p["rep"] == rep)
        assert sans_aria(D.piece_seule(rep, nom)) == sans_aria(dessin(VIEUX, nom)), rep


def test_la_pose_suit_le_vrai_meuble_bas():
    """Le caisson se pose sur des cales, elles-mêmes sur le plan du meuble bas : textes, étapes et dessins prennent la
    hauteur de meubles/meuble_bas.py, jamais celle de l'ancien meuble (plan à 87,3, cales de 70,7)."""
    assert H.cale() == B.Z_HAUT - B.Z_DESSUS == H.CH["z0"] - B.Z_DESSUS
    assert B.Z_DESSUS + H.cale() + (H.CH["z1"] - H.CH["z0"]) <= P.H          # le caisson posé tient sous le plafond
    page = texte(" ".join(_scenes(v) for v in V.values())) + " ".join(vues.alt(k) for k in vues.ALTS)
    cales = re.findall(r"deux cales de (\d+(?:,\d+)?)", page)
    assert len(cales) >= 4 and set(cales) == {H.cm(H.cale())}
    M = ancien("modele")
    ancienne = H.cm(M.Z_HAUT - M.Z_DESSUS)
    for t in (page, D.pose_de_face(), D.pose_en_coupe()):
        assert ancienne not in t, "cote de l'ancien meuble bas"
    assert f">cale {H.cm(H.cale())}<" in D.pose_de_face()
    for svg in (D.pose_de_face(), D.pose_en_coupe()):                      # le plan dessiné est celui du meuble bas
        assert re.search(rf'<rect class="top"[^>]* y="-{B.Z_DESSUS}"', svg)
    for n in (2, 3):                                                       # et les étapes montrent ce meuble-là
        plateau = next(b for b in B.blocs() if b.nom == "plateau")
        coin = "{:.2f},{:.2f}".format(*iso.proj(plateau.x0, plateau.y1, plateau.z1))
        assert coin in D.dessin_etape(n)


def test_un_motif_par_dessin():
    assert 'id="carreau-face"' in D.pose_de_face() and 'id="carreau-coupe"' in D.pose_en_coupe()
    assert "carreau-coupe" not in D.pose_de_face() and 'id="carreau"' not in "".join(_scenes(v) for v in V.values())


def test_cinq_vues_et_verifier():
    doc = Document("sdb", "meuble-haut", "Meuble haut", "construction", (Variante("", "Meuble haut", "V6.4", ()),),
                   vues.vues)
    verifier(doc, V)
    assert list(V) == ["plans", "iso", "3d", "decoupe", "montage", "achats", "controles", "explication"]
    try:
        vues.vues("autre")
    except ValueError:
        pass
    else:
        raise AssertionError("une seule variante")


def test_plans():
    p, i = V["plans"], V["iso"]
    assert [e.k for e in p.elements] == ["elevation", "coupe"] and [e.k for e in i.elements] == ["iso", "eclate"]
    assert [e.nom for e in i.elements + p.elements] == ["Vue iso", "Vue éclatée", "Pose, de face", "Pose, en coupe"]
    assert p.outils == ("zoom", "mesure") and i.outils == ("zoom",)
    for e in i.elements + p.elements:
        assert e.scene.startswith('<svg data-mesure="non"') == (e.k in ("iso", "eclate"))
        assert f'aria-label="{escape(vues.alt(e.k), quote=True)}"' in e.scene
    assert "114 × 45, de 158 à 248 du sol" in p.fiche and 'href="#decoupe"' in p.fiche


def test_aucune_description_sous_les_dessins():
    for v in V.values():
        visible = texte(re.sub(r'aria-label="[^"]*"', "", _scenes(v)))
        for k in vues.ALTS:
            assert texte(vues.alt(k)) not in visible


def test_classes_ont_une_regle_et_pas_de_chasse_fixe():
    tous = [e.scene + e.fiche for v in V.values() for e in v.elements] + [v.fiche for v in V.values()]
    css = css_dessins(D.CSS_DOCUMENT, tous, ".d-sdb")
    site = (RACINE / "commun/site.css").read_text(encoding="utf-8")
    regle = lambda c, t: re.search(rf"\.{re.escape(c)}(?![\w-])", t) is not None   # noqa: E731
    classes = {c for s in tous for m in re.findall(r'class="([^"]+)"', s) for c in m.split()}
    assert {"inew", "ical", "imur", "isac", "iapp", "ihub", "fta", "ftb", "fent", "tb", "pvis", "dg", "top", "w"} <= classes
    assert sorted(c for c in classes if not regle(c, css) and not regle(c, site)) == ["ok"]    # le niveau « ok » des Contrôles : le trait par défaut
    for interdit in ("JetBrains", "monospace", "var(--bas)", "var(--haut)", "var(--tile)", "var(--dg)", "uppercase"):
        assert interdit not in D.CSS_DOCUMENT
    assert "·" not in "".join(tous)                                          # pas de point médian


def test_titres_des_calepinages():
    titres = re.findall(r"<figcaption>(.*?)</figcaption>", _scenes(V["decoupe"]))
    assert titres[0] == "B1, 2000 × 38, 43 % utilisés" and len(titres) == 6 and titres[1].startswith("T1, 2500 × 500")
    assert 'aria-label="Barre 1, 2000 × 38"' in V["decoupe"].elements[0].scene


def test_decoupe_montage_achats_explication():
    d, m, a, e = (texte(_scenes(V[k])) for k in ("decoupe", "montage", "achats", "explication"))
    assert "Surfaces nettes : K 5,24 m², G 0,86 m linéaires." in d and "5,04 m" in d and "54 m," not in d
    assert "deux rouleaux de 5 m" in d and "lot de six au magasin" in d
    assert "G12, 864" in d and "·" not in d
    assert "3 étapes" in m and "Fixer le caisson haut au mur" in m and "Outils à réunir" in m and "Comment percer" in m
    assert m.count("Contrôle") == 4 and m.count("Attention") == 1 + 1      # 4 contrôles, 1 attention (+ l'intro)
    assert "179,82 €" in a and "479,02 €" in a and "Total du meuble haut" in a and "Meuble bas" in a
    assert "Matériaux possibles" in e and "Choix laissé au constructeur" in e and "179,82 €" in e


# changements de forme voulus : textes retirés ou adaptés (décisions de la spec, ou rulings du rapport)
RETIRES = (
    "3 étapes, dans l'ordre",                         # intro : « À côté » devient « Dessous », plus la légende
    "8. Caisson haut", "9. Pose du caisson haut", "10. Finitions",          # ordre de travail : les étapes elles-mêmes
    "Le résultat de l’étape",                         # note sous le dessin : légende de l'intro du Montage
    "9.1Poser le caisson haut sur deux cales",        # son lien devient une phrase
    "Présenter : à deux", "deux cales de la hauteur",  # V6.6 : cales au vrai meuble bas (66)
    "Profondeur : un ruban adhésif",                  # V6.6 : parlait du plan et de la porte de l'ancien meuble bas
    "Une vue éclatée par sous-ensemble",              # légende des fiches : l'éclatée est dans Plans
    "Long.", "Larg.",                                  # en-têtes : « Longueur », « Largeur »
    "Le caisson haut, acheté seul",                   # section Achats : liens retirés
    "Charge : caisson vide ≈ 25 kg",                  # V6.8 : masse calculée
    "Tablette mélaminée blancheretenu",               # badge : « (retenu) »
    "Repère : origine",                               # note finale : chemins de l'ancien générateur
)


def _normalise(t):
    t = re.sub(r"^(8|9|10)\.(\d)(?=\D)", lambda m: f"{int(m[1]) - 7}.{m[2]}", t)     # V6.6 : étapes 1 à 3
    t = re.sub(r"^(\w+) — (.*?) · ", r"\1, \2 : ", t)
    return t.replace(" · ", ", ").replace(" → ", ", vers ")


def test_rien_ne_se_perd_de_l_ancienne_page():
    nouveau = texte(" ".join(_scenes(v) for v in V.values()))
    manque = [m for m in morceaux(VIEUX) if not m.startswith(RETIRES) and _normalise(m) not in nouveau]
    assert manque == []
    assert 'aria-label="Repère"' not in nouveau and "Repère : origine à l'angle nord-ouest" in nouveau


def test_fixation_au_mur_huit_consignes():
    m = V["montage"].elements[0].scene
    consignes = re.search(r'<h2>Fixer le caisson haut au mur</h2>.*?<ol class="pistes">(.*?)</ol>', m, re.S)[1]
    assert consignes.count("<li>") == 8 and 'href="#plans?k=elevation"' in m and 'href="#plans?k=coupe"' in m
    assert "six vis" in consignes and f"à {P.CARRELAGE}" in consignes


def test_pas_de_li_dans_les_etapes():
    """Un <li> dans une étape prendrait la pastille numérotée de .etapes li."""
    m = V["montage"].elements[0].scene
    for etape in re.findall(r"<ol class=\"etapes\".*?</ol>", m, re.S):
        assert etape.count("<li>") == 3


def test_cotes_des_faces_ancrees_par_attribut():
    """La cote d'en-tête d'une face est ancrée à droite : aucune règle CSS ne doit l'écraser (elle sortait du cadre)."""
    assert "text-anchor" not in re.search(r"\.ftx\{[^}]*\}", D.CSS)[0]
    assert 'class="fiche"' not in D.fiches() and not re.search(r"\.fiche(?![\w-])", D.CSS)      # .fiche est le panneau de la page
    assert 'class="ftx muted" x=' in D.fiches() and 'text-anchor="end"' in D.fiches()


def test_explication_sans_chemin_de_code():
    e = texte(V["explication"].elements[0].scene)
    assert "pieces/sdb" not in e and "3d/sdb" not in e and "Repère : origine" in e
