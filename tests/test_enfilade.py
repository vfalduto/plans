"""Salon, enfilade (meubles/enfilade.py) : la fiche tient debout, et une cote changée se propage partout.

Aucune valeur du meuble n'est figée ici : changer une cote de la fiche ne doit pas casser les tests, sauf si le meuble ne
tient plus."""
import re
import types

from commun.journal import entrees
from commun.meuble import chiffrage, hors_tout
from commun.meuble_controles import controler
from meubles import enfilade
from pieces.salon.amenagement import document as amenagement
from tests.outils import RACINE, balises, charger_site, verifier_empreinte

M = enfilade.meuble(enfilade.RETENUE)


def fiche_avec(ancien, neuf):
    """La fiche, une ligne changée dans son texte, sans toucher au fichier."""
    source = (RACINE / "meubles/enfilade.py").read_text(encoding="utf-8")
    assert source.count(ancien) == 1, ancien
    module = types.ModuleType("enfilade_essai")
    module.__file__ = enfilade.__file__
    exec(compile(source.replace(ancien, neuf), "enfilade_essai.py", "exec"), module.__dict__)
    return module


def largeur(cm):
    return fiche_avec(f'COTES("Largeur d\'un caisson", {enfilade.CAISSON},', f'COTES("Largeur d\'un caisson", {cm},')


def test_les_planches_font_les_cotes_hors_tout():
    for v in enfilade.VARIANTES:
        assert hors_tout(enfilade.meuble(v).planches) == (enfilade.P, enfilade.L, enfilade.Z1), v["cle"]


def test_rien_de_bloquant():
    alertes = controler(M, enfilade.obstacles())
    assert [a.titre for a in alertes if a.niveau == "bloquant"] == []
    assert all(a.niveau in ("bloquant", "verifier", "conseil", "ok") for a in alertes)


def test_achats():
    for v in enfilade.VARIANTES:
        ch = chiffrage(enfilade.meuble(v))
        assert ch["refusees"] == [] and ch["total"] == round(sum(li["q"] * li["pu"] for li in ch["lignes"]), 2)
        poses = [rep for pans in ch["cal"].values() for pan in pans for b in pan["bandes"] for rep, *_ in b["poses"]]
        sur_mesure = [p for p in ch["ps"] if enfilade.FORMATS[p["panneau"]].get("m2")]
        assert len(poses) + len(sur_mesure) == len(ch["ps"])          # chaque pièce est posée une fois


def test_une_largeur_changee_se_propage():
    e = largeur(enfilade.CAISSON - 2)
    ch, avant = e.chiffrer(e.RETENUE), enfilade.chiffrer(enfilade.RETENUE)
    dessus = lambda c: {p["L"] for p in c["ps"] if p["nom"] == "Dessus"}  # noqa: E731
    assert e.L == enfilade.L - 2 * e.N and dessus(ch) == {v - 2 for v in dessus(avant)}
    assert e.ENFILADE["y1"] - e.ENFILADE["y0"] == e.L                 # l'emprise sur le plan du salon
    vues = e.vues("")
    pages = {k: "".join(x.scene + x.fiche for x in v.elements) + v.fiche for k, v in vues.items()}
    for k in ("plans", "decoupe", "explication"):
        assert f"{e.CAISSON}" in re.sub(r"<[^>]+>", " ", pages[k]), k
    assert f'"d":"{e.CAISSON} × ' in pages["3d"] and f'"d":"{enfilade.CAISSON} × ' not in pages["3d"]
    assert not [a for a in controler(ch["m"]) if a.niveau == "bloquant"]


def test_une_planche_impossible_alerte_sans_casser_la_page():
    e = largeur(210)                                                  # les tablettes de chêne font 200
    vues = e.vues("")
    (texte,) = [x.scene for x in vues["controles"].elements]
    assert "bloquant" in texte and re.search(r"Dessus \(E\d+\) : ne tient pas dans son panneau", texte)
    (achats,) = [x.scene for x in vues["achats"].elements]
    assert "Total incomplet" in achats


def test_vues_de_la_page():
    vues = enfilade.vues("")
    assert set(vues) == {"plans", "iso", "3d", "decoupe", "montage", "achats", "controles", "explication"}
    (e,) = vues["3d"].elements
    choix = [o["value"] for o in balises(e.fiche, "option")]
    assert choix[0] == enfilade.RETENUE["cle"] and set(choix) == {v["cle"] for v in enfilade.VARIANTES} | {"METOD"}
    metod = enfilade.metod_3d()
    assert hors_tout(metod.planches) == tuple(enfilade.METOD_MIXTE[k] for k in ("p", "l", "h"))
    assert not [a for a in controler(metod) if a.niveau == "bloquant"]


def test_document():
    d = enfilade.DOCUMENT
    assert (d.piece, d.id, d.type) == ("salon", "enfilade", "construction")
    assert enfilade.CHANGEMENTS[0][0] == enfilade.VERSION == d.variantes[0].version
    module = charger_site()
    assert d in next(p for p in module.SITE.pieces if p.id == "salon").documents
    assert [e.version for e in entrees(module.SITE) if e.document == "Enfilade"] == [c[0] for c in enfilade.CHANGEMENTS]
    (r,) = [r for r in module.REDIRECTIONS if r.ancienne == "salon-enfilade.html"]
    assert r.cible == "salon/enfilade/" and {v.split("?")[0] for v in r.ancres.values()} <= set(enfilade.vues(""))


def test_rendus():
    assert [c.id for c in enfilade.CAMERAS] == [k for k, _ in enfilade.RENDUS]
    assert all((RACINE / chemin).is_file() for chemin in enfilade.CACHE_RENDU.code)
    verifier_empreinte("pieces.salon.piece", "meubles.enfilade")


def test_empreinte_des_rendus_ne_suit_que_les_volumes():
    """Un prix ou un texte changé ne refait aucune image ; une cote, si."""
    avant = enfilade.volumes_rendu()
    assert fiche_avec('RELEVE = "29/10/2026"', 'RELEVE = "01/01/2027"').volumes_rendu() == avant
    assert largeur(enfilade.CAISSON - 2).volumes_rendu() != avant


def test_le_salon_lit_la_fiche():
    assert amenagement.ENFILADE is enfilade.ENFILADE
    assert "../amenagement/" in enfilade.vues("")["explication"].elements[0].scene
