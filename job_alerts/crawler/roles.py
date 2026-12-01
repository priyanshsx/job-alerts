#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/crawler/roles.py
# Purpose: who to look for at a company, from the client's config.
#          contacts.role_groups: one entry per role, best first, with the title in every market language:
#            - name: Head of IT
#              titles: {en: [Head of IT, CIO], de: [IT-Leiter, Leiter IT], nl: [IT-manager], ...}
#          titles(cfg) -> every title in rank order (what the crawler looks for on team pages)
#          ranks(cfg)  -> title -> group number, so "Kierownik IT" ranks the same as "Head of IT"
#          A config with the old flat contacts.default_roles list still works (each title is its own group).
#--------------------------------------------------------------#

def _groups(cfg) -> list[list[str]]:
    contacts = getattr(cfg, "contacts", None) or {}
    groups = []
    for g in contacts.get("role_groups") or []:
        titles = g.get("titles") or {}
        flat = [t for lang in (titles.values() if isinstance(titles, dict) else [titles]) for t in (lang or [])]
        if flat:
            groups.append(list(dict.fromkeys(flat)))
    if not groups:
        groups = [[t] for t in contacts.get("default_roles") or []]
    return groups

def titles(cfg) -> list[str]:
    return [t for g in _groups(cfg) for t in g]

def ranks(cfg) -> dict[str, int]:
    out = {}
    for i, g in enumerate(_groups(cfg)):
        for t in g:
            out.setdefault(t.lower(), i)
    return out
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
