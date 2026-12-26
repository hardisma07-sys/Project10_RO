"""Projet 10 — Make-or-Buy : modèle linéaire (Q1) résolu avec PuLP."""
import re
import pulp
import data as D

# 30 variables x_ij (production interne) + 10 variables s_i (sous-traitance)
ALL_VARS = [("x", i, j) for (i, j) in D.COUPLES_ADMISSIBLES] + [("s", i) for i in D.COMPOSANTS]


def _nom(texte: str) -> str:
    """Nom sûr pour PuLP (lettres, chiffres, _ uniquement)."""
    return re.sub(r"\W", "_", texte)


def vname(v: tuple) -> str:
    return _nom(f"x_{v[1]}_{v[2]}") if v[0] == "x" else _nom(f"s_{v[1]}")


def prix_externes(hausse: float = 0.0) -> dict:
    """Prix de sous-traitance p_i après une hausse relative (0.10 = +10 %)."""
    return {i: p * (1 + hausse) for i, p in D.COUTS_EXTERNES.items()}


def cout_objectif(hausse: float = 0.0) -> dict:
    """Coefficients de Z = sum c_ij x_ij + sum p_i s_i."""
    p = prix_externes(hausse)
    return {v: (D.COUTS_INTERNES[(v[1], v[2])] if v[0] == "x" else p[v[1]])
            for v in ALL_VARS}


def construire_contraintes(hausse: float = 0.0) -> list:
    """Liste de contraintes [(nom, {var: coef}, sens, rhs)], sens in '<=', '>=', '=='."""
    C = []
    for i in D.COMPOSANTS:
        xs = {("x", i, j): 1.0 for j in D.ATELIERS_ADMISSIBLES[i]}
        C.append((f"demande[{i}]", {**xs, ("s", i): 1.0}, "==", D.DEMANDES[i]))
        C.append((f"plafond_ST[{i}]", {("s", i): 1.0}, "<=", D.SOUS_TRAITANCE_MAX[i]))
        C.append((f"min_interne[{i}]", dict(xs), ">=", D.INTERNE_MIN[i]))
    for j in D.ATELIERS:
        heures = {("x", i, jj): D.TEMPS_USINAGE[(i, jj)]
                  for (i, jj) in D.COUPLES_ADMISSIBLES if jj == j}
        C.append((f"cap_max[{j}]", heures, "<=", D.CAPACITES_ATELIERS[j] * D.MAX_CAP_RATIO))
        C.append((f"cap_min[{j}]", dict(heures), ">=", D.CAPACITES_ATELIERS[j] * D.MIN_CAP_RATIO))
    p = prix_externes(hausse)
    C.append(("budget_ST", {("s", i): p[i] for i in D.COMPOSANTS},
              "<=", D.BUDGET_SOUS_TRAITANCE))
    return C


def resoudre(obj: dict | None = None, cons: list | None = None) -> dict | None:
    """Minimise Z. Retourne objectif, valeurs, prix d'ombre et écarts (slack)."""
    if obj is None:
        obj = cout_objectif()
    if cons is None:
        cons = construire_contraintes()

    prob = pulp.LpProblem("MakeOrBuy", pulp.LpMinimize)
    pv = {v: pulp.LpVariable(vname(v), lowBound=0) for v in ALL_VARS}
    prob += pulp.lpSum(c * pv[v] for v, c in obj.items()), "Z"

    noms_pulp = {}
    for k, (nom, coefs, sens, rhs) in enumerate(cons):
        expr = pulp.lpSum(c * pv[v] for v, c in coefs.items())
        con = (expr <= rhs) if sens == "<=" else (expr >= rhs) if sens == ">=" else (expr == rhs)
        noms_pulp[nom] = f"c{k}_{_nom(nom)}"
        prob.addConstraint(con, noms_pulp[nom])

    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    if pulp.LpStatus[prob.status] != "Optimal":
        return None

    pc = {nom: prob.constraints[n] for nom, n in noms_pulp.items()}
    return {
        "obj": pulp.value(prob.objective),
        "val": {v: pv[v].value() or 0.0 for v in ALL_VARS},
        "duals": {n: (c.pi or 0.0) for n, c in pc.items()},   # dZ*/d(rhs)
        "slack": {n: (c.slack or 0.0) for n, c in pc.items()},
        "solver": "PuLP (CBC)",
    }


# ==============================================================================
# Q5 : sensibilité au prix de sous-traitance
# ==============================================================================
def appliquer_hausse(cons, hausse):
    """Copie de cons (nominale ou de crise) avec le budget ST aux nouveaux prix."""
    p = prix_externes(hausse)
    return [(nom, {("s", i): p[i] for i in D.COMPOSANTS}, sens, rhs)
            if nom == "budget_ST" else (nom, coefs, sens, rhs)
            for nom, coefs, sens, rhs in cons]


def scenario_hausse_st(cons, hausse):
    """Résout cons avec les prix externes modifiés et détaille les coûts."""
    sol = resoudre(cout_objectif(hausse), appliquer_hausse(cons, hausse))
    if sol is None:
        return None
    p = prix_externes(hausse)
    st = {i: sol["val"][("s", i)] for i in D.COMPOSANTS}
    cext = sum(p[i] * q for i, q in st.items())
    return {**sol, "st": st, "nb_st": sum(st.values()),
            "cext": cext, "cint": sol["obj"] - cext}


def meme_decision(a, b, tol=1e-6):
    """Vrai si les 40 variables sont identiques dans les deux solutions."""
    return all(abs(a["val"][v] - b["val"][v]) < tol for v in ALL_VARS)


def seuil_basculement(cons, bas=-0.50, haut=0.0):
    """Variation de prix sous laquelle on commence à sous-traiter (dichotomie)."""
    for _ in range(30):
        milieu = (bas + haut) / 2
        resultat = scenario_hausse_st(cons, milieu)
        if resultat is None:
            haut = milieu
        elif resultat["nb_st"] > 1e-6:
            bas = milieu
        else:
            haut = milieu
    return haut


def seuils_par_composant(sol):
    """Baisse de prix requise par composant, aux coûts marginaux de sol."""
    lignes = []
    for i in D.COMPOSANTS:
        p, y = D.COUTS_EXTERNES[i], sol["duals"][f"demande[{i}]"]
        lignes.append({"Composant": i, "Prix externe": p,
                       "Coût marginal interne": round(y, 2),
                       "Surcoût ST": round(p - y, 2),
                       "Baisse requise (%)": round(100 * (p - y) / p, 1)})
    return sorted(lignes, key=lambda r: r["Baisse requise (%)"])
