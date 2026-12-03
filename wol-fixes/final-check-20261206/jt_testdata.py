"""Joint-test data for the 2026-12-06 round in a WoL bed (the bed is restored from a full backup afterwards).
jt_testdata.py <bed>: appends test techs to data/techtreey.xml and the Spanish civ's train tags to data/civs.xml,
keeping *.jt-orig copies."""
import pathlib, shutil, sys
ICON = chr(92).join(['WoL', 'ui', 'techs', 'homecity', 'mapuche', 'hc_early_tralkatufe'])
bed = pathlib.Path(sys.argv[1]); data = bed / "data"

def tech(name, dbid, effects):
    return (f"\t<Tech name ='{name}' type ='Normal'>\r\n\t\t<DBID>{dbid}</DBID>\r\n\t\t<DisplayNameID>713602</DisplayNameID>\r\n"
            "\t\t<Cost resourcetype ='Gold'>0.0000</Cost>\r\n\t\t<ResearchPoints>1.0000</ResearchPoints>\r\n"
            f"\t\t<Status>UNOBTAINABLE</Status>\r\n\t\t<Icon>{ICON}</Icon>\r\n"
            "\t\t<RolloverTextID>713603</RolloverTextID>\r\n\t\t<Flag>UniqueTech</Flag>\r\n"
            f"\t\t<Effects>\r\n{effects}\t\t</Effects>\r\n\t</Tech>\r\n")

E = lambda s: "\t\t\t" + s + "\r\n"
TECHS = [
    tech("UHCJtFreeUnits", 159981, E("<Effect type ='Data' subtype ='FreeHomeCityUnitPerBuilding' amount ='2.00' unittype ='Hussar' building ='SpanishHouse' per ='3' relativity ='Absolute'>")
         + E("\t<Target type ='Player'></Target></Effect>")),
    tech("UHCJtCardAge", 159982, E("<Effect type ='Data' subtype ='CardAge' amount ='-1.00' relativity ='Absolute'>")
         + E("\t<Target type ='Tech'>HCShipCoinCrates3</Target></Effect>")),
    tech("UHCJtTechIcon", 159983, E(f"<Effect type ='Data' subtype ='TechIcon' icon ='{ICON}' amount ='0.00' relativity ='Assign'>")
         + E("\t<Target type ='Tech'>HuntingDogs</Target></Effect>")),
    tech("UHCJtRR", 159984, ""),
]
CIV = ("\t\t<roundrobinblocktrain tech=\"UHCJtRR\">\r\n\t\t\t<building>TownCenter</building>\r\n"
       "\t\t\t<multipleblockunit>Settler</multipleblockunit>\r\n\t\t\t<units>\r\n"
       "\t\t\t\t<unit count=\"2\">Settler</unit>\r\n\t\t\t\t<unit>Pikeman</unit>\r\n\t\t\t</units>\r\n"
       "\t\t</roundrobinblocktrain>\r\n"
       "\t\t<increasingblocktrain step=\"1\" timediscount=\"2\">\r\n\t\t\t<building>Barracks</building>\r\n"
       "\t\t\t<unit>Pikeman</unit>\r\n\t\t</increasingblocktrain>\r\n")

for f in ("techtreey.xml", "civs.xml"):
    o = data / (f + ".jt-orig")
    if not o.exists():
        shutil.copy2(data / f, o)
t = (data / "techtreey.xml.jt-orig").read_bytes().decode("utf-8")
i = t.rindex("</TechTree>")
t = t[:i] + "".join(TECHS) + t[i:]
(data / "techtreey.xml").write_bytes(t.encode("utf-8"))
c = (data / "civs.xml.jt-orig").read_bytes().decode("utf-8")
a = c.index("<name>Spanish</name>")
b = c.index("</civ>", a)
c = c[:b] + CIV.lstrip("\t") + "\t" + c[b:] if False else c[:b].rstrip("\t") + CIV + "\t" + c[b:]
(data / "civs.xml").write_bytes(c.encode("utf-8"))
print("jt_testdata: 4 techs, Spanish roundrobinblocktrain + increasingblocktrain")
