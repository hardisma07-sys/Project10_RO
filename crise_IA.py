"""Scénarios de capacité réduite pour l'équipe IA."""

import numpy as np
import pandas as pd

import data as D
import modele as M

# ==============================================================================
# 1. Capacité réduite avec plancher proportionnel
# ==============================================================================
def crise_cap_prop(cons, atelier, percent):
    """Applique une baisse proportionnelle des bornes maximale et minimale."""
    cons_local = list(cons)
    for i, (nom, di, sens, rhs) in enumerate(cons_local):
        if nom == f"cap_max[{atelier}]":
            cons_local[i] = (
                nom,
                di,
                sens,
                D.CAPACITES_ATELIERS[atelier] * percent,
            )
        if nom == f"cap_min[{atelier}]":
            cons_local[i] = (
                nom,
                di,
                sens,
                D.CAPACITES_ATELIERS[atelier] * percent * D.MIN_CAP_RATIO,
            )
    return cons_local

# ==============================================================================
# 2. Capacité réduite avec plancher fixe
# ==============================================================================
def crise_cap(cons, atelier, percent):
    """Applique une baisse de la capacité maximale sans modifier le plancher."""
    cons_local = list(cons)
    for i, (nom, di, sens, rhs) in enumerate(cons_local):
        if nom == f"cap_max[{atelier}]":
            cons_local[i] = (
                nom,
                di,
                sens,
                D.CAPACITES_ATELIERS[atelier] * percent,
            )
    return cons_local

# ==============================================================================
# 3. Scénario crise IA
# ==============================================================================
def scenario_crise_capacite(cons):
    """Résout un scénario de crise et construit ses tableaux de synthèse."""
    Sol = M.resoudre(M.cout_objectif(),cons)
    if Sol is None:
        print("Aucune solution optimale trouvée.")
        return None
    Z, val = Sol["obj"], Sol["val"]

    cint = sum(D.COUTS_INTERNES[(v[1], v[2])] * q for v, q in val.items() if v[0] == "x")
    cext = sum(D.COUTS_EXTERNES[v[1]] * q for v, q in val.items() if v[0] == "s")
    nb_st = sum(q for v, q in val.items() if v[0] == "s")

    rows = []
    for i in D.COMPOSANTS:
        r = {"Composant": i}
        for j in D.ATELIERS:
            r[j] = round(val.get(("x", i, j), 0.0), 2) if (i, j) in D.TEMPS_USINAGE else np.nan
        r["Sous-traitance"] = round(val[("s", i)], 2)
        r["Demande"] = D.DEMANDES[i]
        r["% ST"] = round(100 * val[("s", i)] / D.DEMANDES[i], 1)
        rows.append(r)
    plan = pd.DataFrame(rows)

    rhs_map = {nom: rhs for nom, _, _, rhs in cons}
    ch = []
    for j in D.ATELIERS:
        h = sum(D.TEMPS_USINAGE[(v[1], v[2])] * q
                for v, q in val.items() if v[0] == "x" and v[2] == j)
        H = rhs_map[f"cap_max[{j}]"]
        borne_min = rhs_map[f"cap_min[{j}]"]
        ch.append({"Atelier": j, "Charge (h)": round(h, 2),
                   "Capacité (h)": H, "Borne min (h)": borne_min,
                   "Taux (%)": round(100 * h / H, 1)})
    charge = pd.DataFrame(ch)

    dual = pd.DataFrame([{"Contrainte": n,
                        "Prix d'ombre (€/unité de rhs)": round(Sol["duals"][n], 4),
                        "Écart (slack)": round(Sol["slack"][n], 4),
                        "Active": "oui" if abs(Sol["slack"][n]) < 1e-6 else "non"}
                        for n, *_ in cons])
    dual_actif = dual[(dual["Active"] == "oui") & (dual["Prix d'ombre (€/unité de rhs)"].abs() > 1e-6)]
    return {"solver": Sol["solver"],"Z":Z,"val":val,"cint":cint,"cext":cext,"nb_st":nb_st,"plan":plan,"charge":charge,"dual_actif":dual_actif}