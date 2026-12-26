#!/usr/bin/python3 -I
# Writes Pegasus game lists from the ES-DE setup, so both frontends show the same games with the same emulators.
#   Systems and launch commands: ES-DE's es_systems.xml (stock, then ~/ES-DE/custom_systems, which wins).
#   Emulator per system: the one picked in ES-DE (<alternativeEmulator> in its gamelist), else the system's first.
#     Per-game picks (<altemulator>) are kept too. A pick that is not installed falls back to the first that is.
#   Games: every file with a system's extensions under ~/ROMs/<system>; names and descriptions from ES-DE's
#     gamelists, arcade short names (1941.zip) from ES-DE's MAME name list; artwork from ~/ES-DE/downloaded_media.
# Output: ~/.config/pegasus-frontend/metafiles/<system>.metadata.pegasus.txt, and that folder in game_dirs.txt.
# Run by teknix-pegasus before Pegasus starts; safe to run by hand. Also the library of the other frontends' syncs
# (teknix-simplemenu-sync, teknix-retroarch-sync): /usr/lib/teknix/frontends/esde_setup.py, in teknix-frontend-common.
import glob, os, re, shutil, sys
import xml.etree.ElementTree as ET

HOME = os.path.expanduser("~")
# ES-DE's own copy when it is installed, else teknix-frontend-common's (the same release's systems/ and MAME/ files)
ESDE_RES = os.environ.get("TEKNIX_ESDE_RESOURCES") or next(
    (d for d in ("/usr/share/es-de/resources", "/usr/share/teknix/es-de/resources")
     if os.path.isfile(f"{d}/systems/linux/es_systems.xml")), "/usr/share/es-de/resources")
ESDE = os.path.join(HOME, "ES-DE")
ROMS = os.path.join(HOME, "ROMs")
OUT = os.path.join(HOME, ".config/pegasus-frontend/metafiles")
GAME_DIRS = os.path.join(HOME, ".config/pegasus-frontend/game_dirs.txt")
ARCADE = {"arcade", "mame", "cps", "cps1", "cps2", "cps3", "neogeo", "fbneo", "naomi", "atomiswave", "mame-advmame"}
MEDIA = [("boxFront", "covers"), ("screenshot", "screenshots"), ("titlescreen", "titlescreens"),
         ("marquee", "marquees"), ("logo", "marquees"), ("video", "videos"), ("boxBack", "backcovers"),
         ("cartridge", "physicalmedia"), ("background", "fanart")]


def parse(path):
    try:
        return ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None


def parse_gamelist(path):
    """An ES-DE gamelist: <alternativeEmulator> and <gameList> side by side (two roots), so wrap them in one."""
    try:
        body = re.sub(r"^\s*<\?xml[^>]*\?>", "", open(path, encoding="utf-8").read())
        return ET.fromstring(f"<esde>{body}</esde>")
    except (OSError, ET.ParseError):
        return None


def systems():
    found = {}
    for path in (f"{ESDE_RES}/systems/linux/es_systems.xml", f"{ESDE}/custom_systems/es_systems.xml"):
        root = parse(path)
        for s in root.findall("system") if root is not None else []:
            name = s.findtext("name")
            found[name] = {"name": name, "fullname": s.findtext("fullname") or name,
                           "path": (s.findtext("path") or "").replace("%ROMPATH%", ROMS).replace("~", HOME),
                           "ext": (s.findtext("extension") or "").split(),
                           "commands": [(c.get("label") or "", c.text or "") for c in s.findall("command")]}
    return found


class Finder:
    """ES-DE's es_find_rules.xml: where each %EMULATOR_X% and %CORE_X% lives."""
    def __init__(self):
        self.emu_rules, self.core_rules = {}, {}
        for path in (f"{ESDE_RES}/systems/linux/es_find_rules.xml", f"{ESDE}/custom_systems/es_find_rules.xml"):
            root = parse(path)
            if root is None:
                continue
            for kind, table in (("emulator", self.emu_rules), ("core", self.core_rules)):
                for e in root.findall(kind):
                    table[e.get("name")] = [(r.get("type"), [x.text for x in r.findall("entry")]) for r in e.findall("rule")]

    def emulator(self, name):
        for kind, entries in self.emu_rules.get(name, []):
            for entry in entries:
                if kind == "systempath" and shutil.which(entry):
                    return shutil.which(entry)
                if kind == "staticpath":
                    hits = sorted(glob.glob(os.path.expanduser(entry)))
                    if hits and os.access(hits[-1], os.X_OK):
                        return hits[-1]
        return None

    def core(self, name, file):
        for kind, entries in self.core_rules.get(name, []):
            for entry in entries:
                if kind == "corepath" and os.path.isfile(os.path.join(os.path.expanduser(entry), file)):
                    return os.path.expanduser(entry)
        return None


def to_pegasus(command, finder, system):
    """An ES-DE command as a Pegasus launch line, or None if a part of it is missing or has no Pegasus equivalent."""
    if re.search(r"%(STARTDIR|INJECT|PRECOMMAND_\w+|ESCAPESPECIALS|HIDEWINDOW|RUNINBACKGROUND)%", command):
        return None
    out = command = command.replace("%ENABLESHORTCUTS% ", "")  # only changes how .desktop files run
    for m in re.finditer(r"%CORE_([\w!-]+)%/(\S+)", command):
        where = finder.core(m.group(1), m.group(2))
        if not where:
            return None
        out = out.replace(f"%CORE_{m.group(1)}%", where, 1)
    for m in re.finditer(r"%EMULATOR_([\w!-]+)%", command):
        where = finder.emulator(m.group(1))
        if not where:
            return None
        out = out.replace(m.group(0), f'"{where}"', 1)
    out = (out.replace('"%ROM%"', "%ROM%").replace("%ROM%", '"{file.path}"').replace("%ROMRAW%", '"{file.path}"')
              .replace("%BASENAME%", "{file.basename}").replace("%GAMEDIR%", "{file.dir}")
              .replace("%ROMPATH%", ROMS).replace("%ESPATH%", os.path.dirname(shutil.which("es-de") or "/usr/bin")))
    return None if "%" in re.sub(r"\{[^}]*\}", "", out) else out


def pick(system, label, finder):
    """The launch line for an emulator label, falling back to the first installed emulator of the system."""
    by_label = dict(system["commands"])
    order = ([label] if label in by_label else []) + [l for l, _ in system["commands"] if l != label]
    for l in order:
        line = to_pegasus(by_label[l], finder, system)
        if line:
            return l, line
    return None, None


def mame_names():
    root = parse(f"{ESDE_RES}/MAME/mamenames.xml")
    if root is None:
        return {}
    return {g.findtext("mamename"): g.findtext("realname") for g in root.findall("game")}


def mame_skip():
    """MAME BIOS and device files (neogeo.zip, qsound.zip): not games, so ES-DE hides them in arcade systems."""
    skip = set()
    for name, tag in (("mamebioses", "bios"), ("mamedevices", "device")):
        try:
            skip |= set(re.findall(rf"<{tag}>([^<]+)</{tag}>", open(f"{ESDE_RES}/MAME/{name}.xml").read()))
        except OSError:
            pass
    return skip


def text(value):
    """A Pegasus metafile value: continuation lines start with a space, blank lines are a lone dot."""
    lines = [l.strip() for l in (value or "").strip().splitlines()]
    return "\n  ".join(l if l else "." for l in lines)


def date(value):
    m = re.match(r"(\d{4})(\d{2})(\d{2})", value or "")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m and m.group(1) != "1970" else None


def write(system, finder, names, skip):
    root = system["path"]
    exts = {e.lower().lstrip(".") for e in system["ext"]}
    # Ports (PortMaster): only the launch scripts at the top; the folders below hold the ports' own files
    pattern = ["*"] if system["name"] == "ports" else ["**", "*"]
    files = sorted(p for p in glob.glob(os.path.join(glob.escape(root), *pattern), recursive=True)
                   if os.path.isfile(p) and p.rsplit(".", 1)[-1].lower() in exts
                   and not (system["name"] in ARCADE and os.path.splitext(os.path.basename(p))[0] in skip))
    if not files:
        return None
    gamelist = parse_gamelist(f"{ESDE}/gamelists/{system['name']}/gamelist.xml")
    chosen = gamelist.findtext("alternativeEmulator/label") if gamelist is not None else None
    label, launch = pick(system, chosen, finder)
    if not launch:
        print(f"{system['name']}: no installed emulator, skipped", file=sys.stderr)
        return None
    meta = {}
    for g in gamelist.findall("gameList/game") if gamelist is not None else []:
        path = os.path.normpath(os.path.join(root, g.findtext("path") or ""))
        meta[path] = g

    out = [f"# Written by teknix-pegasus-sync from the ES-DE setup: edits are lost on the next run.",
           f"collection: {system['fullname']}", f"shortname: {system['name']}",
           f"# emulator: {label}" + ("" if label == chosen or not chosen else f" (ES-DE's pick, {chosen}, is not installed)"),
           f"launch: {launch}", ""]
    for path in files:
        g = meta.get(path)
        if g is not None and (g.findtext("hidden") or "") == "true":
            continue
        base = os.path.splitext(os.path.basename(path))[0]
        name = (g.findtext("name") if g is not None else None) or (names.get(base) if system["name"] in ARCADE else None) or base
        out += [f"game: {text(name)}", f"file: {path}"]
        if g is not None:
            for key, tag in (("developer", "developer"), ("publisher", "publisher"), ("genre", "genre"),
                             ("players", "players"), ("description", "desc")):
                value = g.findtext(tag)
                if value and value.strip():
                    out.append(f"{key}: {text(value)}")
            if date(g.findtext("releasedate")):
                out.append(f"release: {date(g.findtext('releasedate'))}")
            if (g.findtext("rating") or "").strip() not in ("", "0"):
                out.append(f"rating: {round(float(g.findtext('rating')) * 100)}%")
            alt = g.findtext("altemulator")
            if alt and alt != label:
                game_label, game_launch = pick(system, alt, finder)
                if game_launch and game_label == alt:
                    out.append(f"launch: {game_launch}")
        rel = os.path.relpath(os.path.splitext(path)[0], root)
        for asset, folder in MEDIA:
            hits = glob.glob(glob.escape(os.path.join(ESDE, "downloaded_media", system["name"], folder, rel)) + ".*")
            if hits:
                out.append(f"assets.{asset}: {hits[0]}")
        out.append("")
    with open(os.path.join(OUT, f"{system['name']}.metadata.pegasus.txt"), "w") as f:
        f.write("\n".join(out))
    return len(files), label


def main():
    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "*.metadata.pegasus.txt")):
        os.remove(old)
    finder, names, skip = Finder(), mame_names(), mame_skip()
    for name, system in sorted(systems().items()):
        if os.path.isdir(system["path"]):
            result = write(system, finder, names, skip)
            if result:
                print(f"{name}: {result[0]} games, {result[1]}")
    lines = open(GAME_DIRS).read().splitlines() if os.path.exists(GAME_DIRS) else []
    if OUT not in lines:
        with open(GAME_DIRS, "w") as f:
            f.write("\n".join(lines + [OUT]) + "\n")


if __name__ == "__main__":
    main()
