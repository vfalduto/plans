# Essai d'images plus réalistes de la cuisine : la scène de rendu.py, plus une vraie suspension, une machine à café, une
# enceinte et quelques objets posés. Aperçu seulement, rien dans site/ :
#
#   CUISINE_REALISTE=1 just rendu-apercu cuisine/amenagement banquette iso_so
#
# Les cotes sont lues dans modele.py : chaque objet remplacé tient dans le volume du plan. Modèles libres : 3d/SOURCES.md.
# Ce fichier n'entre pas dans l'empreinte des rendus publiés : rendu.py, qui les fait, ne change pas.

import importlib.util
import math
import os
import re

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("rendu_v13", os.path.join(HERE, "rendu.py"))
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
M, R = V.M, V.R


def bloc(nom):
    return next(b for b in M.MEUBLES if b.nom == nom)


# ------------------------------------------------------------------ outils (cotes du modèle, en cm)
_MATS = {}


def matiere(nom, couleur, rugosite, relief=0.0, grain=200.0, **entrees):
    """Principled BSDF ; relief : force d'un grain fin ; entrees : autres entrées (« Metallic » s'écrit Metallic=1)."""
    if nom in _MATS:
        return _MATS[nom]
    m = _MATS[nom] = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = R.hexrgb(couleur)
    bsdf.inputs["Roughness"].default_value = rugosite
    for k, v in entrees.items():
        bsdf.inputs[k.replace("_", " ")].default_value = R.hexrgb(v) if isinstance(v, str) else v
    if relief:
        bruit = R.noise(nt, grain, nt.nodes.new("ShaderNodeTexCoord").outputs["Object"])
        bosse = nt.nodes.new("ShaderNodeBump")
        bosse.inputs["Strength"].default_value = relief
        bosse.inputs["Distance"].default_value = 0.001
        nt.links.new(bruit.outputs["Fac"], bosse.inputs["Height"])
        nt.links.new(bosse.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def boite(sc, nom, mat, x0, x1, y0, y1, z0, z1, rayon=0.0):
    """Boîte aux arêtes arrondies (rayon en cm), dans les bornes données."""
    o = V.boite(sc, nom, x0, x1, y0, y1, z0, z1)
    o.data.materials.append(mat)
    if rayon:
        mod = o.modifiers.new("arrondi", "BEVEL")
        mod.width, mod.segments, mod.harden_normals = rayon / 100, 5, True
        for poly in o.data.polygons:
            poly.use_smooth = True
    return o


def tour(sc, nom, mat, cx, cy, profil, ferme=False):
    """Pièce ronde debout : profil [(rayon, z)] ; ferme : le profil revient à son départ (paroi épaisse)."""
    n, sommets, faces = 72, [], []
    for r, z in profil:
        sommets += [tuple(R.p(cx + r * math.cos(2 * math.pi * k / n), cy - r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
    rangs = list(zip(range(len(profil)), [*range(1, len(profil)), 0]))
    for a, b in rangs if ferme else rangs[:-1]:
        faces += [(a * n + k, a * n + (k + 1) % n, b * n + (k + 1) % n, b * n + k) for k in range(n)]
    me = bpy.data.meshes.new(nom)
    me.from_pydata(sommets, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)      # un rayon nul : un seul point
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(35))
    me.materials.append(mat)
    o = bpy.data.objects.new(nom, me)
    sc.collection.objects.link(o)
    return o


def poser(sc, modele, nom, x, y, z, rotation=None, echelle=1.0, dos=None):
    """Un modèle libre à sa taille réelle, son milieu en (x, y) et son dessous à z ; dos : son bord nord à cet y."""
    avant = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(R.MOD, modele, modele + ".gltf"))
    neufs = [o for o in sc.objects if o not in avant]
    racine = bpy.data.objects.new("pose_" + nom, None)
    sc.collection.objects.link(racine)
    for o in neufs:
        o.name = nom
        if o.parent is None:
            o.parent = racine
    racine.matrix_world = (rotation or Matrix.Identity(4)) @ Matrix.Scale(echelle, 4)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in neufs if o.type == "MESH" for v in o.data.vertices]
    bas, haut = (Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max))
    cible = R.p(x, y, z)
    pas = Vector((cible.x - (bas.x + haut.x) / 2, cible.y - (bas.y + haut.y) / 2, cible.z - bas.z))
    if dos is not None:
        pas.y = R.p(0, dos, 0).y - haut.y
    racine.location += pas
    print("Posé :", nom, [round((h - b) * 100, 1) for b, h in zip(bas, haut)], "cm")
    return neufs


def cacher(sc, motif):
    vus = [o for o in sc.objects if re.match(motif, o.name)]
    assert vus, motif
    for o in vus:
        o.hide_render = True


# ------------------------------------------------------------------ la suspension
def tissu_lumineux():
    """Coton tendu : une part de la lumière de l'ampoule le traverse, l'autre se réfléchit ; trame fine."""
    m = bpy.data.materials.new("abat_jour")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    diffus, passe, melange = (nt.nodes.new(f"ShaderNode{t}") for t in ("BsdfDiffuse", "BsdfTranslucent", "MixShader"))
    diffus.inputs["Color"].default_value = R.hexrgb("#EFE8DA")
    passe.inputs["Color"].default_value = R.hexrgb("#F3E3C6")
    melange.inputs["Fac"].default_value = 0.45
    coord = nt.nodes.new("ShaderNodeTexCoord")
    trame = R.noise(nt, 1.0, None, detail=3.0)
    etire = nt.nodes.new("ShaderNodeMapping")
    etire.inputs["Scale"].default_value = (260, 260, 900)
    nt.links.new(coord.outputs["Object"], etire.inputs["Vector"])
    nt.links.new(etire.outputs["Vector"], trame.inputs["Vector"])
    bosse = nt.nodes.new("ShaderNodeBump")
    bosse.inputs["Strength"].default_value, bosse.inputs["Distance"].default_value = 0.35, 0.0008
    nt.links.new(trame.outputs["Fac"], bosse.inputs["Height"])
    for n in (diffus, passe):
        nt.links.new(bosse.outputs["Normal"], n.inputs["Normal"])
    nt.links.new(diffus.outputs[0], melange.inputs[1])
    nt.links.new(passe.outputs[0], melange.inputs[2])
    nt.links.new(melange.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def suspension(sc):
    b = bloc("suspension")
    cacher(sc, r"^lampe__suspension")
    ep, lisere = 0.25, 0.7
    r = b.r - 0.1                                   # le liseré dépasse de 0,1 : il fait le diamètre du plan
    tour(sc, "lampe__toile", tissu_lumineux(), b.cx, b.cy, [(r, b.z0), (r, b.z1), (r - ep, b.z1), (r - ep, b.z0)], ferme=True)
    ourlet = matiere("ourlet", "#D9CFBC", 0.85, relief=0.3)
    for z in (b.z0, b.z1 - lisere):
        tour(sc, "lampe__ourlet", ourlet, b.cx, b.cy,
             [(b.r, z), (b.r, z + lisere), (r - ep - 0.1, z + lisere), (r - ep - 0.1, z)], ferme=True)
    laiton, zc = matiere("laiton", "#B08D57", 0.3, Metallic=1.0), b.z1 - 1.5
    milieu = (b.z0 + b.z1) / 2
    for k in range(3):                              # les trois bras qui portent la toile
        a = 2 * math.pi * k / 3 + 0.4
        V.tube(sc, "lampe__bras", [(b.cx, b.cy, zc), (b.cx + (r - ep) * math.cos(a), b.cy + (r - ep) * math.sin(a), zc)], 0.15, laiton)
    tour(sc, "lampe__douille", laiton, b.cx, b.cy, [(0, b.z1), (0.9, b.z1), (1.9, b.z1 - 1), (1.9, milieu + 3), (0, milieu + 3)])
    ampoule = matiere("ampoule", "#FFF1DC", 0.4, Emission_Color="#FFD9A8", Emission_Strength=14.0)
    o = tour(sc, "lampe__ampoule", ampoule, b.cx, b.cy,
             [(3 * math.sin(math.pi * k / 16), milieu - 3 * math.cos(math.pi * k / 16)) for k in range(17)])
    o.visible_shadow = o.visible_diffuse = False    # la lumière vient de la lampe ponctuelle, au même endroit
    lampe = next(o for o in sc.objects if o.type == "LIGHT" and o.data.type == "POINT")
    lampe.data.shadow_soft_size, lampe.data.energy = 0.03, PUISSANCE


PUISSANCE = 9           # W dans Blender : la toile s'éclaire sans que le dedans soit brûlé


# ------------------------------------------------------------------ machine à café et enceinte
def machine_a_cafe(sc):
    """Expresso automatique dessinée dans le volume du plan, façade au sud. Aucun modèle libre ne convenait."""
    b = bloc("machine_cafe")
    cacher(sc, r"^cafetiere__")
    x0, x1, y0, y1, z0, z1 = b.x0, b.x1, b.y0, b.y1, b.z0, b.z1
    xm = (x0 + x1) / 2
    corps = matiere("machine_corps", "#2A2B2D", 0.38, relief=0.15, grain=900)
    noir = matiere("machine_noir", "#0C0C0D", 0.12, Coat_Weight=0.6)
    acier = matiere("machine_acier", "#B9BABB", 0.3, relief=0.08, grain=400, Metallic=1.0)
    piece = lambda nom, mat, *c, rayon=0.0: boite(sc, "cafetiere__" + nom, mat, *c, rayon=rayon)  # noqa: E731
    piece("socle", corps, x0, x1, y0, y1, z0 + 0.6, z0 + 6.5, rayon=1.2)
    for x in (x0 + 2, x1 - 4):
        for y in (y0 + 2, y1 - 5):
            piece("pied", noir, x, x + 2, y, y + 2, z0, z0 + 1)
    # des largeurs un peu différentes : deux faces dans le même plan laissent des taches noires au rendu
    piece("dos", corps, x0 + 0.12, x1 - 0.12, y0, y0 + 20, z0 + 2, z1 - 0.6, rayon=1.2)
    for a in (x0 + 0.06, x1 - 2.66):
        piece("joue", corps, a, a + 2.6, y0 + 4, y1 - 2, z0 + 3, z1 - 4, rayon=1.0)
    piece("tete", corps, x0, x1, y0, y1 - 1, z0 + 21.5, z1 - 0.6, rayon=1.5)
    piece("niche", acier, x0 + 2.6, x1 - 2.6, y0 + 20, y0 + 20.3, z0 + 7, z0 + 22)
    piece("bandeau", noir, x0 + 1.5, x1 - 1.5, y1 - 1.2, y1 - 0.5, z0 + 23.5, z1 - 2.5, rayon=0.3)
    ecran = matiere("machine_ecran", "#101418", 0.1, Emission_Color="#BFD8E8", Emission_Strength=0.5)
    piece("ecran", ecran, xm - 3.5, xm + 3.5, y1 - 0.55, y1 - 0.45, z1 - 7.5, z1 - 4)
    for k in range(4):                              # quatre touches rondes sous l'écran
        xt = xm + (k - 1.5) * 4
        o = tour(sc, "cafetiere__touche", acier, xt, 0, [(0, 0), (0.8, 0), (0.8, 0.35), (0.65, 0.45), (0, 0.45)])
        o.matrix_world = Matrix.Translation(R.p(0, y1 - 0.55, z0 + 25.5)) @ Matrix.Translation((xt / 100, 0, 0)) \
            @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((-xt / 100, 0, 0))
    piece("bec", noir, xm - 4, xm + 4, y0 + 24, y0 + 32, z0 + 16, z0 + 22, rayon=0.8)
    for dx in (-1.8, 1.8):
        tour(sc, "cafetiere__buse", acier, xm + dx, y0 + 29, [(0, z0 + 14.8), (0.55, z0 + 14.8), (0.75, z0 + 16.5), (0, z0 + 16.5)])
    piece("bac", noir, x0 + 2.8, x1 - 2.8, y0 + 20.5, y1 - 0.1, z0 + 5, z0 + 7.2, rayon=0.4)
    for k in range(9):
        y = y0 + 22 + k * 1.6
        piece("grille", acier, x0 + 3.6, x1 - 3.6, y, y + 0.6, z0 + 7.2, z0 + 7.6, rayon=0.1)
    piece("couvercle", noir, x0 + 3, x1 - 3, y0 + 3, y0 + 14, z1 - 0.9, z1 - 0.1, rayon=0.35)     # bac à grains
    for x, y, z in ((xm, y0 + 29, z0 + 7.6), (xm - 4.5, y0 + 26, z1 - 0.6), (xm + 4.2, y0 + 25, z1 - 0.6)):
        tasse(sc, x, y, z)


def tasse(sc, x, y, z):
    faience = matiere("faience", "#EFEAE0", 0.18, Coat_Weight=0.5)
    tour(sc, "cafetiere__tasse", faience, x, y, [(0, z), (2.0, z), (2.3, z + 0.4), (3.2, z + 3), (3.4, z + 5.8), (3.1, z + 5.8), (2.9, z + 3), (2.0, z + 0.8), (0, z + 0.7)])
    V.tube(sc, "cafetiere__anse", [(x + 3.1 + 1.6 * math.sin(math.pi * k / 10), y, z + 3.2 - 1.6 * math.cos(math.pi * k / 10)) for k in range(11)], 0.32, faience)


def enceinte(sc):
    """La même boîte (c'est vraiment une enceinte), en caisson noir et façade de tissu, tournée vers la pièce."""
    b = bloc("enceinte_audio")
    cacher(sc, r"^enceinte__")
    caisson = matiere("enceinte_caisson", "#1B1A19", 0.6, relief=0.1, grain=300, Specular_IOR_Level=0.25)
    toile = matiere("enceinte_toile", "#3A3A3B", 0.95, relief=1.0, grain=1600)
    boite(sc, "enceinte__caisson", caisson, b.x0, b.x1, b.y0 + 0.9, b.y1, b.z0, b.z1, rayon=0.5)
    boite(sc, "enceinte__toile", toile, b.x0 + 0.8, b.x1 - 0.8, b.y0, b.y0 + 1.4, b.z0 + 0.8, b.z1 - 0.8, rayon=0.45)
    boite(sc, "enceinte__plaque", matiere("machine_acier", "#B9BABB", 0.3, Metallic=1.0), (b.x0 + b.x1) / 2 - 1.5, (b.x0 + b.x1) / 2 + 1.5,
          b.y0 - 0.05, b.y0 + 0.1, b.z0 + 2.2, b.z0 + 2.8)


# ------------------------------------------------------------------ objets posés
def objets(sc):
    tourne = lambda axe, a: Matrix.Rotation(math.radians(a), 4, axe)  # noqa: E731
    # coupe de fruits, au milieu de la table
    t = M.TABLE
    x, y, z = t["cx"], t["cy"], bloc("plateau_vera").z1
    faience = matiere("faience", "#EFEAE0", 0.18, Coat_Weight=0.5)
    tour(sc, "table__coupe", faience, x, y, [(0, z), (5, z), (5.2, z + 0.8), (9, z + 2), (12.5, z + 5), (13.4, z + 7.4), (13, z + 7.5), (11.9, z + 5.2), (8.6, z + 2.7), (4, z + 1.6), (0, z + 1.5)])
    for modele, dx, dy, dz, a in (("food_apple_01", -4.5, -2.5, 2.2, 20), ("food_apple_01", 4.5, -3, 2.2, 140), ("lemon", 0.5, 5, 2.4, 70), ("lemon", 0, -0.5, 7.2, 10)):
        poser(sc, modele, "table__fruit", x + dx, y + dy, z + dz, tourne("Z", a) @ (tourne("Y", 80) if modele == "lemon" else Matrix.Identity(4)), 0.8)
    # planche contre la crédence, entre les prises P2 et P3
    pt, prises = M.PT_Z1, {p[0]: p[1] for p in M.PRISES}
    poser(sc, "wooden_cutting_board", "plan__planche", (prises["P2"] + prises["P3"]) / 2, 0, pt,
          tourne("X", -7) @ tourne("Z", 90) @ tourne("Y", 90), dos=0.5)
    # pot à cuillères, entre la prise P3 et l'évier
    xp, yp = (prises["P3"] + 8 + bloc("evier_plage").x0) / 2, 12
    gres = matiere("gres", "#8E9A8C", 0.45, relief=0.25, grain=60)
    tour(sc, "plan__pot", gres, xp, yp, [(0, pt), (4.3, pt), (4.7, pt + 0.6), (4.8, pt + 14), (4.4, pt + 14), (4.3, pt + 1), (0, pt + 1)])
    for dx, dy, a, b in ((-1.5, 0.5, -9, 0), (1.6, -0.6, 8, 70), (0.3, 1.5, 2, 150)):
        poser(sc, "wooden_spoon", "plan__cuillere", xp + dx, yp + dy, pt + 1.2, tourne("Y", a) @ tourne("Z", b) @ tourne("X", -90))
    # trois bocaux sur l'étagère du bas (« bocaux du quotidien »)
    e = bloc("etagere_mur_1")
    verre = matiere("verre_bocal", "#FFFFFF", 0.02, Transmission_Weight=1.0, IOR=1.45)
    liege = matiere("liege", "#B98F62", 0.9, relief=0.6, grain=250)
    larg, z = (e.x1 - e.x0) / 3, e.z1
    for k, (h, plein, couleur, grain) in enumerate(((22, 0.75, "#C98A3C", 120), (18, 0.6, "#7A3B22", 260), (15, 0.8, "#E6D9BC", 500))):
        x, y, r = e.x0 + larg * (k + 0.5), (e.y0 + e.y1) / 2 + 2, 4.2
        o = tour(sc, "etagere_haute__etagere_mur_bocal", verre, x, y,
                 [(0, z), (r - 0.3, z), (r, z + 0.5), (r, z + h - 2), (r - 0.6, z + h - 1), (r - 0.9, z + h - 1), (r - 0.4, z + h - 2.2), (r - 0.3, z + 0.6), (0, z + 0.5)])
        o.visible_shadow = False
        dedans = matiere(f"bocal_{k}", couleur, 0.8, relief=1.0, grain=grain)
        tour(sc, "etagere_haute__etagere_mur_contenu", dedans, x, y, [(0, z + 0.55), (r - 0.35, z + 0.65), (r - 0.35, z + h * plein), (0, z + h * plein + 0.3)])
        tour(sc, "etagere_haute__etagere_mur_bouchon", liege, x, y, [(0, z + h - 2), (r - 1, z + h - 2), (r - 0.7, z + h), (0, z + h)])


if __name__ == "__main__":
    if not V.APERCU:
        raise SystemExit("realiste.py : un essai, en aperçu seulement (just rendu-apercu)")
    vues = V.VUES_DEMANDEES or list(V.VIEWS)
    scene = V.build_scene()
    for etape in (suspension, machine_a_cafe, enceinte, objets):
        etape(scene)
    for vue in vues:
        V.rendre(scene, vue, V.VIEWS[vue], f"cuisine-{vue}.png")
