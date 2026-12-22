"""La porte coulissante proposée pour le cellier, dans l'Explication : pourquoi cette épaisseur, le mur vu de près, les trois positions, la
découpe, le montage, les achats, l'essai.

Toutes les cotes viennent de modele.py (PORTE, ENCOCHES, blocs de l'enveloppe) ; la découpe et les achats en sont tirés. Prix relevés
le 22/12/2026. Rien n'est construit ; la porte est à essayer avant.
"""
from html import escape

from pieces.cuisine import modele as M
from pieces.cuisine.amenagement import reprise
from pieces.cuisine.amenagement.options import PORTE_CELLIER, marque
from pieces.cuisine.dessin import f, rect, text, virg

FEUILLE = (244, 122)         # panneau de contreplaqué acheté
BARRE, TRAIT = 240, 0.4      # tasseau acheté ; largeur d'un trait de scie
FERRURE = "https://slidup.fr/slid-up-110/283-systeme-coulissant-slid-up-110-pour-2-portes-de-placard-rail-12-m-45-kg.html"
BRICO = "https://www.bricodepot.fr/p/"
PETITES_PIECES, PEINTURE = 45, 40        # estimés, pas relevés
FORCE_ESSAI, FORCE_LIMITE = 0.6, 1.2     # kg à la poignée : seuil de l'essai, et calcul de ce qui soulève une roue


def _bloc(nom):
    return next(b for b in M.ENVELOPPE if b.nom == nom)


def _n(v):
    """Cote de découpe, au millimètre."""
    return round(v, 1)


# ------------------------------------------------------------------ découpe
def pieces_plates():
    """[(nom, nombre, longueur, largeur, feuille)] : tout ce qui se coupe dans le contreplaqué de 1,8."""
    mur, linteau, joue, cale, gousset = (_bloc(n) for n in ("cloison_cellier", "linteau_cellier", "joue_cellier", "cale_cellier", "gousset_cellier_1"))
    p = M.PORTE
    return [("porte", 2, p["h"], p["l"], 1), ("joue", 1, joue.z1 - joue.z0, joue.y1 - joue.y0, 1),
            ("mur", 1, mur.z1 - mur.z0, mur.y1 - mur.y0, 2), ("linteau", 1, linteau.y1 - linteau.y0, linteau.z1 - linteau.z0, 2),
            ("cale du fond", 1, cale.z1 - cale.z0, _n(cale.x1 - cale.x0), 2),
            ("gousset", 3, _n(gousset.z1 - gousset.z0), _n(gousset.x1 - gousset.x0), 2)]


def calepinage(feuille):
    """[(nom, x, y, longueur, largeur)] sur une feuille : des bandes l'une sous l'autre, une pièce courte à la suite d'une autre."""
    res, y = [], 0
    for nom, nb, long, large, n in pieces_plates():
        for _ in range(nb if n == feuille else 0):
            bouts = {}                       # fin de chaque bande : y -> (x libre, hauteur de la bande)
            for _, x, yb, lo, la in res:
                bouts[yb] = (_n(x + lo + TRAIT), max(la, bouts.get(yb, (0, 0))[1]))
            suite = next(((x, yb) for yb, (x, la) in sorted(bouts.items(), reverse=True) if la >= large and x + long <= FEUILLE[0]), None)
            res.append((nom, *(suite or (0, y)), long, large))
            if not suite:
                y = round(y + large + TRAIT, 2)
    return res


def tasseaux():
    """[(nom, longueur)] des tasseaux du mur et du linteau."""
    noms = {"sol": "au sol", "fond_bas": "mur du fond, sous les tuyaux", "fond_milieu": "mur du fond, au-dessus des tuyaux",
            "avant_bas": "derrière le fileur de B6", "fond_haut": "mur du fond, derrière H5", "avant_haut": "derrière le fileur de H5",
            "plafond": "au plafond, côté cuisine", "linteau": "au plafond, côté cellier"}
    return [(noms[b.nom.removeprefix("tasseau_cellier_")], _n(max(b.x1 - b.x0, b.y1 - b.y0, b.z1 - b.z0)))
            for b in M.ENVELOPPE if b.nom.startswith("tasseau_cellier_")]


def barres():
    """Les tasseaux rangés dans des barres achetées : la plus longue d'abord, dans la première barre où elle tient."""
    res = []
    for _, long in sorted(tasseaux(), key=lambda t: -t[1]):
        barre = next((b for b in res if sum(b) + TRAIT * len(b) + long <= BARRE), None)
        if barre is None:
            res.append(barre := [])
        barre.append(long)
    return res


# ------------------------------------------------------------------ achats
def achats():
    """[(quoi, pour quoi, nombre, prix à l'unité, adresse, d'où vient le prix)]."""
    fiche = "lu sur la fiche"
    return [
        ("Ferrure SLID'UP 110 pour 2 portes, rail double de 120 (SU5103)", "le rail, 4 chariots, 2 arrêts", 1, 55.01, FERRURE, fiche),
        ("Contreplaqué de 1,8, 244 × 122", "portes et joue ; mur, linteau, cale et goussets", max(p[4] for p in pieces_plates()), 112.50,
         BRICO + "3663602840565/panneau-contreplaque-l-244-x-l-122-cm-x-ep-18-mm", fiche),
        (f"Tasseau de {virg(M.TASSEAU)} × {virg(M.TASSEAU)}, {BARRE} de long", "tient le mur et le linteau", len(barres()), 13.50,
         BRICO + "3663602859628/tasseau-en-sapin-du-nord-rabote-l-2-40-m-section-44-x-44-mm", fiche),
        (f"Chevron de {virg(M.CHEVRON_P)} × {virg(M.CHEVRON_H)}, {BARRE} de long", "porte le rail ; à choisir bien droit", 1, 15.90,
         BRICO + "3663602860624/chevron-bois-brut-l-2400-x-l-75-x-ep-63-mm", "vu dans un résultat de recherche"),
        ("Poignée creuse ronde", "profondeur à vérifier : 1,5 au plus", 2, 9.99,
         "https://www.leroymerlin.fr/produits/poignee-cuvette-ronde-noir-58mm-92624944.html", "vu pour une autre couleur"),
    ]


def total():
    return round(sum(n * p for _, _, n, p, *_ in achats()), 2)


def prix_essai():
    """La ferrure et le chevron : ce qu'il faut acheter pour l'essai, hors deux chutes de panneau."""
    a = achats()
    return a[0][3] + a[3][3]


def _euros(v):
    return f"{v:.2f}".replace(".", ",") + " €"


# ------------------------------------------------------------------ dessins (k points par cm, origine déplacée)
class _Vue:
    def __init__(self, k, x0, y0, x1, y1, bord=(0, 0, 0, 0)):
        self.k, self.x0, self.y0 = k, x0, y0
        g, h, d, b = bord
        self.boite = f"{f(-g)} {f(-h)} {f(round((x1 - x0) * k + g + d, 1))} {f(round((y1 - y0) * k + h + b, 1))}"
        self.o = []

    def x(self, v):
        return round((v - self.x0) * self.k, 1)

    def y(self, v):
        return round((v - self.y0) * self.k, 1)

    def rect(self, x0, x1, y0, y1, cls):
        self.o.append(rect(self.x(x0), self.y(y0), self.x(x1), self.y(y1), cls))

    def ligne(self, a, b, cls):
        self.o.append(f'<line class="{cls}" x1="{f(self.x(a[0]))}" y1="{f(self.y(a[1]))}" x2="{f(self.x(b[0]))}" y2="{f(self.y(b[1]))}"/>')

    def mot(self, x, y, t, cls="lbl", ancre="middle"):
        self.o.append(text(self.x(x), self.y(y), t, cls, ancre))

    def cote_h(self, x0, x1, y, t, dt=0):
        a, b, h = self.x(x0), self.x(x1), self.y(y)
        self.o.append(f'<path class="dim" d="M{f(a)} {f(h)}H{f(b)}M{f(a)} {f(h - 3)}v6M{f(b)} {f(h - 3)}v6"/>' + text((a + b) / 2 + dt, h - 4, t, "dimt"))

    def cote_v(self, y0, y1, x, t):
        a, b, u = self.y(y0), self.y(y1), self.x(x)
        self.o.append(f'<path class="dim" d="M{f(u)} {f(a)}V{f(b)}M{f(u - 3)} {f(a)}h6M{f(u - 3)} {f(b)}h6"/>' + text(u + 5, (a + b) / 2 + 3, t, "dimt", "start"))

    def svg(self, aria, large):
        return (f'<div class="defile"><svg viewBox="{self.boite}" role="img" aria-label="{escape(aria, quote=True)}" '
                f'style="display:block;width:100%;min-width:{round(large * .55)}px;max-width:{large}px;height:auto;margin:0 auto">{"".join(self.o)}</svg></div>')


def _portes(v, etat):
    p = M.PORTE
    for x, y in zip((p["x_second"], p["x_premier"]), M.PORTE_ETATS[etat]):
        v.rect(x, x + p["ep"], y, y + p["l"], "leaf")


def dessin_mur():
    """Le mur, la poche et la joue vus de dessus, coupés sous les tuyaux et au-dessus de la plinthe : porte ouverte."""
    v = _Vue(7, 303, -3, 349, 50, (4, 34, 4, 6))
    fin = 349
    v.rect(303, fin, -3, 0, "w")
    b6 = M.sur_bas(M.B_ETROIT)[1]
    v.rect(303, b6, 0, M.P_ETROIT, "cab")
    v.rect(303, b6, M.P_ETROIT, M.P_ETROIT + M.FACADE, "fac")
    v.rect(b6, M.X_CLOISON, M.P_ETROIT, M.P_ETROIT + M.FACADE, "fac")
    v.rect(M.X_CELLIER, fin, 0, M.LIGNE_CELLIER, "shelf")
    for b in M.ENVELOPPE:
        if b.nom in ("tasseau_cellier_fond_bas", "tasseau_cellier_avant_bas", "cale_cellier"):
            v.rect(b.x0, b.x1, b.y0, b.y1, "shelf")
    for nom in ("cloison_cellier", "joue_cellier"):
        b = _bloc(nom)
        v.rect(b.x0, b.x1, b.y0, b.y1, "wallv")
    _portes(v, "ouverte")
    for role, _, p, _, r in M.RESEAUX:
        for (xa, ya), (xb, yb) in zip(p, p[1:]):
            if ya == yb and min(xa, xb) < 303 and max(xa, xb) > fin:
                v.ligne((303, ya), (fin, ya), "pin" if role == "alim" else "pout")
    v.ligne((303, M.LIGNE_CELLIER), (fin, M.LIGNE_CELLIER), "sec")
    v.mot(306.5, 20, "B6")
    v.mot(315, 20, "vide", "lbls muted")
    v.mot(340, 20, "étagères")
    v.mot(340, 8.8, "tuyaux", "lbls muted")
    v.mot(312, 46, "plan de B6, mur et étagères : même ligne", "lbls")
    x = M.X_CLOISON
    v.cote_h(x, M.X_CELLIER, -5.4, f"{virg(M.EP_MUR_CELLIER)} en tout")
    v.cote_h(x, M.X_POCHE, 49, virg(M.EP_PANNEAU), -10)
    v.cote_h(M.X_POCHE, M.X_JOUE, 49, virg(M.POCHE))
    v.cote_h(M.X_JOUE, M.X_CELLIER, 49, virg(M.EP_PANNEAU), 10)
    v.cote_v(0, M.LIGNE_CELLIER, 346, f(M.LIGNE_CELLIER))
    return v.svg(f"Le petit mur du cellier vu de dessus, porte ouverte : panneau de {virg(M.EP_PANNEAU)}, poche de {virg(M.POCHE)} avec les deux "
                 f"portes, joue de {virg(M.EP_PANNEAU)}, soit {virg(M.EP_MUR_CELLIER)} en tout ; tasseaux cachés derrière les fileurs de B6", 620)


def dessin_haut():
    """Le haut, coupé de la cuisine au cellier : linteau, chevron, rail, haut des portes et joue."""
    v = _Vue(5.5, 306, -M.H, 342, -190, (4, 8, 80, 4))
    z = lambda b, cls: v.rect(b.x0, b.x1, -b.z1, -max(b.z0, 190), cls)  # noqa: E731
    v.rect(306, 342, -M.H - 1, -M.H, "w")
    v.rect(306, 310, -M.HAUT_Z1, -190, "cab")
    v.rect(306, 310, -M.H, -M.HAUT_Z1, "fac")
    for nom in ("tasseau_cellier_avant_haut", "tasseau_cellier_linteau"):
        z(_bloc(nom), "shelf")
    z(_bloc("gousset_cellier_2"), "shelf")
    z(_bloc("chevron_cellier"), "shelf")
    z(_bloc("rail_cellier"), "dark")
    for nom in ("cloison_cellier", "linteau_cellier", "joue_cellier"):
        z(_bloc(nom), "wallv")
    for nom in M.PANNEAUX_PORTE:
        z(_bloc(nom), "leaf")
    v.mot(308, -215, "H5", "lbls")
    for zz, t in ((-233, "gousset"), (-212, "chevron"), (-206.5, "rail double"), (-199, "portes"), (-240, "joue"),
                  (-247, "linteau"), (-193, f"mur, jusqu'à h {M.H_LINTEAU}")):
        x = {"joue": M.X_CELLIER, "gousset": M.X_POCHE + 5, "chevron": M.X_POCHE + 5, "rail double": M.X_POCHE + 5, "portes": M.PORTE["x_premier"] + 1}.get(t, M.X_CLOISON + 0.9)
        v.ligne((x, zz), (334, zz), "dim")
        v.mot(334.5, zz + 0.4, t, "lbl", "start")
    v.mot(313, -243, "tasseau", "lbls")
    return v.svg("Le haut de la porte du cellier, coupé de la cuisine (à gauche) au cellier : le linteau descend devant le rail double, vissé sous un "
                 "chevron tenu au plafond par un tasseau et des goussets ; la joue ferme la poche côté cellier", 520)


def dessin_positions():
    """Les trois états, vus de dessus, côte à côte."""
    pas = 46
    v = _Vue(2.6, 0, -6, 3 * pas, 124, (0, 16, 0, 4))
    for i, etat in enumerate(("fermee", "mi-ouverte", "ouverte")):
        nom = next(x.nom for x in PORTE_CELLIER.valeurs if x.code == etat)
        w = _Vue(2.6, M.X_CLOISON - 14, -6, 0, 0)
        w.rect(M.X_CLOISON - 14, M.X_CELLIER + 12, -6, 0, "w")
        w.rect(M.X_CLOISON - 14, M.X_CLOISON, 0, M.LIGNE_CELLIER, "cab")
        w.rect(M.X_CELLIER, M.X_CELLIER + 12, 0, M.LIGNE_CELLIER, "shelf")
        w.rect(M.COL_X, M.X_CELLIER + 12, M.JOUE_C2, 124, "tall")
        for n in ("cloison_cellier", "joue_cellier"):
            b = _bloc(n)
            w.rect(b.x0, b.x1, b.y0, b.y1, "wallv")
        _portes(w, etat)
        w.mot(M.X_CELLIER + 1, 119.5, "C1", "lbls")
        libre = M.passage_porte(etat)
        if libre > 5:
            w.cote_v(M.BAIE_Y1 - libre, M.BAIE_Y1, M.X_CLOISON - 8, virg(libre))
        v.o.append(f'<g transform="translate({f(v.x(i * pas + 5))} 0)">{"".join(w.o)}</g>')
        v.o.append(text(v.x(i * pas + 23), -5, nom.capitalize(), "lblb"))
    return v.svg("Les trois positions de la porte du cellier vues de dessus : fermée, à moitié (la première a roulé seule), ouverte", 560)


def dessin_decoupe():
    v = _Vue(1.8, 0, 0, FEUILLE[0], FEUILLE[1] * 2 + 12, (2, 14, 2, 4))
    for n in (1, 2):
        dy = (n - 1) * (FEUILLE[1] + 12)
        v.rect(0, FEUILLE[0], dy, dy + FEUILLE[1], "frame")
        v.mot(FEUILLE[0] / 2, dy - 2.5, f"Feuille {n} : {FEUILLE[0]} × {FEUILLE[1]}, épaisseur {virg(M.EP_PANNEAU)}")
        for nom, x, y, long, large in calepinage(n):
            v.rect(x, x + long, dy + y, dy + y + large, "leaf" if nom == "porte" else "wallv")
            if long > 100:
                v.mot(x + long / 2, dy + y + large / 2 + 1.5, f"{nom} {virg(long)} × {virg(large)}")
            else:
                v.mot(x + long / 2, dy + y + large / 2 + 1.1, nom, "lblx")
    return v.svg("Découpe des deux feuilles de contreplaqué : portes et joue dans la première, mur, linteau, cale et goussets dans la seconde", 660)


# ------------------------------------------------------------------ la section
def _table(tetes, lignes, cls=""):
    tete = "".join(f"<th>{t}</th>" for t in tetes)
    corps = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in li) + "</tr>" for li in lignes)
    return f'<div class="defile"><table{cls}><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table></div>'


def montage():
    """Les étapes : (titre, texte). Chaque vis est accessible à son étape."""
    t, d, p = M.TROU_TUYAUX, M.DOIGTS, M.PORTE
    return [
        ("Tuyaux et tracé", "Fixer les tuyaux contre le mur du fond, sans raccord dans la poche. Tracer le mur, la joue et la ligne des "
         f"{f(M.LIGNE_CELLIER)}. Repérer le point le plus haut du sol."),
        ("Tasseaux", f"Les visser au mur du fond, au sol et au plafond, côté cuisine, sauf devant les tuyaux (h {t['z0']} à {t['z1']})."),
        ("Mur", f"Dresser le panneau contre les tasseaux et le visser depuis la future poche : aucune vis côté cuisine. Son trou, de {virg(t['prof'])} de "
         "profondeur, est ouvert vers le mur du fond."),
        ("Linteau, chevron et rail", f"À deux. Visser le linteau à son tasseau de plafond et aux tasseaux du mur, au-dessus du panneau. Visser "
         f"le chevron derrière, de niveau, à {M.CHEVRON_Z0} du sol, avec ses goussets, puis le rail dessous. C1 ne porte rien."),
        ("Portes et réglage", "Visser la cale du fond. Accrocher la seconde porte, la ranger, puis la première par l'ouverture. Poser les deux vis qui "
         "entraînent la seconde en dernier, depuis le cellier. Faire 50 allers-retours, poche encore ouverte."),
        ("Meubles", "Poser B6, H5, le plan et les fileurs. Ils calent le mur, mais ne le portent pas."),
        ("Joue, puis étagères", f"Décrocher les portes et tout peindre, chants compris. Visser la joue sur le chevron, la cale et le sol, puis raccrocher les "
         f"portes par l'ouverture. Sa découpe de {d['prof']} × {d['z1'] - d['z0']}, à {(d['z0'] + d['z1']) // 2} du sol, laisse passer les doigts "
         f"jusqu'à la poignée. Les vis des étagères ne doivent pas dépasser dans la poche : il ne reste que "
         f"{virg(M.X_JOUE - p['x_premier'] - p['ep'])} devant la porte."),
    ]


def section():
    p = M.PORTE
    t, somme = M.TROU_TUYAUX, total()
    lignes_achats = [(f'<a href="{u}">{escape(q)}</a>', escape(pour), n, _euros(prix), _euros(n * prix), escape(origine))
                     for q, pour, n, prix, u, origine in achats()]
    etapes = "".join(f"<li><b>{titre}.</b> {texte}</li>" for titre, texte in montage())
    barres_ = " ; ".join(" + ".join(virg(v) for v in b) for b in barres())
    return f"""<h2>Porte du cellier</h2>
<p><b>{escape(reprise.texte_porte())}</b></p>
<p>La proposition : deux portes coulissent sur un rail double, derrière un petit mur de {f(M.CLOISON_Y1)}. On tire la première : elle roule seule sur
{virg(p["course"])}, puis elle entraîne la seconde. Ouvertes, elles disparaissent dans la poche et laissent
<b>{f(M.PASSAGE_CELLIER)}</b>. Le mur, le plan de B6 et les étagères du cellier finissent sur la même ligne : pas de rebord.</p>
{dessin_positions()}
<h3>Pourquoi {virg(M.EP_MUR_CELLIER)} d'épaisseur</h3>
<p>La poche prend {virg(M.POCHE)} à elle seule : c'est la place du rail double et des deux portes. Il reste {virg(M.EP_PANNEAU)} de panneau de chaque
côté. Le cadre en bois n'est plus dans l'épaisseur : ses tasseaux passent côté cuisine, dans le vide de {f(M.FILEUR_EST)} derrière les
fileurs de B6 et de H5. Plus mince, il faudrait un autre rail ou un panneau trop souple.</p>
{dessin_mur()}
<h3>Le haut</h3>
<p>Il faut une charpente seulement au-dessus du passage. Le linteau est un panneau vissé au plafond ; un chevron, derrière lui, porte
le rail. Les deux portes pèsent environ {virg(p["kg"])} kg chacune. À savoir avant : en quoi est le plafond, pour choisir les fixations.</p>
{dessin_haut()}
<h3>Découpe</h3>
{dessin_decoupe()}
<p>Encoches à la scie sauteuse, contre le mur du fond, de h {t["z0"]} à {t["z1"]} : {virg(t["prof"])} dans le mur et la joue, {virg(M.ENCOCHE_PORTE)} dans chaque porte.
La première feuille est juste en largeur : la mesurer avant de couper. Chevron et rail : {f(M.BAIE_Y1 - 1)} de long.</p>
{_table(("Tasseau", "Longueur"), [(escape(n[0].upper() + n[1:]), virg(v)) for n, v in tasseaux()])}
<p class="remarque">{len(barres())} barres de {BARRE} : {barres_}.</p>
<h3>Montage</h3>
<ol>{etapes}</ol>
<p><b>Réparer.</b> Porte fermée, retirer depuis le cellier la vis arrière de l'entraînement, repousser la seconde au fond, reculer la
première de 15 et la décrocher, puis décrocher la seconde. Changer le rail demande de vider les étagères et d'ôter la joue.</p>
<h3>Achats</h3>
{_table(("Quoi", "Pour", "Nombre", "Prix", "Total", "Prix relevé le 22/12/2026"), lignes_achats)}
<p>Sous-total : <b>{_euros(somme)}</b>. Il faut ajouter environ {PETITES_PIECES} € de petites pièces et {PEINTURE} € de peinture, estimés.
<b>Total autour de {f(round((somme + PETITES_PIECES + PEINTURE) / 10) * 10)} €</b>, pour le mur, le linteau, la joue et la porte. Il ne couvre ni la
livraison, ni les outils, ni les chevilles du plafond, ni les étagères, ni C1. Le stock n'est pas vérifié.</p>
<h3>L'essai</h3>
<p>Acheter la ferrure et le chevron ({_euros(prix_essai())}). Fixer le chevron de niveau à {M.CHEVRON_Z0} du sol. Accrocher deux panneaux de
{virg(p["l"])} × {f(p["h"])} avec leurs guides et leur entraînement. Tirer avec un pèse-bagage à 115 du sol, puis faire 50 allers-retours,
dont dix brusques.</p>
<p><b>On abandonne si</b> :</p>
<ul><li>il faut plus de {virg(FORCE_ESSAI)} kg pour les faire rouler (au-delà de {virg(FORCE_LIMITE)} kg environ, calculés, une roue se soulève) ;</li>
<li>une porte se bloque, ou la seconde ne suit pas à chaque fois ;</li>
<li>les portes se touchent, ou l'une est voilée de plus de 0,4 ;</li>
<li>un guide sort de sa rainure.</li></ul>
<p>Si l'essai échoue : demander à un menuisier deux petits battants vers le cellier (passage de 64 environ), ou un devis pour cette porte
avec un bon fonctionnement garanti.</p>
<h3>À mesurer avant de couper</h3>
<ul><li>du mur du fond à C1, en bas, au milieu et en haut ({f(M.BAIE_Y1)} dans le plan) ;</li>
<li>les tuyaux, colliers compris : distance au mur et hauteur ;</li><li>le sol, tous les 20, sous les portes ;</li>
<li>le plafond : hauteur et matière ;</li><li>l'aplomb du mur du fond.</li></ul>
<p class="remarque">Sources : <a href="{FERRURE}">SLID'UP 110, fiche SU5103</a> et sa notice (portes de 1,6 à 4 d'épaisseur, 45 kg, ouverture jusqu'à 120,
aucune largeur minimale écrite). L'écart entre les portes est mesuré sur le dessin de la notice. Le poids suppose un bois de
{p["kg_m3"]} kg/m³.</p>
"""
