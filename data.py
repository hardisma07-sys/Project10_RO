"""
Projet 10 — Recherche Opérationnelle (Make-or-Buy)
Fichier de données partagé : data.py
"""

# ==============================================================================
# 1. ENSEMBLES DE BASE (10 composants logiciels, 5 ateliers internes)
# ==============================================================================

COMPOSANTS = [
    "API de service",
    "Moteur de recommandation",
    "Module de securite",
    "Interface web",
    "Connecteur ERP",
    "Connecteur CRM",
    "Tableau de bord",
    "Module de facturation",
    "Journalisation",
    "Passerelle de paiement",
]

ATELIERS = [
    "Plateforme",
    "IA",
    "Donnees",
    "Front",
    "Securite",
]

# ==============================================================================
# 2. CAPACITÉS & PARAMÈTRES GLOBAUX
# ==============================================================================

# Capacités maximales nominales par atelier interne (en heures)
CAPACITES_ATELIERS = {
    "Plateforme": 519.0,
    "IA": 509.0,
    "Donnees": 546.0,
    "Front": 471.0,
    "Securite": 526.0,
}

# Bornes d'utilisation des ateliers (entre 40 % et 100 %)
MIN_CAP_RATIO = 0.40
MAX_CAP_RATIO = 1.00

# Budget global maximal alloué à la sous-traitance (en €)
BUDGET_SOUS_TRAITANCE = 60000.0

# ==============================================================================
# 3. PARAMÈTRES PAR COMPOSANT
# ==============================================================================

# Demande exacte à satisfaire par composant (en unités)
DEMANDES = {
    "API de service": 239,
    "Moteur de recommandation": 273,
    "Module de securite": 380,
    "Interface web": 281,
    "Connecteur ERP": 296,
    "Connecteur CRM": 208,
    "Tableau de bord": 308,
    "Module de facturation": 282,
    "Journalisation": 394,
    "Passerelle de paiement": 191,
}

# Plafond maximal de sous-traitance par composant (60 % max de la demande, en unités)
SOUS_TRAITANCE_MAX = {
    "API de service": 143,
    "Moteur de recommandation": 163,
    "Module de securite": 228,
    "Interface web": 168,
    "Connecteur ERP": 177,
    "Connecteur CRM": 124,
    "Tableau de bord": 184,
    "Module de facturation": 169,
    "Journalisation": 236,
    "Passerelle de paiement": 114,
}

# Part minimale de production interne par composant (40 % min de la demande, en unités)
INTERNE_MIN = {
    "API de service": 96,
    "Moteur de recommandation": 109,
    "Module de securite": 152,
    "Interface web": 112,
    "Connecteur ERP": 118,
    "Connecteur CRM": 83,
    "Tableau de bord": 123,
    "Module de facturation": 113,
    "Journalisation": 158,
    "Passerelle de paiement": 76,
}

# Coûts unitaires d'externalisation / sous-traitance (en €/unité)
COUTS_EXTERNES = {
    "API de service": 36.05,
    "Moteur de recommandation": 36.09,
    "Module de securite": 38.01,
    "Interface web": 43.19,
    "Connecteur ERP": 35.03,
    "Connecteur CRM": 57.13,
    "Tableau de bord": 46.20,
    "Module de facturation": 49.49,
    "Journalisation": 36.00,
    "Passerelle de paiement": 44.61,
}

# Les 3 ateliers internes admissibles par composant
ATELIERS_ADMISSIBLES = {
    "API de service": ("IA", "Donnees", "Securite"),
    "Moteur de recommandation": ("Donnees", "Front", "Securite"),
    "Module de securite": ("Plateforme", "IA", "Securite"),
    "Interface web": ("Plateforme", "Donnees", "Front"),
    "Connecteur ERP": ("IA", "Donnees", "Securite"),
    "Connecteur CRM": ("IA", "Donnees", "Front"),
    "Tableau de bord": ("Plateforme", "Front", "Securite"),
    "Module de facturation": ("IA", "Donnees", "Securite"),
    "Journalisation": ("Plateforme", "IA", "Securite"),
    "Passerelle de paiement": ("Plateforme", "Front", "Securite"),
}

# Liste ordonnée des 30 couples (composant, atelier) admissibles
COUPLES_ADMISSIBLES = [
    (comp, atelier)
    for comp in COMPOSANTS
    for atelier in ATELIERS_ADMISSIBLES[comp]
]

# ==============================================================================
# 4. MATRICES
# ==============================================================================

TEMPS_USINAGE = {
    ("API de service", "IA"): 0.37,
    ("API de service", "Donnees"): 0.94,
    ("API de service", "Securite"): 1.37,
    ("Moteur de recommandation", "Donnees"): 0.98,
    ("Moteur de recommandation", "Front"): 0.82,
    ("Moteur de recommandation", "Securite"): 0.7,
    ("Module de securite", "Plateforme"): 0.59,
    ("Module de securite", "IA"): 0.64,
    ("Module de securite", "Securite"): 0.7,
    ("Interface web", "Plateforme"): 1.37,
    ("Interface web", "Donnees"): 0.59,
    ("Interface web", "Front"): 0.86,
    ("Connecteur ERP", "IA"): 0.67,
    ("Connecteur ERP", "Donnees"): 1.16,
    ("Connecteur ERP", "Securite"): 1.12,
    ("Connecteur CRM", "IA"): 1.32,
    ("Connecteur CRM", "Donnees"): 0.77,
    ("Connecteur CRM", "Front"): 0.86,
    ("Tableau de bord", "Plateforme"): 1.17,
    ("Tableau de bord", "Front"): 1.35,
    ("Tableau de bord", "Securite"): 1.15,
    ("Module de facturation", "IA"): 1.2,
    ("Module de facturation", "Donnees"): 0.4,
    ("Module de facturation", "Securite"): 0.44,
    ("Journalisation", "Plateforme"): 0.8,
    ("Journalisation", "IA"): 0.43,
    ("Journalisation", "Securite"): 0.25,
    ("Passerelle de paiement", "Plateforme"): 0.57,
    ("Passerelle de paiement", "Front"): 1.06,
    ("Passerelle de paiement", "Securite"): 0.47,
}

COUTS_INTERNES = {
    ("API de service", "IA"): 27.91,
    ("API de service", "Donnees"): 34.47,
    ("API de service", "Securite"): 33.28,
    ("Moteur de recommandation", "Donnees"): 32.31,
    ("Moteur de recommandation", "Front"): 18.36,
    ("Moteur de recommandation", "Securite"): 33.54,
    ("Module de securite", "Plateforme"): 41.16,
    ("Module de securite", "IA"): 35.98,
    ("Module de securite", "Securite"): 36.51,
    ("Interface web", "Plateforme"): 33.97,
    ("Interface web", "Donnees"): 21.09,
    ("Interface web", "Front"): 35.47,
    ("Connecteur ERP", "IA"): 19.30,
    ("Connecteur ERP", "Donnees"): 20.37,
    ("Connecteur ERP", "Securite"): 21.89,
    ("Connecteur CRM", "IA"): 24.12,
    ("Connecteur CRM", "Donnees"): 26.53,
    ("Connecteur CRM", "Front"): 38.24,
    ("Tableau de bord", "Plateforme"): 26.50,
    ("Tableau de bord", "Front"): 19.27,
    ("Tableau de bord", "Securite"): 31.81,
    ("Module de facturation", "IA"): 26.47,
    ("Module de facturation", "Donnees"): 28.94,
    ("Module de facturation", "Securite"): 18.67,
    ("Journalisation", "Plateforme"): 40.41,
    ("Journalisation", "IA"): 24.03,
    ("Journalisation", "Securite"): 36.63,
    ("Passerelle de paiement", "Plateforme"): 31.34,
    ("Passerelle de paiement", "Front"): 25.46,
    ("Passerelle de paiement", "Securite"): 20.83,
}

# ==============================================================================
# 5. CONTRÔLE DE COHÉRENCE DES DONNÉES
# ==============================================================================

def verifier_donnees(strict: bool = True):
    """Vérifie l'intégrité structurelle et numérique de data.py."""
    assert len(COMPOSANTS) == 10, f"Attendu 10 composants, trouvé {len(COMPOSANTS)}"
    assert len(ATELIERS) == 5, f"Attendu 5 ateliers, trouvé {len(ATELIERS)}"
    assert len(COUPLES_ADMISSIBLES) == 30, (
        f"Attendu 30 couples admissibles, trouvé {len(COUPLES_ADMISSIBLES)}"
    )
    assert set(TEMPS_USINAGE.keys()) == set(COUPLES_ADMISSIBLES), (
        "Clés incohérentes dans TEMPS_USINAGE"
    )
    assert set(COUTS_INTERNES.keys()) == set(COUPLES_ADMISSIBLES), (
        "Clés incohérentes dans COUTS_INTERNES"
    )

    if strict:
        manquants_temps = [k for k, v in TEMPS_USINAGE.items() if v is None or v <= 0]
        manquants_couts = [k for k, v in COUTS_INTERNES.items() if v is None or v <= 0]
        assert not manquants_temps, f"TEMPS_USINAGE incomplet : {manquants_temps}"
        assert not manquants_couts, f"COUTS_INTERNES incomplet : {manquants_couts}"


if __name__ == "__main__":
    verifier_donnees(strict=False)
    nb_temps = sum(v is not None for v in TEMPS_USINAGE.values())
    nb_couts = sum(v is not None for v in COUTS_INTERNES.values())
    print(f"Structure OK : {len(COUPLES_ADMISSIBLES)} variables internes + {len(COMPOSANTS)} externes = 40 variables.")
    print(f"TEMPS_USINAGE remplis : {nb_temps}/30 | COUTS_INTERNES remplis : {nb_couts}/30")
