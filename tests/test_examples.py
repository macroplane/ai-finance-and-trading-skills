import re
import unittest
from xml.etree import ElementTree

from examples import render


class WorkedExamplesTest(unittest.TestCase):
    def test_skills_ship_self_contained_examples(self):
        root = render.SKILLS.parent
        readme = (root / "README.md").read_text()
        guide = (root / "docs/using-the-skills.md").read_text()
        for entry in render.SKILLS.glob("*/SKILL.md"):
            with self.subTest(skill=entry.parent.name):
                example = entry.parent / "references/example.md"
                self.assertIn("(references/example.md)", entry.read_text())
                self.assertIn(f"]({entry.relative_to(root)})", readme)
                self.assertIn(f"(../{example.relative_to(root)})", guide)
                for link in re.findall(r"\]\(([^)]+)\)", example.read_text()):
                    target = (example.parent / link).resolve()
                    self.assertIn(entry.parent, target.parents)
                    self.assertTrue(target.is_file(), link)

    def test_related_skills_name_real_skills(self):
        names = {p.parent.name for p in render.SKILLS.glob("*/SKILL.md")}
        for entry in render.SKILLS.glob("*/SKILL.md"):
            with self.subTest(skill=entry.parent.name):
                text = entry.read_text()
                self.assertIn("\n## Related skills\n", text)
                section = text.split("\n## Related skills\n", 1)[1].split("\n## ", 1)[0]
                related = re.findall(r"^- `([a-z0-9-]+)`", section, flags=re.M)
                self.assertTrue(related)
                self.assertNotIn(entry.parent.name, related)
                self.assertEqual(set(related) - names, set())

    def test_relative_links_in_docs_resolve(self):
        root = render.SKILLS.parent
        pages = [root / "README.md", root / "contributing.md", *sorted((root / "docs").glob("*.md"))]
        for page in pages:
            text = re.sub(r"`[^`\n]*`", "", page.read_text())
            for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text):
                if re.match(r"[a-z]+:", link):
                    continue
                with self.subTest(page=page.name, link=link):
                    self.assertTrue((page.parent / link).resolve().exists())

    def test_every_skill_is_in_a_playbook(self):
        root = render.SKILLS.parent
        playbooks = (root / "docs/playbooks.md").read_text()
        for entry in render.SKILLS.glob("*/SKILL.md"):
            with self.subTest(skill=entry.parent.name):
                self.assertIn(f"(../{entry.relative_to(root)})", playbooks)

    def test_charts_match_generator_and_have_accessible_titles(self):
        charts = dict(render.charts())
        self.assertEqual(set(charts), set(render.SKILLS.glob("*/assets/example.svg")))
        for path, expected in charts.items():
            with self.subTest(chart=path.parent.parent.name):
                svg = path.read_text(encoding="utf-8")
                self.assertEqual(svg, expected, "Run python3 examples/render.py")
                root = ElementTree.fromstring(svg)
                for tag in ("title", "desc"):
                    self.assertTrue(root.findtext("{http://www.w3.org/2000/svg}" + tag))

    def test_cash_example_preserves_the_combined_denominator(self):
        rows = render.funding()
        self.assertEqual([r["combined_assets"] for r in rows], [160000] * 4)
        self.assertEqual([r["combined_other_pct"] for r in rows], [36.25] * 4)
        self.assertEqual([r["combined_funds_pct"] for r in rows], [25, 31.25, 43.75, 50])
        self.assertEqual([r["combined_cash"] for r in rows], [62000, 52000, 32000, 22000])
        self.assertEqual([r["annual_interest_forgone"] for r in rows], [0, 0, 800, 1200])
        self.assertEqual([r["reserve_shortfall"] for r in rows], [0, 0, 0, 10000])
