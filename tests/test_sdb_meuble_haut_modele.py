"""Le meuble haut (meubles/meuble_haut.py) : débit, découpe, chant, achats ; les mêmes résultats que l'ancien modèle de 3d/sdb/."""
from collections import Counter

from meubles import meuble_haut as H
from pieces.sdb.achats_communs import deux_meubles, total_haut
from tests.sdb_anciennes import ancien


def test_pieces_et_trous_comme_l_ancien_modele():
    """Mêmes pièces, à la même place, et mêmes trous que 3d/sdb/modele.py (V6.4), sauf les deux corrections de la V6.9 : les portes
    (patin et chants comptés, rainures à 10 du bord) et les vis des côtés, sorties des rainures."""
    M = ancien("modele")
    cotes = lambda b: tuple(round(v, 6) for v in (b.x0, b.x1, b.y0, b.y1, b.z0, b.z1)) + (b.rep,)  # noqa: E731
    vieilles = {b.nom: cotes(b) for b in M.PIECES if b.nom.startswith("ch_")}
    neuves = {b.nom: cotes(b) for b in H.PIECES}
    portes = {n for n in neuves if n.startswith("ch_porte")}
    assert {n for n in neuves if neuves[n] != vieilles[n]} == portes and len(portes) == 2 and set(neuves) == set(vieilles) and len(vieilles) == 17
    for n in portes:
        assert neuves[n][2:4] == vieilles[n][2:4] and round(neuves[n][1] - neuves[n][0], 6) == H.TH
    place = lambda t: tuple(round(t[k], 6) for k in "xyz") + (t["a"], t["b"], t["vis"])  # noqa: E731
    cotes_ = lambda t: t["a"].startswith("ch_cote") and t["vis"] == "vis40" and t["b"] in ("ch_dessus", "ch_dessous")  # noqa: E731
    tries = lambda trous, garde: Counter(place(t) for t in trous if t["a"].startswith("ch_") and garde(t))  # noqa: E731
    assert tries(H.TROUS, lambda t: not cotes_(t)) == tries(M.TROUS, lambda t: not cotes_(t))
    assert sum(map(cotes_, H.TROUS)) == sum(map(cotes_, M.TROUS)) == 12


def test_debit_comme_plan_py():
    reps = ["G12", "K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]
    nu = lambda p: {k: v for k, v in p.items() if k != "u" and (k, p["rep"]) != ("L", "K6")}  # noqa: E731  usinages et hauteur des portes : V6.9
    vieux = [p for p in ancien("plan").debit() if p["rep"] in reps]
    assert [nu(p) for p in H.lignes_debit()] == [nu(p) for p in vieux]
    assert [p["L"] for p in vieux + H.lignes_debit() if p["rep"] == "K6"] == [875, 868]
    assert [p["rep"] for p in H.lignes_debit()] == reps and sum(p["q"] for p in H.lignes_debit()) == 17


def test_pieces_posees_seules():
    poses = Counter(q[0] for c in H.plan_de_coupe().values() for pn in c["retenu"]["panneaux"] for q in pn.poses())
    assert poses == Counter({r["rep"]: r["q"] for r in H.lignes_debit()})


def test_chant_et_rouleaux():
    m = H.metres_chant()
    assert abs(m - 5.028) < 1e-3 and H.virg(m, 2) == "5,03"          # l'ancienne page écrivait « 54 m »
    assert H.rouleaux_chant() == 2 and H.rouleaux_chant() * H.CHANT["rouleau"] >= m * 1000 > H.CHANT["rouleau"]
    assert H.virg(0.86, 2) == "0,86" and H.virg(3.0, 2) == "3" and H.virg(5.24, 2) == "5,24"


def test_liste_d_achats_198_27():
    ls = H.articles()
    assert len(ls) == 13
    assert abs(sum(q * pu for _, _, q, pu, _ in ls) - 198.27) < 0.005 and round(total_haut(), 2) == round(H.total(), 2) == 198.27
    refs = [ref for _, ref, _, _, _ in ls]
    assert not {"5589927", H.VIS_MUR["ref"]} & set(refs)      # la fixation au mur n'est pas supposée : ni cheville ni vis au mur (V6.9)
    assert {H.PROFIL["ref"], H.CALES["ref"]} <= set(refs) and "Collé" in H.USINAGES["K7"]
    assert "5603010" not in refs                         # vernis : aucune étape du haut
    W = ancien("modele").WELDOM
    assert W["vis40"][4] in refs and W["silicone"][4] in refs
    assert next(n for _, ref, n, _, _ in ls if ref == H.CHANT["ref"]) == H.rouleaux_chant()
    assert H.quincaillerie_totale() == {"vis40": 54, "chant": 2, "cheville": 6, "colle": 1, "taquet": 24, "led": 1, "silicone": 1,
                                        "patins": 2}


def test_total_des_deux_meubles():
    h = deux_meubles({"bas": "", "haut": ""})
    for montant in ("299,20 €", "198,27 €", "497,47 €"):
        assert montant in h


def test_ancien_total_reste_celui_des_archives():
    pages = ancien("pages")
    assert abs(pages.prix()["total"] - 428.33) < 0.005
