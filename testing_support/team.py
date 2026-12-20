"""The team, in the order of the plan's members 1 to 4.

Each entry is (name, GitHub username, short name). The username is also the name
of that person's test package.
"""
TEAM = (
    ("Mokshagna Reddy Inukollu", "mri5student", "Mokshagna"),
    ("Sai Ram Devarasetty", "Srd269051821", "Sai Ram"),
    ("Bhanu Sai Salveru", "bss22student", "Bhanu"),
    ("Kiran Reddy Lakku", "kirankumarlakku", "Kiran"),
)
NAMES = tuple(name for name, _, _ in TEAM)
LOGINS = tuple(login for _, login, _ in TEAM)
SHORT = tuple(short for _, _, short in TEAM)
