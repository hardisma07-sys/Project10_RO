"""Projet 10 — Q1 à Q5 : python main.py"""
import os
import numpy as np
import pandas as pd
import data as D
import modele as M
import crise_IA as CIA


def main():
    """Exécute le modèle nominal, la crise IA et la sensibilité Q5."""

    OUT = "results"
    os.makedirs(OUT, exist_ok=True)
    D.verifier_donnees(strict=True)

    # ------------------------------------------------------- Q1 + Q2 : modèle et solution optimale
    cons = M.construire_contraintes()
    sol = M.resoudre(M.cout_objectif(), cons)
    if sol is None:
        raise SystemExit("Aucune solution optimale trouvée.")
    Z, val = sol["obj"], sol["val"]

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

    ch = []
    for j in D.ATELIERS:
        h = sum(D.TEMPS_USINAGE[(v[1], v[2])] * q
                for v, q in val.items() if v[0] == "x" and v[2] == j)
        H = D.CAPACITES_ATELIERS[j]
        ch.append({"Atelier": j, "Charge (h)": round(h, 2), "Capacité (h)": H,
                   "Borne min (h)": D.MIN_CAP_RATIO * H, "Taux (%)": round(100 * h / H, 1)})
    charge = pd.DataFrame(ch)

    # ------------------------------------------------------- Q3 : dualité
    dual = pd.DataFrame([{"Contrainte": n,
                          "Prix d'ombre (€/unité de rhs)": round(sol["duals"][n], 4),
                          "Écart (slack)": round(sol["slack"][n], 4),
                          "Active": "oui" if abs(sol["slack"][n]) < 1e-6 else "non"}
                         for n, *_ in cons])
    dual_actif = dual[(dual["Active"] == "oui") & (dual["Prix d'ombre (€/unité de rhs)"].abs() > 1e-6)]

    # valeur d'une heure supplémentaire dans l'atelier le plus contraint
    col = "Prix d'ombre (€/unité de rhs)"
    cap_max = dual[dual["Contrainte"].str.startswith("cap_max")]
    pire = cap_max.loc[cap_max[col].abs().idxmax()]
    valeur_heure = -pire[col] * D.MAX_CAP_RATIO   # € économisés par heure de capacité en plus

    # ------------------------------------------------------- sauvegardes
    with pd.ExcelWriter(f"{OUT}/resultats_projet10.xlsx") as xw:
        plan.to_excel(xw, sheet_name="Plan_production", index=False)
        charge.to_excel(xw, sheet_name="Charge_ateliers", index=False)
        dual.to_excel(xw, sheet_name="Dualite", index=False)
    plan.to_csv(f"{OUT}/plan_production.csv", index=False)

    txt = f"""PROJET 10 — MAKE-OR-BUY : SOLUTION OPTIMALE
    Solveur : {sol['solver']}
    Statut  : Optimal
    ------------------------------------------------
    Coût total optimal Z*        : {Z:,.2f} €
      dont développement interne : {cint:,.2f} €
      dont sous-traitance        : {cext:,.2f} € (budget {D.BUDGET_SOUS_TRAITANCE:,.0f} €)
    Unités sous-traitées         : {nb_st:.1f} / {sum(D.DEMANDES.values())}
    ------------------------------------------------
    PLAN DE PRODUCTION
    {plan.to_string(index=False)}
    ------------------------------------------------
    CHARGE DES ATELIERS
    {charge.to_string(index=False)}
    ------------------------------------------------
    CONTRAINTES ACTIVES (prix d'ombre non nuls)
    {dual_actif.to_string(index=False)}
    ------------------------------------------------
    VALEUR D'UNE HEURE SUPPLÉMENTAIRE
    Atelier le plus contraint    : {pire['Contrainte']}
    Valeur d'une heure en plus   : {valeur_heure:,.2f} € économisés
    """
    with open(f"{OUT}/resultats.txt", "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt)
    print("Résultats écrits dans results/")

    # ------------------------------------------------------- Q4 : Crise équipe IA
    ATELIER_CRISE = "IA"
    FACTEUR_CRISE = 0.85  # ex. 0.50 pour tester -50 %
    pct_baisse = round((1.0 - FACTEUR_CRISE) * 100, 1)

    ref_nom = {
        "solver": sol["solver"], "Z": Z, "val": val,
        "cint": cint, "cext": cext, "nb_st": nb_st,
        "plan": plan, "charge": charge, "dual_actif": dual_actif,
    }

    scenarios = {
        "crise fixe": CIA.crise_cap(cons, ATELIER_CRISE, FACTEUR_CRISE),
        "crise prop": CIA.crise_cap_prop(cons, ATELIER_CRISE, FACTEUR_CRISE),
    }

    resultats_q4 = {"nominal": ref_nom}
    comp_rows = []

    for nom, c in [("nominal", cons)] + list(scenarios.items()):
        rhs_map = {n: r for n, _, _, r in c}
        R = ref_nom if nom == "nominal" else CIA.scenario_crise_capacite(c)
        resultats_q4[nom] = R

        if R is None:
            comp_rows.append({
                "Scénario": nom,
                "Statut": "Infaisable",
                f"Cap. {ATELIER_CRISE} (h)": round(rhs_map[f"cap_max[{ATELIER_CRISE}]"], 2),
                f"Min. {ATELIER_CRISE} (h)": round(rhs_map[f"cap_min[{ATELIER_CRISE}]"], 2),
                "Z* (€)": np.nan, "Écart (€)": np.nan, "Écart (%)": np.nan,
                "Interne (€)": np.nan, "ST (€)": np.nan, "Unités ST": np.nan,
            })
            continue

        ecart = R["Z"] - Z
        pct = 100.0 * ecart / Z
        comp_rows.append({
            "Scénario": nom,
            "Statut": "Optimal",
            f"Cap. {ATELIER_CRISE} (h)": round(rhs_map[f"cap_max[{ATELIER_CRISE}]"], 2),
            f"Min. {ATELIER_CRISE} (h)": round(rhs_map[f"cap_min[{ATELIER_CRISE}]"], 2),
            "Z* (€)": round(R["Z"], 2),
            "Écart (€)": round(ecart, 2),
            "Écart (%)": round(pct, 2),
            "Interne (€)": round(R["cint"], 2),
            "ST (€)": round(R["cext"], 2),
            "Unités ST": round(R["nb_st"], 2),
        })

    comp = pd.DataFrame(comp_rows)

    # Évite de réafficher deux fois le même détail quand fixe et prop coïncident
    r_fixe, r_prop = resultats_q4["crise fixe"], resultats_q4["crise prop"]
    identiques = (
        r_fixe is not None and r_prop is not None
        and abs(r_fixe["Z"] - r_prop["Z"]) < 1e-6
        and r_fixe["plan"].equals(r_prop["plan"])
        and r_fixe["dual_actif"].equals(r_prop["dual_actif"])
    )
    if identiques:
        a_afficher = [("CRISE FIXE & PROP", r_fixe)]
    else:
        a_afficher = [(nom.upper(), resultats_q4[nom]) for nom in scenarios if resultats_q4[nom] is not None]

    blocs_q4 = []
    if identiques:
        blocs_q4.append(
            "------------------------------------------------\n"
            f"Note : plancher minimal {ATELIER_CRISE} inactif — crise fixe et crise prop sont identiques."
        )

    for titre, R in a_afficher:
        ecart = R["Z"] - Z
        pct = 100.0 * ecart / Z
        blocs_q4.append(f"""------------------------------------------------
    DÉTAIL — {titre}
    Coût total optimal Z*        : {R['Z']:,.2f} € ({ecart:+,.2f} € / {pct:+.2f} % vs nominal)
      dont développement interne : {R['cint']:,.2f} €
      dont sous-traitance        : {R['cext']:,.2f} € (budget {D.BUDGET_SOUS_TRAITANCE:,.0f} €)
    Unités sous-traitées         : {R['nb_st']:.1f} / {sum(D.DEMANDES.values())}
    ------------------------------------------------
    PLAN DE PRODUCTION ({titre})
    {R['plan'].to_string(index=False)}
    ------------------------------------------------
    CHARGE DES ATELIERS ({titre})
    {R['charge'].to_string(index=False)}
    ------------------------------------------------
    CONTRAINTES ACTIVES ({titre})
    {R['dual_actif'].to_string(index=False)}""")

    R_ref = r_fixe if r_fixe is not None else r_prop
    if R_ref is not None:
        gamma_nom = sol["duals"][f"cap_max[{ATELIER_CRISE}]"]
        delta_h = D.CAPACITES_ATELIERS[ATELIER_CRISE] * (1.0 - FACTEUR_CRISE)
        extrap = -gamma_nom * delta_h
        if abs(extrap) < 1e-9:
            extrap = 0.0
        surcout = R_ref["Z"] - Z
        lbl_extrap = f"Extrapolation (-{delta_h:.2f} h)"
        lbl_gamma = f"Prix d'ombre cap_max[{ATELIER_CRISE}]"
        lbl_surcout = "Surcoût réel"
        lbl_ecart = "Écart (changement de base)"
        blocs_q4.append(f"""------------------------------------------------
    CONTRÔLE DU PRIX D'OMBRE NOMINAL (Q3 vs Q4)
    {lbl_gamma:<28} : {gamma_nom:.4f} €/h
    {lbl_extrap:<28} : {extrap:+,.2f} €
    {lbl_surcout:<28} : {surcout:+,.2f} €
    {lbl_ecart:<28} : {surcout - extrap:+,.2f} €""")
    else:
        blocs_q4.append("------------------------------------------------\nAucun scénario de crise faisable.")

    txt_q4 = f"""
    PROJET 10 — Q4 : CRISE ÉQUIPE {ATELIER_CRISE} (-{pct_baisse:g} %)
    Solveur : {sol['solver']}
    Capacité {ATELIER_CRISE} : {D.CAPACITES_ATELIERS[ATELIER_CRISE]:.2f} h -> {D.CAPACITES_ATELIERS[ATELIER_CRISE] * FACTEUR_CRISE:.2f} h
    ------------------------------------------------
    COMPARAISON DES SCÉNARIOS
    {comp.to_string(index=False)}
    """ + "\n".join(blocs_q4) + "\n"

    with open(f"{OUT}/resultats_q4.txt", "w", encoding="utf-8") as f:
        f.write(txt_q4)
    print(txt_q4)
    print(f"Résultats Q4 écrits dans {OUT}/resultats_q4.txt")

    # ------------------------------------------------------- Q5 : hausse de la sous-traitance
    HAUSSE_ST = 0.10  # +10 % sur le coût de sous-traitance

    comp5_rows = []
    for nom, c in [("nominal", cons)] + list(scenarios.items()):
        avant = M.scenario_hausse_st(c, 0.0)
        apres = M.scenario_hausse_st(c, HAUSSE_ST)
        if avant is None or apres is None:
            comp5_rows.append({"Scénario": nom, "Décision": "Infaisable"})
            continue
        comp5_rows.append({
            "Scénario": nom,
            "Z* avant (€)": round(avant["obj"], 2),
            f"Z* {HAUSSE_ST:+.0%} (€)": round(apres["obj"], 2),
            "Écart (€)": round(apres["obj"] - avant["obj"], 2),
            "Unités ST": round(apres["nb_st"], 2),
            "Décision": "inchangée" if M.meme_decision(avant, apres) else "MODIFIÉE",
        })
    comp5 = pd.DataFrame(comp5_rows)

    sol_hausse = M.scenario_hausse_st(cons, HAUSSE_ST)
    dual5 = pd.DataFrame([{"Contrainte": n,
                           "Nominal": round(sol["duals"][n], 4),
                           f"Prix {HAUSSE_ST:+.0%}": round(sol_hausse["duals"][n], 4)}
                          for n in ("cap_max[IA]", "cap_min[Plateforme]", "budget_ST")])

    seuils = pd.DataFrame(M.seuils_par_composant(sol))

    balayage_rows = []
    for pct in (-50, -40, -30, -20, -10, -5, -4, -3, 0, 10, 20):
        R = M.scenario_hausse_st(cons, pct / 100)
        balayage_rows.append({
            "Variation (%)": pct,
            "Z* (€)": round(R["obj"], 2),
            "Unités ST": round(R["nb_st"], 1),
            "ST (€)": round(R["cext"], 2),
            "Composants sous-traités": ", ".join(i for i, q in R["st"].items() if q > 1e-6) or "aucun",
        })
    balayage = pd.DataFrame(balayage_rows)
    seuil = M.seuil_basculement(cons)

    # coûts cachés (taux supposés) pour le composant le plus proche du basculement
    proche = seuils.iloc[0]
    marginal = sol["duals"][f"demande[{proche['Composant']}]"]
    caches = pd.DataFrame([{
        "Coûts cachés supposés (%)": t,
        "Prix max acceptable (€)": round(marginal / (1 + t / 100), 2),
        "Remise à obtenir (%)": round(100 * (1 - marginal / (1 + t / 100) / proche["Prix externe"]), 1),
    } for t in (5, 10, 20, 30)])

    decision = "NE CHANGE PAS" if M.meme_decision(sol, sol_hausse) else "CHANGE"
    txt_q5 = f"""
    PROJET 10 — Q5 : SOUS-TRAITANCE {HAUSSE_ST:+.0%}
    Solveur : {sol['solver']}
    ------------------------------------------------
    COMPARAISON DES SCÉNARIOS
    {comp5.to_string(index=False)}
    ------------------------------------------------
    Décision au nominal avec {HAUSSE_ST:+.0%} : {decision}
    ------------------------------------------------
    PRIX D'OMBRE (Q3 vs Q5)
    {dual5.to_string(index=False)}
    ------------------------------------------------
    SEUIL PAR COMPOSANT (base nominale)
    {seuils.to_string(index=False)}
    ------------------------------------------------
    BALAYAGE DU PRIX EXTERNE
    {balayage.to_string(index=False)}
    Seuil de basculement : {100 * seuil:.3f} %
    ------------------------------------------------
    COÛTS CACHÉS (hypothèses) — {proche['Composant']}
    {caches.to_string(index=False)}
    """

    with open(f"{OUT}/resultats_q5.txt", "w", encoding="utf-8") as f:
        f.write(txt_q5)
    print(txt_q5)
    print(f"Résultats Q5 écrits dans {OUT}/resultats_q5.txt")
    verifier_exports(OUT)

def verifier_exports(out_dir):
    """Vérifie les cinq exports générés et leurs formats attendus."""
    xlsx = os.path.join(out_dir, "resultats_projet10.xlsx")
    csv = os.path.join(out_dir, "plan_production.csv")
    txt_files = [
        os.path.join(out_dir, "resultats.txt"),
        os.path.join(out_dir, "resultats_q4.txt"),
        os.path.join(out_dir, "resultats_q5.txt"),
    ]
    if not os.path.isfile(xlsx):
        raise RuntimeError("Export Excel absent: " + xlsx)
    with pd.ExcelFile(xlsx) as workbook:
        if set(workbook.sheet_names) != {"Plan_production", "Charge_ateliers", "Dualite"}:
            raise RuntimeError("Feuilles Excel inattendues")
    if not os.path.isfile(csv):
        raise RuntimeError("Export CSV absent: " + csv)
    plan = pd.read_csv(csv)
    if len(plan) != len(D.COMPOSANTS):
        raise RuntimeError("Le nombre de lignes du CSV diffère des composants")
    for txt_file in txt_files:
        if not os.path.isfile(txt_file):
            raise RuntimeError("Export texte absent: " + txt_file)
        with open(txt_file, "r", encoding="utf-8") as file:
            if not file.read().strip():
                raise RuntimeError("Export texte vide: " + txt_file)
    print("Vérification des 5 fichiers exports : OK")


if __name__ == "__main__":
    main()
