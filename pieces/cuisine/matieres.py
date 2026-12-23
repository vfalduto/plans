# Couleur et matière de chaque volume de la cuisine, sans Blender : lues par le rendu (amenagement/rendu.py, qui y ajoute
# grain, veinage et brillance) et par la 3D de la page (amenagement/vue3d.py). Voir la section Matériaux de modele.py.

MUR = "#EFE9DC"   # blanc légèrement chaud (piste Wimborne White) : murs et plinthes
COULEURS = {
    "v11_canopee": "#3C524C",   # Canopée Plum Living
    "v11_plan": "#D6D4CE", "v11_ciment": "#BDBAB3",   # effet béton : la première des deux nuances
    "v11_velours": "#C08A2E",   # ocre moutarde (V11.49 / V11.50)
    "v11_mur": MUR,
    "v11_plafond": "#F4F1EA",
    "v11_plinthe": MUR,
    "v11_chene": "#A8743F",
    "v11_chene_h": "#A8743F",
    "v11_zellige": "#E7E5DF",
    "v11_inox": "#C9C9C7",
    "v11_bac": "#B9B9B6",
    "v11_bonde": "#8E8E8B",
    "v11_banquette": MUR,
    "v11_soies": "#3B3833",
    "v11_chene_fume": "#5A4636",
    "v11_zellige_blanc_casse": "#EDE6D8",
    "v11_zellige_gris_chaud": "#CFC7BA",
    "v11_zellige_greige": "#B9AE9D",
    "v11_pan": "#3F5A4E",
    "v11_rose": "#D9BDBB",
    "v11_vitre": "#0B0B0C",
    "v11_four": "#1A1C1E",
    "v11_porte": "#EEECE6",
    "v11_led": "#FFE2B8",
    "v11_cuivre": "#B87333",
    "v11_pvc": "#9EA3A6",
    "v11_aimant": "#A9ABAD",
    "v11_sol_wc": "#D8D5CE",
    # appareils et objets posés (amenagement/formes.py) : teintes indicatives
    "toile": "#EFE8DA", "doublure": "#D2AC6C", "ourlet": "#D9CFBC", "laiton": "#B08D57", "ampoule": "#FFF1DC",
    "machine": "#2A2B2D", "machine_noir": "#0C0C0D", "acier": "#B9BABB", "ecran": "#BFD8E8", "membrane": "#5A5B5E",
    "chrome": "#E8E8E8", "cannage": "#D9B98A", "aspirateur": "#8E3B2F", "seau": "#6F93A3",
    "faience": "#EFEAE0", "gres": "#8E9A8C", "liege": "#B98F62",
}

# rôle (« rôle__nom ») -> matière : une clé v11_ ci-dessus, sinon une matière de 3d/rendu.py
ROLES = {
    "mur": "v11_mur", "allege": "v11_mur", "linteau": "v11_mur", "cloison": "v11_mur", "dormant": "v11_mur",
    "dormant_haut": "v11_mur", "tech": "v11_mur", "plafond": "v11_plafond",
    "sol_parquet": "sol_bois", "sol_ciment": "v11_ciment", "sol_wc": "v11_sol_wc",
    "socle": "v11_plinthe", "facade": "v11_canopee", "caisson": "v11_canopee",
    "caisson_haut": "v11_chene", "colonne": "v11_chene", "facade_haut": "v11_chene", "facade_col": "v11_chene",
    "joue": "v11_chene", "fileur": "v11_chene_h", "poignee_bois": "v11_chene",
    "poignee_inox": "v11_inox", "plan": "v11_plan", "credence": "v11_zellige_greige",
    "plaque": "vitro", "aspiration": "noir", "hotte": "v11_inox", "evier": "v11_inox", "egouttoir": "v11_inox", "cuve": "v11_bac", "mitigeur": "v11_inox",
    "four": "v11_four", "micro_onde": "v11_four", "led": "v11_led",
    "banquette": "v11_banquette", "coussin": "v11_velours", "etagere_haute": "v11_chene_h", "chaise": "v11_chene",
    "table": "v11_rose", "chant": "noir", "peinture": "v11_pan", "pied": "epoxy_blanc", "lampe": "globe", "fil": "noir", "enceinte": "tissu_noir", "cafetiere": "v11_four", "aspirateur": "v11_pvc",
    "pot": "terre_cuite", "plante": "feuillage", "seau": "v11_pvc",
    "porte": "v11_porte", "paumelle": "v11_inox", "ardoise": "ardoise", "aimant": "v11_aimant",
    "etagere": "bois_clair", "montant": "bois_clair", "ossature": "bois_clair", "rail": "v11_inox", "ballon": "electro_blanc",
    "balai": "noir", "manche": "bois_clair", "ratelier": "v11_inox",
    "alim": "v11_cuivre", "evac": "v11_pvc", "verre": "verre", "alu": "alu",
    "ext_sol": "sol_ext", "ext_pelouse": "pelouse", "ext_facade": "facade_ext", "ext_alu": "alu", "ext_vitre": "vitre_ext",
}
# exceptions par nom d'objet (même rôle, autre matière)
NOMS = {"fileur_ouest": "v11_canopee", "fileur_c1": "v11_plinthe", "socle_fileur_ouest": "v11_plinthe",
        "bonde": "v11_bonde", "soies": "v11_soies", "monture": "bois_clair"}
NOMS.update({f"tiroir_banquette_{k}": "v11_banquette" for k in (1, 2)})


def matiere(objet: str) -> str:
    """La matière d'un objet « rôle__nom »."""
    role, _, nom = objet.partition("__")
    return NOMS.get(nom) or NOMS.get(nom.split("_")[0]) or ROLES[role]
