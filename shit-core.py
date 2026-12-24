#!/usr/bin/env python3
import sys
import os
import shutil
import difflib

exit_code = int(sys.argv[1]) if len(sys.argv) > 1 else 1
raw_cmd = sys.argv[2].strip() if len(sys.argv) > 2 else ""
stderr = sys.argv[3].strip().lower() if len(sys.argv) > 3 else ""

if not raw_cmd:
    sys.exit(0)

parts = raw_cmd.split()
binary = parts[0]
args = parts[1:]

COMMON_TYPOS = {
    "gti": "git",
    "sl": "ls",
    "gerp": "grep",
    "pyhton": "python3",
    "pacamn": "pacman",
    "suod": "sudo",
    "clar": "clear",
}

def fix_stderr_errors(cmd, binary, args, stderr):
    matches = []
    if "target not found" in stderr and "pacman" in cmd:
        for helper in ("paru", "yay"):
            if shutil.which(helper):
                matches.append(cmd.removeprefix("sudo ").replace("pacman", helper, 1))

    if any(err in stderr for err in ["permission denied", "you cannot perform this operation unless you are root", "are you root"]):
        if not cmd.startswith("sudo "):
            matches.append(f"sudo {cmd}")

    if binary == "git" and "has no upstream branch" in stderr:
        for line in stderr.splitlines():
            if "git push --set-upstream" in line:
                matches.append(line.strip())

    if binary == "mkdir" and "no such file or directory" in stderr and "-p" not in args:
        matches.append(f"mkdir -p {' '.join(args)}")

    return matches

def fix_arch_pacman(cmd, binary, args, stderr):
    matches = []
    if binary == "pacman" and any(flag in cmd for flag in ["-S", "-R", "-U", "-F", "-D"]):
        if not cmd.startswith("sudo "):
            matches.append(f"sudo {cmd}")

    if binary in ("apt", "apt-get", "dnf", "yum"):
        if "install" in args:
            pkgs = [a for a in args if a not in ("install", "-y")]
            matches.append(f"sudo pacman -S {' '.join(pkgs)}")
        if "update" in args or "upgrade" in args:
            matches.append("sudo pacman -Syu")
        if "remove" in args:
            pkgs = [a for a in args if a not in ("remove", "-y")]
            matches.append(f"sudo pacman -Rs {' '.join(pkgs)}")

    if binary == "sudo" and args and args[0] in ("paru", "yay"):
        matches.append(" ".join(args))

    if "pacman" in cmd and os.path.exists("/var/lib/pacman/db.lck"):
        matches.append("sudo rm /var/lib/pacman/db.lck && " + cmd)

    return matches

def fix_git_typos(cmd, binary, args, stderr):
    matches = []
    if binary == "git" and args:
        git_subs = ["status", "commit", "push", "pull", "checkout", "branch", "merge", "diff", "log", "clone", "add", "stash", "rebase"]
        for sub in difflib.get_close_matches(args[0], git_subs, n=3, cutoff=0.65):
            if sub != args[0]:
                matches.append(f"git {sub} {' '.join(args[1:])}".strip())
    return matches

def fix_binary_typo(cmd, binary, args, stderr):
    matches = []
    path_dirs = os.environ.get("PATH", "").split(":")
    bins = {
        f for d in path_dirs if os.path.isdir(d)
        for f in os.listdir(d)
    }
    if binary not in bins:
        if binary in COMMON_TYPOS and COMMON_TYPOS[binary] in bins:
            matches.append(f"{COMMON_TYPOS[binary]} {' '.join(args)}".strip())

        for i in range(len(binary) - 1):
            swapped = binary[:i] + binary[i+1] + binary[i] + binary[i+2:]
            if swapped in bins:
                matches.append(f"{swapped} {' '.join(args)}".strip())

        # Return up to 5 closest fuzzy matches so you can cycle through them
        for match in difflib.get_close_matches(binary, bins, n=5, cutoff=0.6):
            matches.append(f"{match} {' '.join(args)}".strip())

    return matches

rules = [
    fix_stderr_errors,
    fix_arch_pacman,
    fix_git_typos,
    fix_binary_typo,
]

# Collect and deduplicate suggestions while preserving priority order
suggestions = []
for rule in rules:
    for suggestion in rule(raw_cmd, binary, list(args), stderr):
        if suggestion and suggestion != raw_cmd and suggestion not in suggestions:
            suggestions.append(suggestion)

for s in suggestions:
    print(s)
