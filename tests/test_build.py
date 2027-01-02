import io
from pathlib import Path
import re
import sys
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build


class GuideTests(unittest.TestCase):
    def test_committed_guide_matches_methods(self):
        self.assertEqual(build.guide(), (ROOT / "chatgpt/guide.md").read_text(encoding="utf-8"))
        self.assertEqual(len(set(build.METHODS)), 14)
        self.assertEqual(build.METHODS[11:], ("conversation-coordination", "observation", "resource-management"))

    def test_guides_cover_same_sections(self):
        for name in ("guide.md", "guide.pl.md"):
            text = (ROOT / "chatgpt" / name).read_text(encoding="utf-8")
            self.assertIn("0.6.0", text.splitlines()[0])
            self.assertEqual(re.findall(r"^## (\d+)\.", text, re.M),
                             [str(i) for i in range(1, len(build.METHODS) + 1)])
            for level in range(5):
                self.assertIn(f"V{level}", text)

    def test_instruction_budget(self):
        for lang in ("en", "pl"):
            text = (ROOT / f"chatgpt/core.{lang}.txt").read_text(encoding="utf-8")
            self.assertTrue(300 < len(text) <= 1500)
            self.assertLessEqual(len(text.replace("\n", "\r\n")), 1500)
            for keyword in ("ID", "§12", "§13", "§14", "HAC"):
                self.assertIn(keyword, text)

    def test_project_and_preview_controls_in_both_guides(self):
        examples = {
            "guide.md": ("One conversation", "archivist", "card ID", "Turn on HAC preview",
                         "Turn off HAC preview", "HAC microreport", "write rejected"),
            "guide.pl.md": ("Jedna rozmowa", "archiwisty", "ID karty", "Włącz podgląd HAC",
                            "Wyłącz podgląd HAC", "Mikroraport HAC", "zapis odrzucony"),
        }
        for name, (one, role, card, *commands) in examples.items():
            text = (ROOT / "chatgpt" / name).read_text(encoding="utf-8")
            coordination, reporting = text.split("## 12. ", 1)[1].split("## 13. ", 1)
            for term in (one, role, card):
                self.assertIn(term, coordination)
            for term in (*commands, "AB", "BA", "B − A"):
                self.assertIn(term, reporting)

    def test_text_only_archive(self):
        stream = io.BytesIO()
        build.package(stream)
        with ZipFile(stream) as z:
            self.assertIsNone(z.testzip())
            prefix = build.SKILL_NAME + "/"
            expected = {prefix + f"references/{name}.md" for name in build.METHODS}
            self.assertEqual(set(z.namelist()), expected | {prefix + "SKILL.md", prefix + "LICENSE.txt"})
            entry = z.read(prefix + "SKILL.md").decode()
            self.assertTrue(entry.startswith("---\nname: " + build.SKILL_NAME + "\n"))
            self.assertIn("0.6.0", entry)
            self.assertEqual(re.findall(r"^\d+\. .*?\(references/(.+?)\.md\)$", entry, re.M),
                             list(build.METHODS))
            self.assertEqual({prefix + path for path in re.findall(r"\]\(([^)]+)\)", entry)}, expected)
            self.assertTrue(all(b"\x00" not in z.read(name) for name in z.namelist()))

    def test_published_archive_matches_sources(self):
        release = ROOT / "packages" / (build.SKILL_NAME + ".zip")
        with ZipFile(release) as z:
            expected = {build.SKILL_NAME + "/" + key: text.encode() for key, text in build.skill_files()}
            self.assertEqual(len(z.namelist()), len(expected))
            self.assertEqual({name: z.read(name) for name in z.namelist()}, expected)


class Precedents(unittest.TestCase):
    def test_published_guides(self):
        for lang, guide, checks in [
            ("en", "guide.md", ["Historical context", "Counterexamples", "Timing", "Transferability"]),
            ("pl", "guide.pl.md", ["Kontekst historyczny", "Kontrprzykłady", "Moment zastosowania", "Przenoszalność"]),
        ]:
            folder = ROOT / "chatgpt"
            self.assertIn("HPA", (folder / f"core.{lang}.txt").read_text("utf8"))
            text = (folder / guide).read_text("utf8")
            for key in ["Light", "Standard", "Deep", *checks]:
                self.assertIn(f"**{key}**", text)


