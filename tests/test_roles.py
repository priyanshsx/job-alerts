#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: tests/test_roles.py
# Purpose: the crawler finds and ranks the right people on team pages and legal notices in every
#          market's language (English, German, Dutch, Spanish, French, Polish), names with accents included.
# Run:     python3 tests/test_roles.py
#--------------------------------------------------------------#

# Imports libraries
from job_alerts.core.config import load_config
from job_alerts.crawler import roles, site
#--------------------------------------------------------------#

LEGAL = {
    "de": ("Impressum\nMuster GmbH\nGeschäftsführer: Dr. Michael Weber, Anna-Lena Schmidt", ["Michael Weber", "Anna-Lena Schmidt"]),
    "fr": ("Mentions légales\nSAS Dupont\nGérant : François Lefèvre", ["François Lefèvre"]),
    "fr2": ("Directeur de la publication : Hélène Martin", ["Hélène Martin"]),
    "es": ("Aviso legal\nAdministrador único: Iñaki Pérez Gómez", ["Iñaki Pérez Gómez"]),
    "es2": ("Director General: José Ángel Ruiz", ["José Ángel Ruiz"]),
    "nl": ("Colofon\nAlgemeen directeur: Jan van der Berg", ["Jan van der Berg"]),
    "pl": ("Nota prawna\nPrezes Zarządu: Żaneta Woźniak\nCzłonek Zarządu: Łukasz Kowalski", ["Żaneta Woźniak", "Łukasz Kowalski"]),
    "en": ("Legal notice\nPresident: Robert Miller", ["Robert Miller"]),
}
TEAM = {
    "nl": ("Ons team\nPieter de Vries\nIT-manager\nSanne Jansen\nHoofd Logistiek", "Pieter de Vries", "IT-manager"),
    "es": ("Equipo\nCarlos Muñoz – Director de Sistemas", "Carlos Muñoz", "Director de Sistemas"),
    "fr": ("Notre équipe\nCéline Bérard, DSI", "Céline Bérard", "DSI"),
    "pl": ("Zespół\nKierownik IT: Michał Nowakowski", "Michał Nowakowski", "Kierownik IT"),
}
#--------------------------------------------------------------#

def main() -> None:
    cfg = load_config("vizcorn")
    titles, ranks = roles.titles(cfg), roles.ranks(cfg)
    assert ranks["kierownik it"] == ranks["head of it"] == ranks["dsi"], "same role, same rank"
    assert ranks["head of sap"] < ranks["head of it"] < ranks["geschäftsführer"]

    for lang, (text, expected) in LEGAL.items():
        found = [n for n, _ in site.legal_people(text)]
        print(f"legal {lang}: {found}")
        for name in expected:
            assert name in found, f"{lang}: {name} not found in {found}"

    for lang, (text, name, role) in TEAM.items():
        found = site.role_people(text, titles)
        print(f"team {lang}: {found}")
        assert (name, role) in [(n, r) for n, r in found] or any(n == name for n, _ in found), f"{lang}: {name}"

    people = [{"name": "Anna Schmidt", "role": "Geschäftsführer", "kind": "legal"},
              {"name": "Michał Nowakowski", "role": "Kierownik IT", "kind": "email"},
              {"name": "Peter Lang", "role": "Leiter SAP", "kind": "email"}]
    order = [p["name"] for p in site.ranked_people(people, titles, ranks)]
    print("ranked:", order)
    assert order == ["Peter Lang", "Michał Nowakowski", "Anna Schmidt"]

    india = load_config("vizcorn_india")
    assert roles.titles(india)[0] == "Talent Acquisition"
    print("all role tests passed")


if __name__ == "__main__":
    main()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
