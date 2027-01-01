"""Test data for multiLaunchpoint in a WoL bed: the tag on the Fort's CannonAttack and two test techs that turn it on
and off, as a card would.

    python -I tools/mlp_testdata.py <bed> [--tag 1|0|none] [--minarc DEG]   writes the data, keeping the originals as
                                                                            *.mlp-orig
    python -I tools/mlp_testdata.py <bed> --restore                         puts the originals back

Writes data\\tactics\\fort.tactics and data\\techtreey.xml, with CRLF as they are (a WoL bed reads its data loose).
--tag 1 (the default) writes <MultiLaunchpoint>1</MultiLaunchpoint> in fort.tactics' CannonAttack, --tag 0 writes it
off (a card turns it on), --tag none leaves the tactics alone. The techs UhcMlpOn and UhcMlpOff (UNOBTAINABLE, set
active by a trigger: testbed.py map's tech<N>= or at<s>=...tech:<Name>) carry
<Effect type='Data' action='CannonAttack' subtype='MultiLaunchpoint' amount='1.00' / '0.00' relativity='Assign'>
on FortFrontier.
"""
import os
import pathlib
import shutil
import sys

SUFFIX = ".mlp-orig"
PROTO = "FortFrontier"
ACTION = "CannonAttack"
TECHS = (("UhcMlpOn", "1.00"), ("UhcMlpOff", "0.00"))


def backup(path):
    orig = path.with_name(path.name + SUFFIX)
    if not orig.exists():
        shutil.copy2(path, orig)


def restore(path):
    orig = path.with_name(path.name + SUFFIX)
    if orig.exists():
        shutil.copy2(orig, path)
        orig.unlink()


def arg(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bed = pathlib.Path(sys.argv[1])
    if "steamapps" in os.fspath(bed).lower():
        sys.exit("mlp_testdata: refusing a folder inside a Steam library")
    tactics, tree = bed / "data" / "tactics" / "fort.tactics", bed / "data" / "techtreey.xml"
    if "--restore" in sys.argv:
        for path in (tactics, tree):
            restore(path)
        print("mlp_testdata: restored")
        return
    tag = arg("--tag", "1")
    minarc = arg("--minarc", None)
    if tag not in ("1", "0", "none"):
        sys.exit("mlp_testdata: --tag takes 1, 0 or none")
    for path in (tactics, tree):
        backup(path)
        shutil.copy2(path.with_name(path.name + SUFFIX), path)  # every run starts from the originals

    if tag != "none":
        text = tactics.read_bytes().decode("utf-8")
        start = text.index(f">{ACTION}</name>")
        end = text.index("</action>", start)
        attr = f' minarc="{minarc}"' if minarc else ""
        line = f"\t<MultiLaunchpoint{attr}>{tag}</MultiLaunchpoint>\r\n\t"
        text = text[:end] + line + text[end:]
        tactics.write_bytes(text.encode("utf-8"))

    text = tree.read_bytes().decode("utf-8")
    out = ""
    for name, amount in TECHS:
        out += (f"\t<Tech name ='{name}' type ='Normal'>\r\n\t\t<Status>UNOBTAINABLE</Status>\r\n"
                f"\t\t<Effects>\r\n\t\t\t<Effect type ='Data' action ='{ACTION}' amount ='{amount}' "
                f"subtype ='MultiLaunchpoint' relativity ='Assign'>\r\n\t\t\t\t<Target type ='ProtoUnit'>{PROTO}"
                "</Target></Effect>\r\n\t\t</Effects>\r\n\t</Tech>\r\n")
    at = text.rfind("</TechTree>")
    tree.write_bytes((text[:at] + out + text[at:]).encode("utf-8"))
    print(f"mlp_testdata: tag {tag}{' minarc ' + minarc if minarc else ''} on {PROTO}'s {ACTION}, techs "
          f"{', '.join(n for n, _ in TECHS)} in {os.fspath(bed)}")


if __name__ == "__main__":
    main()
