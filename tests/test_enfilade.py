"""Salon, enfilade (meubles/enfilade.py) : la fiche tient debout, et une cote changée se propage partout.

Aucune valeur du meuble n'est figée ici : changer une cote de la fiche ne doit pas casser les tests, sauf si le meuble ne
tient plus."""
import re
import types

from commun.journal import entrees
from commun.meuble import chiffrage, hors_tout
from commun.meuble_controles import arret, controler
from meubles import enfilade
from pieces.salon.amenagement import document as amenagement
from tests.outils import RACINE, charger_site, verifier_empreinte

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


def test_pieds_sous_les_fonds():
    for ch in enfilade.chiffrages():
        pieds = [p for p in ch["m"].planches if p.piece == "Pied"]
        assert len(pieds) == 4 * enfilade.N
        for p in pieds:
            fond = next(q for q in ch["m"].planches if q.piece == "Fond" and q.ou == p.ou)
            y = sum(p.y) / 2
            assert fond.y[0] <= y - enfilade.PLATINE[1] / 2 and y + enfilade.PLATINE[1] / 2 <= fond.y[1]


def test_les_vis_et_les_pieds_sont_controles():
    for ch in enfilade.chiffrages():
        titres = {a.titre: a.niveau for a in enfilade.controles(ch)}
        assert [n for t, n in titres.items() if t.startswith("Pieds")] == ["ok"]
        assert titres["Les vis tiennent dans leur bois sans ressortir"] == titres["Les vis de liaison restent accessibles"] == "ok"
    e = fiche_avec("VIS_LIAISON = dict(z=(35, 56)", "VIS_LIAISON = dict(z=(26, 56)")
    assert any("derrière la coulisse" in a.titre and a.niveau == "bloquant" for a in e.controles(e.chiffrer(e.RETENUE)))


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
    vues = e.vues("c")
    pages = {k: "".join(x.scene + x.fiche for x in v.elements) + v.fiche for k, v in vues.items()}
    for k in ("plans", "decoupe", "explication"):
        assert f"{e.CAISSON}" in re.sub(r"<[^>]+>", " ", pages[k]), k
    assert f'"d":"{e.CAISSON} × ' in pages["3d"] and f'"d":"{enfilade.CAISSON} × ' not in pages["3d"]
    assert not [a for a in controler(ch["m"]) if a.niveau == "bloquant"]


def test_une_planche_impossible_alerte_sans_casser_la_page():
    e = largeur(210)                                                  # les tablettes de chêne font 200
    vues = e.vues("c")
    (texte,) = [x.scene for x in vues["controles"].elements]
    assert "bloquant" in texte and re.search(r"Dessus \(E\d+\) : ne tient pas dans son panneau", texte)
    (achats,) = [x.scene for x in vues["achats"].elements]
    assert "Total incomplet" in achats


def test_vues_de_la_page():
    vues = enfilade.vues("c")
    assert set(vues) == {"plans", "iso", "3d", "decoupe", "montage", "achats", "controles", "explication"}
    metod = enfilade.metod_3d()
    assert hors_tout(metod.planches) == tuple(enfilade.METOD_MIXTE[k] for k in ("p", "l", "h"))
    assert not [a for a in controler(metod) if a.niveau == "bloquant"]


def texte(vue):
    """Ce qui se lit dans une vue, dessins compris, sans les données de la 3D."""
    html = re.sub(r"<script.*?</script>", "", "".join(e.scene + e.fiche for e in vue.elements) + vue.fiche, flags=re.S)
    return " ".join(re.findall(r'aria-label="([^"]*)"', html)) + re.sub(r"<[^>]+>", " ", html)


def test_chaque_composition_a_toutes_ses_vues():
    ids = [v.id for v in enfilade.DOCUMENT.variantes]
    assert ids[0] == enfilade.RETENUE["cle"].lower() and len(ids) == len(enfilade.VARIANTES) + 1
    assert set(ids) == set(enfilade.CACHE_RENDU.variantes) and enfilade.CACHE_RENDU.rendues == (ids[0],)
    pages = {i: {k: texte(v) for k, v in enfilade.vues(i).items()} for i in ids}
    for i, vues in pages.items():
        assert set(vues) == set(pages["c"])
        assert not [k for k, t in vues.items() if re.search(r"[{}]|\bNone\b", t)], i       # une valeur calculée oubliée
        assert i == "c" or all(vues[k] != pages["c"][k] for k in ("plans", "iso", "decoupe", "achats", "controles", "explication")
                               if (i, k) not in SANS_DIFFERENCE), (i, [k for k in vues if vues[k] == pages["c"][k]])
    assert [e.k for e in enfilade.vues("metod")["plans"].elements] == [e.k for e in enfilade.vues("c")["plans"].elements]
    for ch in enfilade.chiffrages():
        assert enfilade.euros(ch["total"]) in pages[ch["v"]["cle"].lower()]["achats"]
    assert enfilade.euros(enfilade.METOD_MIXTE["total"]) in pages["metod"]["achats"]
    assert "chêne" not in re.sub(r"décor chêne", "", pages["e"]["montage"] + pages["e"]["decoupe"])


# les plans cotés de B, D et E ont les mêmes lignes et les mêmes cotes que C : seules les couleurs changent
SANS_DIFFERENCE = {("b", "plans"), ("e", "plans"), ("b", "iso"), ("e", "iso")}


def test_la_butee_arrete_la_porte_nord():
    porte = enfilade.OUVERTS[0]
    for ch in enfilade.chiffrages():
        m = ch["m"]
        assert 90 <= arret(m, porte) < enfilade.angle_nord(m)
        (a,) = [a for a in controler(m, enfilade.obstacles(), ch) if a.titre.startswith(porte)]
        assert a.niveau == "ok", a
        assert not [a for a in controler(m, enfilade.obstacles(), ch) if "butée" in a.detail and "occupe la place" in a.titre]
        assert len([p for p in ch["ps"] if p["grp"] == "butee"]) == enfilade.BUTEE["couches"]


def test_document():
    d = enfilade.DOCUMENT
    assert (d.piece, d.id, d.type) == ("salon", "enfilade", "construction")
    assert enfilade.CHANGEMENTS[0][0] == enfilade.VERSION == d.variantes[0].version
    module = charger_site()
    assert d in next(p for p in module.SITE.pieces if p.id == "salon").documents
    assert [e.version for e in entrees(module.SITE) if e.document == "Enfilade"] == [c[0] for c in enfilade.CHANGEMENTS]
    (r,) = [r for r in module.REDIRECTIONS if r.ancienne == "salon-enfilade.html"]
    assert r.cible == "salon/enfilade/" and {v.split("?")[0] for v in r.ancres.values()} <= set(enfilade.vues("c"))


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
    assert "../amenagement/" in enfilade.vues("c")["explication"].elements[0].scene
