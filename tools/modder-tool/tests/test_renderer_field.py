"""The Renderer entry: saving rendererOption on adds the OptionRenderer field to data\\options.xml (after Anti-alias
Quality, in the file's line ends), off takes it out when the program added it, Restore everything undoes it, a field
added by hand stays, a file that is not the game's is refused, and the options-menu pack's field in the same file
comes and goes on its own, in either order."""
import os
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from modder_tool import manager as managermod, optionsxml  # noqa: E402

FIXES = HERE.parents[2] / "wol-fixes"

OPTIONS = (
    '<?xml version="1.0" encoding="utf-8"?>\r\n<options>\r\n'
    '\t<group>\r\n\t\t$$1$$Game Options\r\n\t\t<section expanded="true">\r\n'
    '\t\t\t<field>\r\n\t\t\t\tCheckBox\r\n\t\t\t\t<name>OptionShowHPOnAlt</name>\r\n'
    '\t\t\t\t<label>(Alt) Shows hitpoint bars</label>\r\n\t\t\t</field>\r\n'
    '\t\t</section>\r\n\t</group>\r\n'
    '\t<group>\r\n\t\t$$37086$$Graphics Options\r\n\t\t<section expanded="true">\r\n'
    '\t\t\t<field>\r\n\t\t\t\tCheckBox\r\n\t\t\t\t<name>OptionGrfxWindowMode</name>\r\n\t\t\t</field>\r\n'
    '\t\t\t<field>\r\n\t\t\t\tDropDown\r\n\t\t\t\t<name>OptionGrfxAAQuality</name>\r\n'
    '\t\t\t\t<value>Off</value>\r\n\t\t\t</field>\r\n'
    '\t\t</section>\r\n\t</group>\r\n</options>\r\n')


class RendererFieldTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.game = base / "game"
        (self.game / "data").mkdir(parents=True)
        (self.game / "engine-ext").mkdir()
        (self.game / "age3y.exe").write_bytes(b"MZ")
        (self.game / "engine-ext" / "engine-ext.cfg").write_bytes(b"#template\r\n")
        self.options = self.game / "data" / "options.xml"
        self.options.write_bytes(OPTIONS.encode("utf-8"))
        self.m = managermod.Manager(self.game, FIXES, base / "journals", log=self.lines.append)

    lines = []

    def tearDown(self):
        self.tmp.cleanup()

    def text(self):
        return self.options.read_bytes().decode("utf-8")

    def vulkan(self, on):
        return self.m.save_options({"rendererOption": (on, "")})

    def test_add_remove_restore(self):
        self.vulkan(True)
        t = self.text()
        self.assertTrue(optionsxml.has_field(t))
        self.assertLess(t.index("OptionGrfxAAQuality"), t.index("OptionRenderer"))  # right after Anti-alias Quality
        self.assertNotIn("\n\t", t.replace("\r\n", ""))  # its line ends are the file's (CRLF)
        self.assertIn("\t\t\t\t<value>DirectX 9</value>\r\n\t\t\t\t<value>Vulkan (DXVK)</value>", t)
        self.assertEqual(self.m.renderer_field(), "ours")
        self.vulkan(False)
        self.assertEqual(self.text(), OPTIONS)  # byte for byte
        self.vulkan(True)
        self.m.restore_everything()
        self.assertEqual(self.text(), OPTIONS)
        self.assertEqual(self.m.renderer_field(), "none")

    def test_field_there_already_is_left_alone(self):
        by_hand, _ = optionsxml.add(OPTIONS)
        self.options.write_bytes(by_hand.encode("utf-8"))
        self.vulkan(True)
        self.assertEqual(self.text(), by_hand)
        self.assertEqual(self.m.renderer_field(), "other")
        self.vulkan(False)
        self.assertEqual(self.text(), by_hand)  # not added by the program: it stays

    def test_foreign_or_missing_file_refused(self):
        cfg = (self.game / "engine-ext" / "engine-ext.cfg").read_bytes()
        self.options.write_bytes(b"<options><group>Sounds<section/></group></options>")
        with self.assertRaises(managermod.PackError) as e:
            self.vulkan(True)
        self.assertIn("does not look like the game's", str(e.exception))
        self.assertEqual((self.game / "engine-ext" / "engine-ext.cfg").read_bytes(), cfg)  # nothing written
        self.options.unlink()
        with self.assertRaises(managermod.PackError) as e:
            self.vulkan(True)
        self.assertIn("missing", str(e.exception))

    def test_with_the_options_menu_pack_renderer_first(self):
        self.vulkan(True)
        self.m.apply_pack("options-menu")
        t = self.text()
        self.assertTrue(optionsxml.has_field(t) and optionsxml.has_field(t, "OptionDisplayedRange"))
        self.vulkan(False)  # the Renderer entry goes, the check box stays
        t = self.text()
        self.assertFalse(optionsxml.has_field(t))
        self.assertTrue(optionsxml.has_field(t, "OptionDisplayedRange"))
        self.m.remove_pack("options-menu")
        self.assertEqual(self.text(), OPTIONS)

    def test_with_the_options_menu_pack_pack_first(self):
        self.m.apply_pack("options-menu")
        self.vulkan(True)
        self.m.remove_pack("options-menu")  # its check box goes, the Renderer entry stays
        t = self.text()
        self.assertTrue(optionsxml.has_field(t))
        self.assertFalse(optionsxml.has_field(t, "OptionDisplayedRange"))
        self.vulkan(False)
        self.assertEqual(self.text(), OPTIONS)

    def test_restore_everything_with_both(self):
        for first in ("pack", "renderer"):
            with self.subTest(first=first):
                if first == "pack":
                    self.m.apply_pack("options-menu")
                    self.vulkan(True)
                else:
                    self.vulkan(True)
                    self.m.apply_pack("options-menu")
                self.m.restore_everything()
                self.assertEqual(self.text(), OPTIONS)

    def test_utf16_and_lf_files_keep_their_form(self):
        lf = OPTIONS.replace("\r\n", "\n")
        self.options.write_bytes(b"\xff\xfe" + lf.encode("utf-16-le"))
        self.vulkan(True)
        raw = self.options.read_bytes()
        self.assertTrue(raw.startswith(b"\xff\xfe"))
        self.assertNotIn("\r", raw[2:].decode("utf-16-le"))
        self.vulkan(False)
        self.assertEqual(self.options.read_bytes(), b"\xff\xfe" + lf.encode("utf-16-le"))


class DxvkFolderTest(unittest.TestCase):
    def test_restore_takes_the_folder_with_dxvks_log(self):
        import zipfile
        from modder_tool import dll, journal as journalmod
        tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(tmp.name)
        game = base / "game"
        game.mkdir()
        z = base / "UHC-9.9.9.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("UHC-9.9.9/beside-another-dll/dinput8.dll", b"MZ")
            f.writestr("UHC-9.9.9/dxvk/d3d9.dll", b"MZ dxvk")
            f.writestr("UHC-9.9.9/dxvk/LICENSE.txt", b"zlib")
        j = journalmod.Journal(game, base / "journals")
        release = dll.Release(z)
        dll.install_dxvk(game, release, j, log=lambda s: None)
        release.close()
        (game / "dxvk" / "age3y_d3d9.log").write_text("DXVK started")  # what the game writes with Vulkan
        j.restore_everything(log=lambda s: None)
        self.assertFalse((game / "dxvk").exists())
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
