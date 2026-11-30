"""Gabarit de page commun, vérifié sur le document d'essai."""
import dataclasses
import importlib.util
import json
import re

from outils import RACINE, balises

from commun.css_dessins import css_dessins
from commun.gabarit import adresse, menu, page_document, page_simple, relatif
from commun.modele import VUES, Option, Piece, Site, Valeur


def _charger_essai():
    spec = importlib.util.spec_from_file_location("essai_document", RACINE / "tests/fixtures/essai/document.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ESSAI = _charger_essai()
DOC = ESSAI.DOCUMENT


def _page(variante="a", doc=DOC):
    v = next(x for x in doc.variantes if x.id == variante)
    return page_document(ESSAI.SITE, doc, v, doc.generer(v.id))


def _entre(html, debut, fin):
    return html.split(debut, 1)[1].split(fin, 1)[0]


def _json(html, id):
    return json.loads(_entre(html, f'<script type="application/json" id="{id}">', "</script>"))


def test_onglets_dans_l_ordre():
    onglets = _entre(_page(), '<nav class="vues"', "</nav>")
    assert [a["data-vue"] for a in balises(onglets, "a")] == ["plan", "coupes", "iso", "camera", "explication"]


def test_onglet_vide_grise():
    iso = balises(_page(), "a", **{"data-vue": "iso"})
    assert len(iso) == 1
    assert iso[0].get("aria-disabled") == "true"
    assert iso[0].get("title") == "Pas encore rendu"
    plan = balises(_page(), "a", **{"data-vue": "plan"})[0]
    assert "aria-disabled" not in plan


def test_comparer_et_avec():
    trois = _page()
    assert balises(trois, "select", id="c-variante")
    assert balises(trois, "button", id="c-comp")
    assert balises(trois, "select", id="c-autre")
    assert "hidden" in balises(trois, "label", classe="b-avec")[0]

    deux = _page(doc=dataclasses.replace(DOC, variantes=DOC.variantes[:2]))
    assert balises(deux, "button", id="c-comp")
    assert not balises(deux, "select", id="c-autre")

    seule = _page(doc=dataclasses.replace(DOC, variantes=DOC.variantes[:1]))
    assert not balises(seule, "select", id="c-variante")
    assert not balises(seule, "button", id="c-comp")
    assert not balises(seule, "select", id="c-autre")


def test_adresses():
    assert adresse(DOC, "a") == "essai/amenagement/"
    assert adresse(DOC) == "essai/amenagement/"
    assert adresse(DOC, "b") == "essai/amenagement/b.html"

    assert relatif("commun/site.css", "essai/amenagement/b.html") == "../../commun/site.css"
    assert relatif("commun/site.css", "essai/amenagement/") == "../../commun/site.css"
    assert relatif("essai/amenagement/", "essai/amenagement/b.html") == "./"
    assert relatif("essai/amenagement/b.html", "index.html") == "essai/amenagement/b.html"

    page_b = _page("b")
    assert [x["href"] for x in balises(page_b, "link", rel="stylesheet") if "site.css" in x["href"]] == ["../../commun/site.css"]
    assert [x["src"] for x in balises(page_b, "script") if "src" in x] == ["../../commun/site.js"]
    assert "defer" in balises(page_b, "script", src="../../commun/site.js")[0]
    assert _json(page_b, "variantes") == [["a", "A", "./"], ["b", "B", "b.html"], ["c", "C", "c.html"]]


def test_menu_courant():
    rail = menu(ESSAI.SITE, ("essai", "amenagement"), "essai/amenagement/b.html")
    assert balises(rail, "nav", id="rail")
    assert balises(rail, "button", id="b-rail")
    assert [x["href"] for x in balises(rail, "a", **{"aria-current": "page"})] == ["./"]
    assert "Journal des changements" in rail
    assert balises(rail, "a", href="../../journal.html")
    assert '<svg class="plan' not in rail
    assert '<svg class="plan' not in _entre(_page(), '<nav class="rail', "</nav>")


def test_choix_du_document():
    assert not balises(_page(), "select", id="c-doc")
    porte = dataclasses.replace(DOC, id="porte", nom="Porte", type="construction")
    site = Site((Piece("essai", "Essai", (DOC, porte)),))
    v = DOC.variantes[1]
    page = page_document(site, DOC, v, DOC.generer(v.id))
    assert balises(page, "select", id="c-doc")
    assert [(o["value"], "selected" in o) for o in balises(_entre(page, 'id="c-doc"', "</select>"), "option")] == [
        ("./", True), ("../porte/", False)]
    assert balises(menu(site, None, "index.html"), "a", href="essai/porte/", title="Porte (construction)")


def test_sans_js():
    # le doctype reste en tête : sans lui, le navigateur passe en mode quirks
    assert _page().startswith('<!doctype html>\n<html lang="fr" class="sans-js"')


def test_script_de_tete_avant_les_feuilles():
    # pas de flash des vues : le script en ligne pose html.js et html[data-vue] avant toute feuille de style
    for page, vues in ((_page("b"), '["plan", "coupes", "iso", "camera", "explication"]'),
                       (page_simple(ESSAI.SITE, "Journal", "", "journal.html"), "[]")):
        tete = _entre(page, "<head>", "</head>")
        assert "<script>" in tete
        assert tete.index("<script>") < tete.index("<link")
        script = _entre(tete, "<script>", "</script>")
        assert vues in script and "sans-js" in script and "data-vue" in script


def test_css_une_regle_par_vue():
    css = (RACINE / "commun/site.css").read_text(encoding="utf-8")
    assert "html:not(.sans-js) .contenu > .vue{display:none}" in css
    for k in {v for vues in VUES.values() for v in vues}:
        assert f'html[data-vue="{k}"] .contenu > .vue[data-vue="{k}"]' in css, k


def test_textes_interdits():
    for v in ("a", "b", "c"):
        page = _page(v)
        for interdit in ('type="checkbox"', "Copier la liste", "À venir", "prefers-color-scheme",
                         "Lecture du plan", "Lecture de la coupe"):
            assert interdit not in page, (v, interdit)


def test_filtre_et_panneau_des_options():
    page = _page("b")
    # un filtre par option recolorée, à la valeur d'origine (v1 #EEEBE3, clarté de référence 0,80)
    (filtre,) = balises(page, "filter", id="filtre-teinte")
    pentes = re.findall(r'<feFunc([RGB]) type="linear" slope="([\d.]+)"', _entre(page, 'id="filtre-teinte"', "</filter>"))
    assert [c for c, _ in pentes] == ["R", "G", "B"]
    assert [float(p) for _, p in pentes] == [round(int(h, 16) / 255 / 0.8, 4) for h in ("EE", "EB", "E3")]
    # le panneau est vide : site.js le remplit
    (panneau,) = balises(page, "div", id="panneau-options")
    assert panneau["role"] == "dialog" and "hidden" in panneau
    assert balises(page, "div", id="voile-options")
    assert 'id="n-options"' in page
    # une page sans option n'a ni filtre ni panneau
    simple = page_simple(ESSAI.SITE, "Journal", "<p>x</p>", "journal.html")
    assert "filtre-" not in simple and "panneau-options" not in simple


def test_corps_et_donnees():
    page = _page("b")
    corps = balises(page, "body")[0]
    assert (corps["data-type"], corps["data-piece"], corps["data-document"], corps["data-variante"]) == (
        "amenagement", "essai", "amenagement", "b")
    assert [o["id"] for o in _json(page, "options")] == ["teinte", "table", "bois"]
    assert _json(page, "options")[0]["css"] == "--teinte"
    assert list(_json(page, "noms-vues")) == ["plan", "coupes", "iso", "camera", "explication"]
    assert balises(page, "button", id="c-options")
    assert balises(page, "a", classe="version", href="historique.html")
    assert "V0.3" in _entre(page, 'class="b-case version"', "</a>")


def test_sections():
    page = _page("b")
    sections = balises(page, "section", classe="vue")
    assert [s["data-vue"] for s in sections] == ["plan", "coupes", "iso", "camera", "explication"]
    assert sections[0]["data-outils"] == "zoom mesure"
    assert all(s["data-vide"] == "Pas encore rendu" for s in sections)

    coupes = _entre(page, '<section class="vue" data-vue="coupes"', "</section>")
    assert [e["data-k"] for e in balises(coupes, "div", classe="element")] == ["A", "B", "C", "D"]
    assert [b["data-k"] for b in balises(coupes, "button") if "data-k" in b] == ["A", "B", "C", "D"]
    assert [e["data-k"] for e in balises(coupes, "div", classe="fiche-element")] == ["A", "B", "C", "D"]
    assert balises(coupes, "div", classe="outils") and balises(coupes, "button", classe="b-mesure")
    assert balises(coupes, "div", classe="bandeau")
    assert balises(coupes, "aside", classe="fiche")

    camera = _entre(page, '<section class="vue" data-vue="camera"', "</section>")
    assert not balises(camera, "div", classe="segments")
    assert not balises(camera, "button", classe="b-mesure")

    explication = _entre(page, '<section class="vue" data-vue="explication"', "</section>")
    assert balises(explication, "article", classe="lecture")
    assert not balises(explication, "div", classe="scene")
    assert not balises(explication, "aside", classe="fiche")

    iso = _entre(page, '<section class="vue" data-vue="iso"', "</section>")
    assert "Pas encore rendu" in iso


def test_titre_de_fiche_autour_du_bouton():
    coupes = _entre(_page("b"), '<section class="vue" data-vue="coupes"', "</section>")
    tete = _entre(coupes, '<aside class="fiche">', '<div class="fiche-corps">')
    assert tete == ('<h2 class="fiche-titre"><button type="button" class="fiche-tete" aria-expanded="false">'
                    '<span class="fiche-nom">Coupe A-A</span><i class="chevron"></i></button></h2>')


def test_segment_inactif():
    doc = dataclasses.replace(DOC, generer=lambda v: {
        **DOC.generer(v),
        "coupes": dataclasses.replace(DOC.generer(v)["coupes"], elements=[
            dataclasses.replace(e, actif=e.k != "B") for e in DOC.generer(v)["coupes"].elements]),
    })
    coupes = _entre(_page(doc=doc), '<section class="vue" data-vue="coupes"', "</section>")
    b = balises(coupes, "button", **{"data-k": "B"})[0]
    assert "disabled" in b and b["title"] == "Pas encore rendu"
    assert "disabled" not in balises(coupes, "button", **{"data-k": "A"})[0]


def test_page_simple():
    page = page_simple(ESSAI.SITE, "Journal des changements", "<p>Rien</p>", "journal.html")
    assert page.startswith('<!doctype html>\n<html lang="fr" class="sans-js">')
    assert balises(page, "link", rel="stylesheet", href="commun/site.css")
    assert balises(page, "a", href="journal.html", **{"aria-current": "page"})
    assert not balises(page, "nav", classe="vues")
    historique = page_simple(ESSAI.SITE, "Historique", "", "essai/amenagement/historique.html",
                             courant=("essai", "amenagement"))
    assert balises(historique, "a", href="./", **{"aria-current": "page"})


def test_page_lie_les_dessins():
    # avec css : dessins.css avant site.css (les surcharges de site.css gagnent), classe d-<piece> sur main.contenu
    avec = dataclasses.replace(DOC, css=".room{fill:red}")
    html = _page(doc=avec)
    tete = _entre(html, "<head>", "</head>")
    assert '<link rel="stylesheet" href="dessins.css">' in tete
    assert tete.index('href="dessins.css"') < tete.index("commun/site.css")
    (main,) = balises(html, "main")
    assert main["class"].split() == ["contenu", f"d-{DOC.piece}"]
    # sans css : rien
    sans = _page()
    assert "dessins.css" not in sans
    (main,) = balises(sans, "main")
    assert main["class"] == "contenu"


CSS = """
/* commentaire */
svg text{fill:black}
.room{fill:red;fill-opacity:.18}
.w, .absente{fill:blue}
.absente{fill:green}
body .w{fill:pink}
@media (max-width:600px){.room{fill:none}}
.w .room{stroke:red}
"""
DESSINS = ['<svg><rect class="room w"/></svg>', '<g class="room"/>']


def test_css_dessins():
    sortie = css_dessins(CSS, DESSINS, ".d-entree")
    assert ".d-entree .room{fill:red;fill-opacity:.18}" in sortie
    assert ".d-entree .w{fill:blue}" in sortie        # le sélecteur à classe absente est écarté, pas la règle
    assert ".d-entree .w .room{stroke:red}" in sortie
    assert "@media" not in sortie and "none" not in sortie    # @media retiré
    assert "svg text" not in sortie                         # règle sans classe retirée
    assert "absente" not in sortie                          # classe absente des dessins
    assert "pink" not in sortie                             # règle visant body
    assert "commentaire" not in sortie


def test_css_dessins_regle_repetee():
    # le CSS d'un document réunit celui de ses variantes, qui partagent leurs règles communes : chacune une seule fois
    sortie = css_dessins(CSS + CSS + ".w{fill:teal}", DESSINS, ".d-entree")
    assert sortie.count(".d-entree .room{fill:red;fill-opacity:.18}") == 1
    assert sortie.count(".d-entree .w{fill:blue}") == 1
    assert sortie.endswith(".d-entree .w{fill:teal}")      # une règle différente, même sélecteur, reste à sa place



def test_css_dessins_classe_au_nom_d_element():
    # seul un sélecteur d'élément est refusé : une classe nommée comme un élément garde sa règle
    css = (".table{fill:teal}.table-basse{fill:olive}.porte.h1{stroke:red}rect.nav{fill:navy}"
           "table .x{fill:pink}html[data-options] .x{fill:pink}.x h2{fill:pink}.x:not(button){fill:pink}")
    dessins = ['<rect class="table table-basse porte h1 nav x"/>']
    sortie = css_dessins(css, dessins, ".d-salon").split("\n")
    assert sortie == [".d-salon .table{fill:teal}", ".d-salon .table-basse{fill:olive}",
                      ".d-salon .porte.h1{stroke:red}", ".d-salon rect.nav{fill:navy}"]


LAMPE = Option("lampe", "Lampe", ("plafond",), "choix", "eteinte",
               (Valeur("allumee", "Allumée", rendue=False), Valeur("eteinte", "Éteinte")), "Visible sur le plan.")
AVEC_LAMPE = dataclasses.replace(DOC, options=DOC.options + (LAMPE,))


def test_choix_etat_par_defaut():
    (html,) = balises(_page(doc=AVEC_LAMPE), "html")
    assert "lampe:eteinte" in html["data-options"].split()


def test_choix_regles():
    tete = _entre(_page(doc=AVEC_LAMPE), "<head>", "</head>")
    assert tete.index("<style>") > tete.index("commun/site.css")
    style = _entre(tete, "<style>", "</style>")
    assert 'html:not([data-options~="lampe:allumee"]) [data-si~="lampe:allumee"]{display:none!important}' in style
    assert 'html:not([data-options~="lampe:eteinte"]) [data-si~="lampe:eteinte"]{display:none!important}' in style


def test_choix_script_de_tete():
    tete = _entre(_page(doc=AVEC_LAMPE), "<head>", "</head>")
    scripts = re.findall(r"<script>(.*?)</script>", tete)
    assert len(scripts) == 2
    assert tete.index("<script>" + scripts[1]) < tete.index("<link")
    for attendu in ('"plans:"', '"lampe": ["eteinte", "allumee", "eteinte"]', '"essai/amenagement"'):
        assert attendu in scripts[1], attendu


def test_choix_json():
    lampe = next(o for o in _json(_page(doc=AVEC_LAMPE), "options") if o["id"] == "lampe")
    allumee, eteinte = lampe["valeurs"]
    assert allumee["rendue"] is False
    assert "rendue" not in eteinte


def test_sans_choix_rien_de_neuf():
    page = _page(doc=dataclasses.replace(DOC, options=(ESSAI.TEINTE,)))
    assert "data-options=" not in page
    assert "data-si~=" not in page
    assert len(re.findall(r"<script>", page)) == 1
    attendu = dataclasses.asdict(ESSAI.TEINTE)
    for v in attendu["valeurs"]:
        del v["rendue"], v["grain"]
    assert _json(page, "options")[0] == json.loads(json.dumps(attendu))
    assert "data-grains" not in page and ".grain" not in page


def test_veinage():
    """V4.19 : une option à filtre dont des valeurs ont un veinage pose son état dans html[data-grains] et une règle par
    valeur veinée dans l'en-tête ; site.js suit le choix."""
    bois = Option("essence", "Bois", ("meubles",), "nuancier", "miel",
                  (Valeur("clair", "Chêne", "#C29B6E", grain="chene"), Valeur("miel", "Chêne miel", "#B07A45", grain="chene"),
                   Valeur("noyer", "Noyer", "#6A4630", grain="noyer"), Valeur("blanc", "Blanc", "#FFFFFF")),
                  "Rendus.", css="--bois", filtre=True)
    page = _page(doc=dataclasses.replace(DOC, options=DOC.options + (bois,)))
    (html,) = balises(page, "html")
    assert html["data-grains"] == "essence:miel"
    tete = _entre(page, "<head>", "</head>")
    assert 'html[data-grains~="essence:noyer"] .rendu .grain[data-g="essence:noyer"]{display:block}' in tete
    assert 'html[data-grains~="essence:miel"] .rendu .grain[data-g="essence:chene"]{display:block}' in tete
    assert "essence:blanc" not in tete
    valeurs = next(o for o in _json(page, "options") if o["id"] == "essence")["valeurs"]
    assert [v.get("grain") for v in valeurs] == ["chene", "chene", "noyer", None]
