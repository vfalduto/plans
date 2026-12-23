from pieces.entree import piece
from pieces.entree.amenagement import document, plum, victor


def test_piece():
    assert piece.SOL[0] == (0, 0)
    assert len(piece.SOL) == 8
    assert piece.H == 250
    assert {c.id for c in piece.CAMERAS} == {"iso_so", "iso_no", "iso_se", "banc", "couloir"}


def test_versions():
    assert document.VERSION == document.CHANGEMENTS[0][0]
    assert victor.VERSION == victor.CHANGEMENTS[0][0]


def test_cameras_communes():
    assert not hasattr(victor, "VUES")


def test_cameras_partagees():
    cams = {c.id: c for c in piece.CAMERAS}
    assert set(cams) == {"iso_so", "iso_no", "iso_se", "banc", "couloir"}
    assert cams["iso_no"].cible == (177, 190, 60)
    assert cams["banc"].focale == 17
    assert cams["banc"].yeux == 112


def test_positions_humains_victor():
    assert victor.POSITIONS_HUMAINS == {"couloir": (150, 95), "entree": (36, 300)}
    assert victor.HUMAINS["iso_no"] == "entree"


# ------------------------------------------------------------------ tâche 13 : vues Plan et Coupes
import re  # noqa: E402
from html import escape, unescape  # noqa: E402

import pytest  # noqa: E402

from commun import modele  # noqa: E402
from pieces.entree.amenagement import dessin_principale, dessin_victor, vues  # noqa: E402
from tests.outils import sans_version, RACINE, balises  # noqa: E402

FIXTURES = RACINE / "tests" / "fixtures" / "entree"
DESSINS = {
    "principale": (document, dessin_principale, ("plan", "coupe_a", "coupe_b", "coupe_c", "coupe_d")),
    "pax-couloir": (victor, dessin_victor, ("plan", "coupe_a", "coupe_b", "coupe_c", "coupe_d")),
}


def _sans_ajouts(svg):
    """Retire la classe plan/coupe et l'aria-label de la balise <svg> racine, seuls écarts avec les anciens dessins."""
    tete, reste = svg.split(">", 1)
    tete = re.sub(r' class="(plan|coupe)"', "", tete, count=1)
    tete = re.sub(r' aria-label="[^"]*"', "", tete, count=1)
    return tete + ">" + reste


@pytest.mark.parametrize("variante,dessin", [(v, d) for v, (_, _, ds) in DESSINS.items() for d in ds])
def test_dessins_inchanges(variante, dessin):
    M, module, _ = DESSINS[variante]
    svg = getattr(module, "plan_svg" if dessin == "plan" else dessin)(M)
    attendu = (FIXTURES / f"{variante}-{dessin}.svg").read_text(encoding="utf-8")
    assert svg.startswith('<svg class="plan"' if dessin == "plan" else '<svg class="coupe"')
    assert _sans_ajouts(svg) == _sans_ajouts(attendu)


@pytest.mark.parametrize("variante", DESSINS)
def test_dessins_sans_point_median(variante):
    # demande du client : pas de points médians ; les étiquettes séparent leurs parties par des virgules
    for cle in ("plan", "coupes"):
        v = vues.vues(variante)[cle]
        for texte in (v.fiche, *(t for e in v.elements for t in (e.scene, e.fiche))):
            assert "·" not in texte, (variante, cle, re.findall(r">([^<]*·[^<]*)<", texte))


def test_coupes():
    assert [e.k for e in vues.vues("principale")["coupes"].elements] == ["A", "B", "C", "D"]
    assert [e.k for e in vues.vues("pax-couloir")["coupes"].elements] == ["A", "B", "C", "D"]
    premier = vues.vues("principale")["coupes"].elements[0]
    assert premier.nom == "A mur nord"
    assert premier.titre == "Coupe A-A : mur nord"
    assert vues.vues("principale")["coupes"].outils == ("zoom", "mesure")


def _plan(variante):
    v = vues.vues(variante)["plan"]
    (e,) = v.elements
    return v, e


def test_plan_zones():
    v, e = _plan("principale")
    assert e.k == ""
    assert len(balises(e.scene, "rect", classe="zone")) == 3
    modeles = balises(e.fiche + v.fiche, "template")
    assert len(modeles) == 3 and all("data-meuble" in m for m in modeles)
    for z in balises(e.scene, "rect", classe="zone"):
        assert {"data-meuble", "tabindex", "role", "aria-label"} <= set(z)
    assert [z["data-meuble"] for z in balises(e.scene, "rect", classe="zone")] == [m["data-meuble"] for m in modeles]
    assert len(balises(_plan("pax-couloir")[1].scene, "rect", classe="zone")) == 4
    assert v.outils == ("zoom", "mesure")


def test_modele_de_zone():
    _, e = _plan("principale")
    assert 'href="#coupes?k=A"' in e.fiche
    assert 'href="#iso?k=so"' in e.fiche
    assert "95 × 38, h 45 cm" in e.fiche


def _zones_lues(variante):
    """Pour chaque zone du plan : son rectangle (x0, y0, x1, y1) et le texte des cotes de sa fiche."""
    _, e = _plan(variante)
    rects = balises(e.scene, "rect", classe="zone")
    cotes = re.findall(r'<template data-meuble="\d+"[^>]*><p class="cotes">([^<]*)</p>', e.fiche)
    lus = []
    for r, c in zip(rects, cotes, strict=True):
        x, y, l, h = (float(r[a]) for a in ("x", "y", "width", "height"))
        lus.append(((x, y, x + l, y + h), unescape(c)))
    return lus


# ce que montrent aujourd'hui les zones et leurs fiches (les valeurs que la tâche 13 avait recopiées de la maquette)
ZONES_ATTENDUES = {
    "principale": [((92, 0, 187, 38), "95 × 38, h 45 cm"), ((85, 170, 110, 291), "121 × 25, h 123 cm"),
                   ((110, 170, 185, 208), "75 × 35, h 237,6 cm")],
    "pax-couloir": [((73, 171, 194, 208), "121 × 37, h 53 cm"), ((73, 208, 110, 283), "75 × 35, h 237,6 cm"),
               ((95, 0, 185, 30), "90 × 30, h 80 cm"), ((0, 215, 9, 350), "mur ouest de l'entrée")],
}


@pytest.mark.parametrize("variante", DESSINS)
def test_zones_inchangees(variante):
    assert _zones_lues(variante) == ZONES_ATTENDUES[variante]


@pytest.mark.parametrize("variante", DESSINS)
def test_zone_confrontee_a_son_meuble(variante):
    """Chaque zone qui nomme un meuble a son emprise (sauf le bord qu'elle déclare) ; sa fiche en donne la longueur."""
    M = DESSINS[variante][0]
    meubles = [(z, getattr(M, z["meuble"])) for z in M.ZONES if "meuble" in z]
    assert len(meubles) >= 3
    for (rect, cotes), z in zip(_zones_lues(variante), M.ZONES, strict=True):
        if "meuble" not in z:
            continue
        m = getattr(M, z["meuble"])
        attendu = tuple(z.get(c, m[c]) for c in ("x0", "y0", "x1", "y1"))
        assert rect == attendu, (variante, z["meuble"])
        longueur = max(m["x1"] - m["x0"], m["y1"] - m["y0"])
        assert cotes.startswith(f"{longueur:g} × "), (variante, z["meuble"], cotes)


@pytest.mark.parametrize("variante,meuble,bord", [("principale", "BANC", "x1"), ("principale", "PENDERIE", "x1"),
                                                  ("pax-couloir", "CONSOLE", "x1"), ("pax-couloir", "CHAUSSURES", "z1")])
def test_zone_suit_son_meuble(monkeypatch, variante, meuble, bord):
    # un meuble retouché : sa zone et les cotes de sa fiche suivent, sans rien recopier
    M = DESSINS[variante][0]
    avant = dict(zip([z.get("meuble") for z in M.ZONES], _zones_lues(variante)))[meuble]
    monkeypatch.setattr(M, meuble, {**getattr(M, meuble), bord: getattr(M, meuble)[bord] + 10})
    apres = dict(zip([z.get("meuble") for z in M.ZONES], _zones_lues(variante)))[meuble]
    assert apres != avant, (variante, meuble, bord)
    if bord != "z1":
        assert apres[0] != avant[0]                          # l'emprise
    assert apres[1] != avant[1]                              # le texte des cotes


def test_fiche_plan():
    v, _ = _plan("principale")
    assert "Touchez un meuble pour afficher sa fiche." in v.fiche
    assert "Lecture du plan" not in v.fiche


def test_calques():
    v, e = _plan("principale")
    boutons = balises(v.fiche, "button", **{})
    calques = [b for b in boutons if "data-calque" in b]
    assert [b["data-calque"] for b in calques] == ["cotes", "passages", "coupes", "voisines", "annotations"]
    assert all(b["aria-pressed"] == "true" and b["type"] == "button" for b in calques)
    assert 'type="checkbox"' not in v.fiche + e.scene + e.fiche
    assert balises(v.fiche, "div", classe="calques")
    assert "Cotes" in v.fiche and "Annotations" in v.fiche
    assert "Légende" in v.fiche and 'class="legend"' in v.fiche


def test_aria_label_est_la_legende():
    _, e = _plan("principale")
    (svg,) = balises(e.scene, "svg")
    assert svg["aria-label"].startswith("Plan vu de dessus")
    for k, c in zip("ABC", vues.vues("principale")["coupes"].elements):
        assert balises(c.scene, "svg")[0]["aria-label"].startswith(f"Coupe à ")


def test_coupes_fiche_position():
    v = vues.vues("principale")["coupes"]
    assert "Position" in v.fiche
    traits = balises(v.fiche, "line", classe="sec")
    assert [t["data-k"] for t in traits] == ["A", "B", "C", "D"]
    assert [t["data-k"] for t in balises(vues.vues("pax-couloir")["coupes"].fiche, "line", classe="sec")] == ["A", "B", "C", "D"]


def test_vues_de_lecture_et_dessinees():
    for variante in ("principale", "pax-couloir"):
        v = vues.vues(variante)
        assert [cle for cle in v if cle not in ("3d", "controles")] == list(modele.VUES["amenagement"])
        assert list(v)[3] == "3d" and list(v)[-1] == "controles"
        for cle in ("iso", "camera", "explication"):
            assert v[cle].elements


def test_document():
    d = document.DOCUMENT
    assert (d.piece, d.id, d.nom, d.type) == ("entree", "amenagement", "Aménagement", "amenagement")
    assert [x.id for x in d.variantes] == ["principale", "pax-couloir"]
    assert d.variantes[0].version == document.VERSION and d.variantes[1].version == victor.VERSION
    teinte, pax, bois, plinthe, murs, coussin = d.options
    # V4.19 : essence du bois des meubles, et bois au choix pour la PAX (groupe « Bois » à la fin des laques)
    assert (bois.id, bois.css, bois.filtre, bois.defaut) == ("bois", "--bois", True, "bois_chene_miel")
    assert [(x.nom, x.grain) for x in bois.valeurs] == [("Chêne", "chene"), ("Chêne miel", "chene"), ("Noyer", "noyer")]
    assert [x.code for x in pax.valeurs if x.groupe == "Bois"] == [x.code for x in bois.valeurs]
    assert all(not x.grain for x in pax.valeurs if x.groupe != "Bois")
    assert (coussin.id, coussin.css, coussin.filtre, coussin.defaut) == ("coussin", "--coussin", True, victor.COUSSIN_DEFAUT)
    assert len(coussin.valeurs) == len(victor.COUSSIN_TEINTES)
    assert (plinthe.id, plinthe.css, plinthe.defaut) == ("plinthe", "--plinthe", document.PLINTHE_TEINTE)
    assert (murs.id, murs.css, murs.filtre, murs.defaut) == ("murs", "--mur", True, document.MUR_TEINTE)
    assert len(murs.valeurs) == 52
    assert (pax.id, pax.css, pax.filtre, pax.defaut) == ("pax", "--pax", True, document.PAX_TEINTE)
    assert all(x.groupe != "Peinture murale seulement" for x in pax.valeurs) and len(pax.valeurs) == 43
    assert (teinte.id, teinte.css, teinte.filtre, teinte.defaut) == ("teinte", "--india", True, plum.DEFAUT)
    assert len(teinte.valeurs) == 52
    india = next(x for x in teinte.valeurs if x.code == "color_india")
    assert india.couleur == "#F5D58C" and india.groupe == "Laque de façade seulement"
    assert "peinture à faire teinter" in india.note and india.lien == ""
    lin = next(x for x in teinte.valeurs if x.code == "color_lin")
    assert lin.groupe == "Laque et peinture murale" and lin.lien.endswith("2500P-S26")
    for variante in d.variantes:
        modele.verifier(d, d.generer(variante.id))


def test_plan_role_group():
    for variante, n in (("principale", 3), ("pax-couloir", 4)):
        _, e = _plan(variante)
        (svg,) = balises(e.scene, "svg")
        assert svg["role"] == "group" and svg["aria-label"]
        assert len(balises(e.scene, "rect", classe="zone")) == n
    # sans zones, le dessin reste l'image d'origine
    assert 'role="img"' in dessin_principale.plan_svg(document)


# ------------------------------------------------------------------ tâche 14 : vues Iso, Caméra et Explication
RENDUS_SITE = RACINE / "site" / "entree" / "amenagement" / "rendus"


def test_iso():
    for variante in ("principale", "pax-couloir"):
        v = vues.vues(variante)["iso"]
        assert [e.k for e in v.elements] == ["no", "ne", "so", "se"]
        actifs = {e.k: e.actif for e in v.elements}
        assert actifs["ne"] is False
        assert not (RENDUS_SITE / f"{variante}-iso_ne.jpg").exists()
        for e in v.elements:
            assert e.actif == (RENDUS_SITE / f"{variante}-iso_{e.k}.jpg").exists()
        so = next(e for e in v.elements if e.k == "so")
        (fig,) = balises(so.scene, "figure")
        imgs = balises(so.scene, "img")
        assert sans_version(imgs[0]["src"]) == f"rendus/{variante}-iso_so.jpg" and imgs[0]["alt"]
        assert imgs[1]["class"] == "calque" and imgs[1]["alt"] == ""
        assert f"rendus/{variante}-iso_so-masque.png" in imgs[1]["style"]
        assert "filter:url(#filtre-teinte)" in imgs[1]["style"]
        if variante == "principale" and (RENDUS_SITE / "principale-iso_so-masque-pax.png").exists():
            assert "rendus/principale-iso_so-masque-pax.png" in imgs[2]["style"]
            assert "filter:url(#filtre-pax)" in imgs[2]["style"]
        assert "Position" in v.fiche
        # un cône par coin rendu (pas NE), repéré par son coin : le JS pose `ici` sur celui de l'élément affiché
        assert [g["data-k"] for g in balises(v.fiche, "g", classe="pdv")] == [e.k for e in v.elements if e.actif]


def test_iso_alt_est_le_texte_des_rendus():
    v = vues.vues("principale")["iso"]
    so = next(e for e in v.elements if e.k == "so")
    assert dict(document.RENDUS)["iso_so"] == balises(so.scene, "img")[0]["alt"]


def test_camera_communes():
    for variante in ("principale", "pax-couloir"):
        v = vues.vues(variante)["camera"]
        assert [e.k for e in v.elements] == ["banc", "couloir"]
        assert all(e.actif for e in v.elements)
        banc = v.elements[0]
        assert "yeux à 112 cm, objectif 17 mm" in banc.fiche
        assert "yeux à 160 cm, objectif 17 mm" in v.elements[1].fiche
        assert sans_version(balises(banc.scene, "img")[0]["src"]) == f"rendus/{variante}-banc.jpg"
        assert "Position" in v.fiche
        assert [g["data-k"] for g in balises(v.fiche, "g", classe="pdv")] == ["banc", "couloir"]


def _explication(variante):
    (e,) = vues.vues(variante)["explication"].elements
    return e.scene


def test_explication_complete():
    scene = _explication("principale")
    (principes,) = re.findall(r'<ol class="principes">(.*?)</ol>', scene, re.S)
    assert principes.count("<li>") == 4
    total = round(sum(q * p for _, _, q, p in document.IKEA))
    assert re.search(rf"Total.*?≈ {total},00 €", scene, re.S)
    listes = re.findall(r'<ul class="liste">(.*?)</ul>', scene, re.S)
    # le bois à choisir, la conception des deux meubles, les points à vérifier (V4.30 : cale et haut de la PAX)
    assert [t.count("<li>") for t in listes] == [3, 5, 5, 17]
    assert "Portes pour ce caisson" in scene
    for variante in ("principale", "pax-couloir"):
        texte = _explication(variante)
        assert 'type="checkbox"' not in texte
        for interdit in ("Copier la liste", "À venir", "Vues 3D", "·"):
            assert interdit not in texte
        assert "Repère : x vers l'est" in texte
    victor_total = sum(q * p for _, _, q, p in victor.IKEA)
    assert re.search("Total.*?" + f"{victor_total:.2f}".replace(".", ",") + " €", _explication("pax-couloir"), re.S)
    (liste,) = re.findall(r'<ul class="liste">(.*?)</ul>', _explication("pax-couloir"), re.S)
    assert liste.count("<li>") == 12


def test_alt_sans_texte_visible():
    for variante, M in (("principale", document), ("pax-couloir", victor)):
        v = vues.vues(variante)
        for cle in ("iso", "camera", "explication"):
            for e in v[cle].elements:
                visible = re.sub(r'\balt="[^"]*"', "", e.scene + e.fiche + v[cle].fiche)
                for _, texte in M.RENDUS:
                    assert escape(texte, quote=True) not in visible and texte not in visible


def test_explication_liens_et_differences():
    scene = _explication("principale")
    # principe 0 (banc) : première zone du plan, `data-meuble="0"`
    assert 'href="#plan?k=0"' in scene
    assert scene.count("Montrer sur le plan") == len({z["principe"] for z in document.ZONES})
    zones = [z["data-meuble"] for z in balises(vues.vues("principale")["plan"].elements[0].scene, "rect", classe="zone")]
    for k in re.findall(r'href="#plan\?k=(\d+)"', scene):
        assert k in zones
    v = _explication("pax-couloir")
    assert "Différences avec la version principale" in v and "Version PAX couloir" in v
    # le tableau lit les deux modèles : ses cotes ne sont écrites nulle part dans vues.py
    tableau = v[v.index("Différences avec la version principale"):]
    tableau = tableau[:tableau.index("</table>")]
    b, c, pe = document.BANC, document.CHAUSSURES, document.PENDERIE
    for attendu in (f'Banc {b["x1"] - b["x0"]} × {b["y1"] - b["y0"]}', f'PAX {pe["x1"] - pe["x0"]} × {pe["caisson"]}',
                    f'coin R {document.ANGLE["r"]}', f"≈ {document.PAIRES} paires", f"≈ {victor.PAIRES} paires",
                    f'{c["x0"]} (devant le meuble à chaussures)', f'{victor.PENDERIE["x0"]} (devant la penderie)'):
        assert attendu in tableau, attendu
    # dits « identiques dans les deux versions » sous le tableau
    for nom in ("PATERES", "PATERE", "APPLIQUE", "MIROIR", "INTERPHONE", "INDIA"):
        assert getattr(document, nom) == getattr(victor, nom), nom
    assert all(document.CADRES[k] == victor.CADRES[k] for k in ("l", "h", "ecart", "colonnes", "rangs"))


def test_liens_internes_connus():
    """Aucun lien relatif ne vise une page que rien ne génère (principale.html) : seulement `./`, pax-couloir.html ou la page du banc."""
    for variante in ("principale", "pax-couloir"):
        for cle, v in vues.vues(variante).items():
            for e in v.elements:
                for a in balises(e.scene + e.fiche + v.fiche, "a"):
                    href = a.get("href", "")
                    if href.startswith(("#", "rendus/")) or cle == "controles" and href.startswith("https://"):   # sources
                        continue
                    if href.startswith("https://") and href in str(document.meuble_chaussures.CONCEPTION):                     # sources
                        continue
                    assert href in ("./", "pax-couloir.html", "../banc-entree/"), (variante, cle, href)
    assert 'href="./"' in _explication("pax-couloir")


def _a_une_regle(classe, css):
    """Vrai si `css` a une règle qui vise exactement `.classe` (pas `.classe-t`)."""
    return re.search(rf"\.{re.escape(classe)}(?![\w-])", css) is not None


@pytest.mark.parametrize("variante,vue", [(v, cle) for v in DESSINS for cle in ("plan", "coupes")])
def test_entree_dessins_styles(variante, vue):
    """Chaque classe portée par un élément d'un dessin (plan ou coupe) a une règle dans dessins.css ou site.css.

    dessins.css est filtré comme le fait la construction : CSS du document, classes lues dans toutes les variantes.
    Un `<rect>` sans règle est rempli en noir (la penderie de Victor, sans `.talli`, l'était)."""
    from commun.construction import _dessins
    from commun.css_dessins import css_dessins
    toutes = [t for v in DESSINS for t in _dessins(vues.vues(v))]
    dessins_css = css_dessins(document.DOCUMENT.css, toutes, ".d-entree")
    site_css = (RACINE / "commun/site.css").read_text(encoding="utf-8")
    for e in vues.vues(variante)[vue].elements:
        # la classe de la balise <svg> elle-même (plan, coupe) n'est qu'un repère : on lit les éléments qu'elle contient
        interieur = e.scene.split(">", 1)[1]
        classes = {c for m in re.findall(r'class="([^"]+)"', interieur) for c in m.split()}
        assert {"w", "dim"} <= classes, (variante, vue, e.k)
        sans_regle = sorted(c for c in classes if not _a_une_regle(c, dessins_css) and not _a_une_regle(c, site_css))
        assert sans_regle == [], (variante, vue, e.k, sans_regle)


def test_entree_legende_et_mini_plan_styles():
    from commun.css_dessins import css_dessins
    # la fiche (légende, mini-plan) est lue avec les scènes : ses classes gardent leurs règles
    v = vues.vues("principale")["plan"]
    css = css_dessins(document.DOCUMENT.css, [v.fiche, *(e.fiche for e in v.elements)], ".d-entree")
    assert ".d-entree .legend svg{width:26px;height:14px;flex:none}" in css
    # le mini-plan de la fiche (sol, ouvertures) est stylé par commun/site.css
    site_css = (RACINE / "commun/site.css").read_text(encoding="utf-8")
    assert ".mini .sol{" in site_css and ".mini .ouv{" in site_css
