# Rendu Blender (Cycles) de la cuisine V13, construit directement depuis les volumes de pieces/cuisine/volumes.py.
#
#   blender -b --python-exit-code 1 --python pieces/cuisine/amenagement/rendu.py -- [échantillons] [caméra ...]
# Lancé par `just rendu cuisine/amenagement` (cache des empreintes : commun/rendu_cache.py) et
# `just rendu-apercu cuisine/amenagement`. Caméras : celles de piece.CAMERAS (toutes sans argument) ; rendus temporaires,
# hors page, par leur nom : zellige, fume, coussins.
# Produit <sortie>/cuisine-<caméra>.png (et cuisine-v13.blend après un rendu complet), avec <sortie> = cache/cuisine
# (CUISINE_SORTIE=<dossier> pour un autre, CUISINE_APERCU=1 pour 800 x 600 au lieu de 1600 x 1200).
# Le temps est proportionnel aux échantillons (~0,5 s/échantillon par vue sur M1 Pro) ; avec le débruiteur OIDN,
# 64 est indiscernable de 256 (mesuré le 2026-10-09), d'où le défaut de `just rendu cuisine/amenagement`.
#
# Réutilise 3d/rendu.py (matériaux, textures, soleil, réglages Cycles). Les matériaux suivent le rôle des objets
# (« rôle__nom ») et la section Matériaux de modele.py ; ce que le modèle ne dessine pas encore (poignées, crédence,
# plafond, fenêtre, coussins de la banquette) est construit ici depuis ses cotes. Appareils, chaise, lampe, plante et objets
# posés : formes.py, la même description que la 3D de la page.

import importlib.util
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, RACINE)
R = sys.modules.get("rendu_3d")   # déjà chargé quand video.py et maquette.py chargent aussi ce script : le même objet
if R is None:
    _spec = importlib.util.spec_from_file_location("rendu_3d", os.path.join(RACINE, "3d", "rendu.py"))
    R = importlib.util.module_from_spec(_spec)
    sys.modules["rendu_3d"] = R
    _spec.loader.exec_module(R)

from commun.modele import Camera  # noqa: E402
from pieces.cuisine import modele as M  # noqa: E402
from pieces.cuisine import piece  # noqa: E402
from pieces.cuisine.amenagement import elements as E  # noqa: E402
from pieces.cuisine.amenagement import formes  # noqa: E402
from pieces.cuisine.matieres import COULEURS, NOMS, ROLES  # noqa: E402
from pieces.cuisine.volumes import complements, volumes  # noqa: E402

_spec = importlib.util.spec_from_file_location("formes_3d", os.path.join(RACINE, "3d", "formes.py"))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)

OUT = os.environ.get("CUISINE_SORTIE", os.path.join(RACINE, "cache", "cuisine"))
os.makedirs(OUT, exist_ok=True)
APERCU = os.environ.get("CUISINE_APERCU") == "1"
VUES_DEMANDEES = [a for a in R.args if not a.isdigit()]

# ------------------------------------------------------------------ matériaux V11 (section Matériaux de modele.py)
R.COULEUR_BAS = COULEURS["v11_canopee"]
R.ESSENCE = "chene"
R.TEINTE_TERRAZZO = (0.0, 0.9, 0.45)
CHENE = {"tex": "noyer", "sens": "v", "teinte": R.NOYER["teinte"]}   # remplacé par le chêne miel (ESSENCE)
R.MATS.update({
    "v11_mur":       (COULEURS["v11_mur"], 0.9, {"enduit": True}),
    "v11_plafond":   (COULEURS["v11_plafond"], 0.95, {"enduit": True}),
    "v11_plinthe":   (COULEURS["v11_plinthe"], 0.6, {}),
    "v11_canopee":   ("COULEUR_BAS", 0.45, {"laque": True}),
    "v11_chene":     (COULEURS["v11_chene"], 0.5, CHENE),
    "v11_chene_h":   (COULEURS["v11_chene_h"], 0.5, dict(CHENE, sens="h")),
    "v11_zellige":   (COULEURS["v11_zellige"], 0.08, {"zellige": True}),
    "v11_inox":      (COULEURS["v11_inox"], 0.45, {"metal": True}),
    "v11_bac":       (COULEURS["v11_bac"], 0.5, {"metal": True}),
    "v11_bonde":     (COULEURS["v11_bonde"], 0.25, {"metal": True}),
    "v11_banquette": (COULEURS["v11_banquette"], 0.5, {"laque": True}),
    "v11_soies":     (COULEURS["v11_soies"], 0.95, {}),
    "v11_chene_fume": (COULEURS["v11_chene_fume"], 0.5, {"tex": "noyer", "sens": "v", "teinte": (R.NOYER["teinte"][0] * 0.6, R.NOYER["teinte"][1] * 0.42)}),
    "v11_zellige_blanc_casse": (COULEURS["v11_zellige_blanc_casse"], 0.08, {"zellige": True}),
    "v11_zellige_gris_chaud":  (COULEURS["v11_zellige_gris_chaud"], 0.08, {"zellige": True}),
    "v11_zellige_greige":      (COULEURS["v11_zellige_greige"], 0.08, {"zellige": True}),
    "v11_pan":       (COULEURS["v11_pan"], 0.85, {"enduit": True}),
    "v11_rose":      (COULEURS["v11_rose"], 0.35, {}),
    "v11_vitre":     (COULEURS["v11_vitre"], 0.04, {}),
    "v11_four":      (COULEURS["v11_four"], 0.08, {}),
    "v11_porte":     (COULEURS["v11_porte"], 0.5, {"laque": True}),
    "v11_led":       (COULEURS["v11_led"], 0.5, {"emission": 6.0}),
    "v11_cuivre":    (COULEURS["v11_cuivre"], 0.3, {"metal": True}),
    "v11_pvc":       (COULEURS["v11_pvc"], 0.5, {}),
    "v11_aimant":    (COULEURS["v11_aimant"], 0.4, {"metal": True}),
    "v11_sol_wc":    (COULEURS["v11_sol_wc"], 0.5, {}),
})
BETONS = {"v11_plan": (COULEURS["v11_plan"], "#BDBBB5", 0.45), "v11_ciment": (COULEURS["v11_ciment"], "#A9A69F", 0.6)}
VELOURS = {"v11_velours": COULEURS["v11_velours"]}   # ocre moutarde (V11.49 / V11.50)

LISSES = {"lampe", "plante", "pot", "pied", "table", "fil", "mitigeur", "alim", "evac", "ballon", "manche"}
SANS_CHANFREIN = {"plafond", "credence", "verre", "led", "sol_parquet", "sol_ciment", "sol_wc"}


def beton(key, c1, c2, rough):
    """Effet béton : deux gris mêlés par un bruit large, nuances fines, rugosité irrégulière."""
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    big = R.noise(nt, 2.5, tc.outputs["Object"], detail=6.0)
    fine = R.noise(nt, 40.0, tc.outputs["Object"], detail=8.0)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = R.hexrgb(c1)
    mix.inputs["B"].default_value = R.hexrgb(c2)
    nt.links.new(R.map_range(nt, big.outputs["Fac"], -0.4, 1.2), mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(R.map_range(nt, fine.outputs["Fac"], rough - 0.1, rough + 0.1), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def papier_peint(key):
    """Papier peint : image du motif (modele.PAPIER_PEINT) plaquée en vraie grandeur, répétée en miroir, papier mat."""
    pp = M.PAPIER_PEINT
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(RACINE, M.PAPIER_PEINT["image"]), check_existing=True)
    img.extension = "REPEAT"
    w, h = img.image.size
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, w / h, 1.0)   # UV en motifs (make_uvs, échelle = motif) ; image non carrée
    # centre de fleur (point de tangence, angle bas-droit du motif) en u impair, v pair : placé au centre demandé
    cx, cz = pp.get("centre", (0, 0))
    mp.inputs["Location"].default_value = (1 - cx / pp["motif"], 2 - cz / pp["motif"] * w / h, 0.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    # miroir dans les deux sens : les quatre motifs autour d'un point de tangence forment une fleur
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(mp.outputs["Vector"], sep.inputs["Vector"])
    pp_ = nt.nodes.new("ShaderNodeMath")
    pp_.operation = "PINGPONG"
    pp_.inputs[1].default_value = 1.0
    nt.links.new(sep.outputs["X"], pp_.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "PINGPONG"
    fr.inputs[1].default_value = 1.0
    nt.links.new(sep.outputs["Y"], fr.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(pp_.outputs[0], comb.inputs["X"])
    nt.links.new(fr.outputs[0], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], img.inputs["Vector"])
    nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def velours(key, col):
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = R.hexrgb(col)
    bsdf.inputs["Roughness"].default_value = 0.9
    for nom, v in (("Sheen Weight", 0.8), ("Sheen Roughness", 0.4)):
        if nom in bsdf.inputs:
            bsdf.inputs[nom].default_value = v
    return m


# appareils et objets posés (formes.py) : rugosité, puis le reste ; les couleurs sont dans matieres.py
FINITIONS = {
    "ourlet": (0.85, dict(relief=0.3)), "laiton": (0.3, dict(Metallic=1.0)), "ampoule": (0.4, dict(emission=5.0)),
    "machine": (0.38, dict(relief=0.15, grain=900)), "machine_noir": (0.12, dict(Coat_Weight=0.6)), "acier": (0.3, dict(Metallic=1.0)),
    "ecran": (0.1, dict(emission=0.5)), "membrane": (0.7, {}), "aspirateur": (0.3, dict(Coat_Weight=0.4)), "seau": (0.4, {}),
    "faience": (0.18, dict(Coat_Weight=0.5)), "gres": (0.45, dict(relief=0.25, grain=60)), "liege": (0.9, dict(relief=0.6, grain=250)),
}
TISSUS = {"toile": 0.5, "doublure": 0.4}           # part de la lumière de l'ampoule qui traverse
LAMPE = 7                                           # puissance de l'ampoule, réglée à l'œil : la doublure se lit, sans tache blanche


def finition(key):
    rugosite, entrees = FINITIONS[key]
    entrees = dict(entrees)
    relief, grain, emission = (entrees.pop(k, d) for k, d in (("relief", 0), ("grain", 200), ("emission", 0)))
    couleur = R.hexrgb(COULEURS[key])
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = couleur
    bsdf.inputs["Roughness"].default_value = rugosite
    if emission:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = couleur, emission
    for k, v in entrees.items():
        bsdf.inputs[k.replace("_", " ")].default_value = v
    if relief:
        bruit = R.noise(nt, grain, nt.nodes.new("ShaderNodeTexCoord").outputs["Object"])
        bosse = nt.nodes.new("ShaderNodeBump")
        bosse.inputs["Strength"].default_value, bosse.inputs["Distance"].default_value = relief, 0.001
        nt.links.new(bruit.outputs["Fac"], bosse.inputs["Height"])
        nt.links.new(bosse.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def tissu_lumineux(key):
    """Tissu tendu : une part de la lumière de l'ampoule le traverse, le reste se réfléchit ; trame fine."""
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    diffus, passe, melange = (nt.nodes.new(f"ShaderNode{t}") for t in ("BsdfDiffuse", "BsdfTranslucent", "MixShader"))
    diffus.inputs["Color"].default_value, passe.inputs["Color"].default_value = R.hexrgb(COULEURS[key]), R.hexrgb(COULEURS["toile"])
    melange.inputs["Fac"].default_value = TISSUS[key]
    etire = nt.nodes.new("ShaderNodeMapping")
    etire.inputs["Scale"].default_value = (260, 260, 900)
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], etire.inputs["Vector"])
    trame = R.noise(nt, 1.0, etire.outputs["Vector"], detail=3.0)
    bosse = nt.nodes.new("ShaderNodeBump")
    bosse.inputs["Strength"].default_value, bosse.inputs["Distance"].default_value = 0.35, 0.0008
    nt.links.new(trame.outputs["Fac"], bosse.inputs["Height"])
    for n in (diffus, passe):
        nt.links.new(bosse.outputs["Normal"], n.inputs["Normal"])
    nt.links.new(diffus.outputs[0], melange.inputs[1])
    nt.links.new(passe.outputs[0], melange.inputs[2])
    nt.links.new(melange.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def materiau(key):
    if key == "v11_pan" and getattr(M, "PAPIER_PEINT", None):
        return papier_peint(key)
    if key in BETONS:
        return beton(key, *BETONS[key])
    if key in VELOURS:
        return velours(key, VELOURS[key])
    return R.make_material(key)


# ------------------------------------------------------------------ géométrie complémentaire (cotes du modèle)
def boite(sc, nom, x0, x1, y0, y1, z0, z1):
    me = bpy.data.meshes.new(nom)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nom, me)
    o.scale = ((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100)
    o.location = R.p((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    o.data.transform(Matrix.Diagonal(tuple(o.scale) + (1,)))
    o.scale = (1, 1, 1)
    return o


def volume(sc, nom, morceaux):
    """Objet Blender d'un volume de pieces/cuisine/volumes.py (cm → m, y déjà vers le nord)."""
    pts, faces = [], []
    for sommets, fs in morceaux:
        faces += [tuple(len(pts) + i for i in f) for f in fs]
        pts += [(x / 100, y / 100, z / 100) for x, y, z in sommets]
    me = bpy.data.meshes.new(nom)
    me.from_pydata(pts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)   # sans quoi le chanfrein (chanfreiner) change un peu les arêtes
    bm.to_mesh(me)
    bm.free()
    sc.collection.objects.link(bpy.data.objects.new(nom, me))


def ajouter_complements(sc):
    for nom, *bornes in complements():
        boite(sc, nom, *bornes)


def bonde_et_balais(sc):
    # bonde au fond du bac de l'évier
    c = next(b for b in M.MEUBLES if b.role == "cuve")
    xm, ym = (c.x0 + c.x1) / 2, (c.y0 + c.y1) / 2
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.006, location=R.p(xm, ym, c.z0 + 0.8))
    bpy.context.object.name = "cuve__bonde"
    # balais : tête = monture bois + soies ; tête en bas (soies vers le sol) ou en haut (soies vers le haut)
    for k, (xc, tete) in enumerate(M.BALAIS):
        b = next(o for o in M.MEUBLES if o.nom == f"tete_balai_{k + 1}")
        if tete == "bas":
            boite(sc, f"balai__monture_{k}", b.x0, b.x1, b.y0 + 1, b.y1 - 1, b.z1 - 4, b.z1)
            boite(sc, f"balai__soies_{k}", b.x0 + 0.5, b.x1 - 0.5, b.y0 + 0.5, b.y1 - 0.5, b.z0, b.z1 - 4)
        else:
            boite(sc, f"balai__monture_{k}", b.x0, b.x1, b.y0 + 1, b.y1 - 1, b.z0, b.z0 + 4)
            boite(sc, f"balai__soies_{k}", b.x0 + 0.5, b.x1 - 0.5, b.y0 + 0.5, b.y1 - 0.5, b.z0 + 4, b.z1)


def tube(sc, nom, pts, r, mat):
    cu = bpy.data.curves.new(nom, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r / 100
    cu.bevel_resolution = 4
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for pt, (x, y, z) in zip(sp.points, pts):
        pt.co = tuple(R.p(x, y, z)) + (1,)
    o = bpy.data.objects.new(nom, cu)
    sc.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def habiller(sc, mats):
    """Les vraies formes de formes.py, celles de la 3D de la page : à la place des volumes simples de leur élément, puis les objets posés.
    Chaque objet garde le nom du volume qu'il remplace, ou qui le porte : les coupes des vues s'appliquent pareil."""
    volumes_de = {}
    for o in sc.objects:
        if o.type == "MESH" and "__" in o.name:
            volumes_de.setdefault(E.element(o.name)[0], []).append(o)
    pieces = [(volumes_de[nom][0].name, f()) for nom, f in formes.ELEMENTS.items()]
    for nom in formes.ELEMENTS:
        for o in volumes_de[nom]:
            o.hide_render = True
    for objet, parties in pieces + [(d.sur, d.formes()) for d in formes.DECOR.values()]:
        for cle, quoi in parties:
            nom = f"{objet}_forme_{cle}"
            if isinstance(quoi, tuple):
                F.poser(sc, nom, os.path.join(R.MOD, quoi[0], quoi[0] + ".gltf"), quoi[1])
                continue
            if cle not in mats:
                mats[cle] = finition(cle) if cle in FINITIONS else tissu_lumineux(cle) if cle in TISSUS else materiau(cle)
            opt = R.MATS.get(cle, (None, None, {}))[2]
            for f in quoi:
                o = F.dessiner(sc, nom, f)
                o.data.materials.append(mats[cle])
                if opt.get("tex"):
                    R.make_uvs(o, opt.get("sens", "bloc"), 1.0)
                if cle == "ampoule":                        # la lumière vient de la lampe ponctuelle, en son centre
                    o.visible_shadow = o.visible_diffuse = False


def pieds_vera(sc, mats):
    """Pieds de la table Véra : tube Ø 3 laqué blanc, vertical sous le plateau puis incliné vers l'extérieur."""
    pieds = [b for b in M.MEUBLES if b.nom.startswith("pied_vera_")]
    if not pieds:
        return
    for o in list(sc.objects):
        if o.name.startswith("pied__pied_vera_"):
            o.hide_render = True
    mats.setdefault("epoxy_blanc", materiau("epoxy_blanc"))
    cx, cy = M.TABLE["cx"], M.TABLE["cy"]
    for k, b in enumerate(pieds):
        px, py = (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2
        dx, dy = (1 if px > cx else -1), (1 if py > cy else -1)
        tube(sc, f"vera_pied_{k}", [(px, py, 73), (px, py, 55), (px + 4 * dx, py + 4 * dy, 0.5)], 1.5, mats["epoxy_blanc"])


def porte_cellier(sc, ouverte):
    """Portes coulissantes du cellier, fermées (comme dans les volumes) ou rangées dans la poche (places données par le modèle)."""
    for nom, ferme, range_ in zip(M.PANNEAUX_PORTE, M.PORTE_ETATS["fermee"], M.PORTE_ETATS["ouverte"]):
        o = sc.objects[f"porte__{nom}"]
        if "ferme" not in o:
            o["ferme"] = [list(r) for r in o.matrix_world]
        glisse = R.p(0, range_ - ferme if ouverte else 0, 0) - R.p(0, 0, 0)
        o.matrix_world = Matrix.Translation(glisse) @ Matrix(o["ferme"])


# ------------------------------------------------------------------ scène
def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for nom, morceaux in volumes():
        volume(sc, nom, morceaux)
    ajouter_complements(sc)
    bonde_et_balais(sc)
    mats, inconnus = {}, set()
    for o in list(sc.objects):
        if o.type != "MESH":
            continue
        role, _, nom = o.name.partition("__")
        nom = re.sub(r"\.\d+$", "", nom)
        key = NOMS.get(nom) or NOMS.get(nom.split("_")[0]) or ROLES.get(role)
        if key is None:
            inconnus.add(role)
            key = role
        if key not in mats:
            mats[key] = materiau(key)
        o.data.materials.clear()
        o.data.materials.append(mats[key])
        opt = R.MATS.get(key, (None, None, {}))[2]
        if key == "v11_pan" and getattr(M, "PAPIER_PEINT", None):
            R.make_uvs(o, "h", M.PAPIER_PEINT["motif"] / 100)   # 1 unité UV = 1 motif
        if opt.get("tex"):
            sens = opt.get("sens", "bloc")
            if opt["tex"] == "noyer" and R.BOIS[R.ESSENCE][3] == "v" and sens in ("v", "h"):
                sens = "h" if sens == "v" else "v"
            R.make_uvs(o, sens, opt.get("echelle", 1.0))
        lisse = role in LISSES
        for poly in o.data.polygons:
            poly.use_smooth = lisse
        if not lisse and role not in SANS_CHANFREIN:
            R.chanfreiner(o)
        if role == "verre":
            o.visible_shadow = False
    if inconnus:
        print("Rôles sans matériau V11 :", sorted(inconnus))
    for o in list(sc.objects):     # têtes de balais du modèle remplacées par monture + soies
        if re.match(r"balai__tete_balai_", o.name):
            o.hide_render = True
    habiller(sc, mats)
    pieds_vera(sc, mats)
    R.remplacer(sc, R.ARBRES)

    sc.render.engine = "CYCLES"
    R.reglages_cycles(sc)
    sc.render.resolution_x, sc.render.resolution_y = (800, 600) if APERCU else (1600, 1200)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Base Contrast"
    sc.view_settings.exposure = R.EXPOSITION
    R.monde(sc)
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 5))
    sun = bpy.context.object
    sun.name = "soleil"
    sun.data.energy = R.SOLEIL_FORCE
    sun.data.angle = math.radians(0.53)
    sun.data.color = (1.0, 0.95, 0.88)
    a, h = math.radians(R.SUN_AZ), math.radians(R.SUN_ALT)
    R.look_at(sun, sun.location - Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h))))
    fe = M.FENETRE
    yc, zc = (fe["y0"] + fe["y1"]) / 2, (fe["allege"] + fe["linteau"]) / 2
    portal = R.area(R.p(-21, yc, zc), (fe["y1"] - fe["y0"]) / 100, 0, shape="RECTANGLE",
                    size_y=(fe["linteau"] - fe["allege"]) / 100)
    portal.data.cycles.is_portal = True
    R.look_at(portal, R.p(100, yc, zc))
    # cellier (sans fenêtre) ; LED sous les hauts ; suspension au-dessus de la table
    R.area(R.p(400, 40, 247), 0.4, 45)
    for b in M.MEUBLES:
        if b.role == "led":
            lt = R.area(R.p((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, b.z0 - 0.2), (b.x1 - b.x0) / 100, 6,
                        color=(1.0, 0.86, 0.68), shape="RECTANGLE", size_y=0.02)
            R.look_at(lt, R.p((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, 0))
    bpy.ops.object.light_add(type="POINT", location=R.p(*formes.ampoule()))
    lt = bpy.context.object
    lt.data.energy, lt.data.shadow_soft_size, lt.data.color = LAMPE, formes.AMPOULE_R / 100, (1.0, 0.85, 0.65)
    return sc


def nuit(sc, oui):
    """Nuit : ni soleil ni ciel, fond sombre ; seules les lampes du modèle éclairent (suspension, LED, cellier)."""
    sc.objects["soleil"].hide_render = oui
    nt = sc.world.node_tree
    bgs = [n for n in nt.nodes if n.type == "BACKGROUND"]
    bgs[0].inputs["Strength"].default_value = 0.0 if oui else R.CIEL_FORCE
    bgs[1].inputs["Color"].default_value = R.hexrgb("#1D2126" if oui else "#E4E9EC")
    sc.view_settings.exposure = 1.0 if oui else R.EXPOSITION


# ------------------------------------------------------------------ vues
def vue_de(c):
    """Dictionnaire de vue d'une Camera : position, visée, ortho ou focale, puis ses réglages (coupes, decentrement,
    porte = "fermee", nuit). Yeux à 163 debout, 120 assis ; visée horizontale et décentrement vertical (verticales
    droites)."""
    g = c.reglages
    v = dict(loc=c.loc, target=c.cible, coupes=g.get("coupes"), porte_fermee=g.get("porte") == "fermee",
             nuit=bool(g.get("nuit")))
    if c.ortho:
        v["ortho"] = c.ortho
    else:
        v["lens"], v["shift"] = c.focale, g.get("decentrement", 0.0)
    return v


# caméras de la pièce (pieces/cuisine/piece.py), dans leur ordre
VIEWS = {c.id: vue_de(c) for c in piece.CAMERAS}
# Rendus temporaires (hors page) : crédence zellige chaud (3 teintes empilées), hauts en chêne fumé
CREDENCE = vue_de(Camera("credence", "Crédence", (152, 235, 135), (152, 0, 135), focale=22))
COUSSINS = [("ocre-moutarde", "#C08A2E"), ("vieux-rose", "#C49690")]
ZELLIGES = ["v11_zellige_blanc_casse", "v11_zellige_gris_chaud", "v11_zellige_greige"]


def exterieur(o):
    while o.parent is not None:
        o = o.parent
    return bool(o.get("exterieur"))


def camera(sc, name, v):
    cam_data = bpy.data.cameras.new(name)
    if "ortho" in v:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = v["ortho"]
    else:
        cam_data.lens = v["lens"]
        cam_data.sensor_width = 36
        cam_data.shift_y = v.get("shift", 0.0)
    cam = bpy.data.objects.new("cam_" + name, cam_data)
    sc.collection.objects.link(cam)
    cam.location = R.p(*v["loc"])
    R.look_at(cam, R.p(*v["target"]))
    return cam


def rendre(sc, name, v, fichier):
    sc.camera = camera(sc, name, v)
    porte_cellier(sc, ouverte=not v.get("porte_fermee"))
    nuit(sc, bool(v.get("nuit")))
    coupes = v.get("coupes")
    for o in sc.objects:
        if o.type in ("MESH", "CURVE"):
            o.visible_camera = not (coupes and (re.match(coupes, o.name) or exterieur(o)))
    sc.render.filepath = os.path.join(OUT, fichier)
    bpy.ops.render.render(write_still=True)
    print("Rendu :", sc.render.filepath)


def empiler(fichiers, sortie):
    """Empile verticalement des PNG de même largeur (le premier en haut)."""
    import numpy as np
    ims = [bpy.data.images.load(os.path.join(OUT, f)) for f in fichiers]
    w = ims[0].size[0]
    arrs = [np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], w, 4) for im in ims]
    tout = np.vstack(arrs[::-1])          # origine en bas à gauche
    out = bpy.data.images.new("pile", w, tout.shape[0], alpha=True)
    out.pixels.foreach_set(tout.ravel())
    out.filepath_raw = os.path.join(OUT, sortie)
    out.file_format = "PNG"
    out.save()
    print("Rendu :", out.filepath_raw)


def materiau_de(sc, motif, mat):
    for o in sc.objects:
        if o.type == "MESH" and re.match(motif, o.name):
            o.data.materials.clear()
            o.data.materials.append(mat)


TEMPORAIRES = ("zellige", "fume", "coussins")

if __name__ == "__main__":
    inconnues = [a for a in VUES_DEMANDEES if a not in VIEWS and a not in TEMPORAIRES]
    if inconnues:
        raise SystemExit(f"caméra inconnue : {', '.join(inconnues)}")
    temporaires = [a for a in VUES_DEMANDEES if a in TEMPORAIRES]
    vues = [a for a in VUES_DEMANDEES if a not in temporaires]
    rendues = [n for n in VIEWS if not vues or n in vues] if not temporaires or vues else []
    sc = build_scene()
    hauteur = sc.render.resolution_y
    for name in rendues:
        rendre(sc, name, VIEWS[name], f"cuisine-{name}.png")
    if "zellige" in temporaires:
        sc.render.resolution_y = hauteur * 2 // 3
        for k, z in enumerate(ZELLIGES):
            materiau_de(sc, r"^credence__", materiau(z))
            rendre(sc, "credence", CREDENCE, f"cuisine-tmp-zellige-{k + 1}.png")
        empiler([f"cuisine-tmp-zellige-{k + 1}.png" for k in range(3)], "cuisine-tmp-zellige.png")
        sc.render.resolution_y = hauteur
        materiau_de(sc, r"^credence__", materiau("v11_zellige"))
    if "fume" in temporaires:
        fume = materiau("v11_chene_fume")
        motif = r"^(caisson_haut__|facade_haut__|poignee_bois__facade_h|joue__joue_h_|fileur__fileur_hauts)"
        for o in sc.objects:
            if o.type == "MESH" and re.match(motif, o.name):
                o.data.materials.clear()
                o.data.materials.append(fume)
        rendre(sc, "banquette", VIEWS["banquette"], "cuisine-tmp-hauts-fume.png")
    if "coussins" in temporaires:   # coussins de la banquette : autres teintes de velours, vue dos au cellier
        for nom, col in COUSSINS:
            materiau_de(sc, r"^coussin__", velours(f"v11_velours_{nom}", col))
            rendre(sc, "dos_cellier", VIEWS["dos_cellier"], f"cuisine-tmp-coussins-{nom}.png")
    for o in sc.objects:
        if o.type in ("MESH", "CURVE"):
            o.visible_camera = True
    if not temporaires and not APERCU:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "cuisine-v13.blend"), compress=True)
    # un rendu qui n'a pas écrit son fichier fait échouer le lancement (la recette ne note rien)
    manquants = [f"cuisine-{n}.png" for n in rendues if not os.path.exists(os.path.join(OUT, f"cuisine-{n}.png"))]
    if manquants:
        raise SystemExit(f"rendus manquants : {', '.join(manquants)}")
