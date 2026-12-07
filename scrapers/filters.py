import re

def load_excluded(path):
    """Load excluded words from exclude.txt"""
    if not path.exists():
        return []
    excluded = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            excluded.append(line)
    return excluded

def is_excluded(title, excluded):
    """True if the title contains any excluded word"""
    title = title.lower()
    for word in excluded:
        if re.search(rf"\b{re.escape(word)}\b", title):
            return True
    return False