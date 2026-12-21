import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import content_lint
import content_sanity
import seo_apply


class ToolTests(unittest.TestCase):
    def test_skills_shared(self):
        for skill in Path(".agents/skills").iterdir():
            linked = Path(".claude/skills") / skill.name
            self.assertTrue(linked.samefile(skill))
            data = content_lint.metadata((linked / "SKILL.md").read_text())
            self.assertEqual(data["name"], skill.name)
            self.assertTrue(data["description"])

    def test_workflows_parse(self):
        for workflow in Path(".github/workflows").glob("*.yml"):
            self.assertIn("jobs", yaml.safe_load(workflow.read_text()))

    def test_attribution(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "message"
            keep = "Update docs\n\nCo-Authored-By: Claude Smith <human@example.org>\n"
            path.write_text(keep + "🤖 Generated with Claude Code\nCo-Authored-By: Codex <bot@example.org>\n")
            subprocess.run([".githooks/commit-msg", path], check=True)
            self.assertEqual(path.read_text(), keep)

    def test_frontmatter(self):
        data = content_lint.metadata('---\ntitle: "Linux: café"\ndescription: >-\n  a\n  b\n---\nbody')
        self.assertEqual(data, {"title": "Linux: café", "description": "a b"})

    def test_legacy(self):
        post = dict(keywords=["linux"], url="/linux/", title="Linux", categories=["Linux"],
                    tags=["linux"], date="2026-01-01T00:00:00+00:00", description="Linux")
        def errors(old):
            return [msg for level, msg in content_lint.findings(post, old, ["Linux"]) if level == "error"]
        self.assertEqual(errors(post), [])
        self.assertEqual(errors(None), ["remove newly added keywords"])
        post["date"] = "2026-01-01"
        self.assertEqual(len(errors(None)), 2)

    def test_fences(self):
        with tempfile.TemporaryDirectory() as temp, contextlib.chdir(temp):
            content_sanity.POSTS.mkdir(parents=True)
            path = content_sanity.POSTS / "example.md"
            path.write_text("````md\n```\n")
            self.assertEqual(len(content_sanity.unterminated_fences()), 1)
            path.write_text(path.read_text() + "````\n~~~sh\n~~~\n")
            self.assertEqual(content_sanity.unterminated_fences(), [])

    def test_seo_paths(self):
        with tempfile.TemporaryDirectory() as temp, contextlib.chdir(temp):
            root = Path("content/post")
            root.mkdir(parents=True)
            post = root / "example.md"
            post.write_text("---\ntitle: Hello\n---\nBody\n")
            Path("other.md").touch()
            (root / "link.md").symlink_to(Path("other.md").resolve())
            pair = (str(post), "ok")
            for invalid in ["other.md", "content/post/link.md", str(post), "missing.md"]:
                with self.assertRaises(ValueError):
                    seo_apply.validate_paths([pair, (invalid, "test")])
            original = post.read_bytes()
            Path("map.json").write_text('{"content/post/example.md": "' + "a"*150 + '"}')
            with contextlib.redirect_stdout(io.StringIO()):
                seo_apply.main(["--map", "map.json"])
                self.assertEqual(post.read_bytes(), original)
                seo_apply.main(["--map", "map.json", "--apply"])
            self.assertIn("description:", post.read_text())
            self.assertEqual(next(Path("seo-backups").rglob("example.md")).read_bytes(), original)

    def test_sitemap(self):
        import indexnow
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sitemap.xml"
            path.write_text('<urlset xmlns="urn:test"><url><loc>https://citizix.com/a&amp;b</loc></url></urlset>')
            self.assertEqual(list(indexnow.sitemap_urls(path, None)), ["https://citizix.com/a&b"])
            path.write_text(path.read_text().replace("citizix.com", "example.org"))
            with self.assertRaises(ValueError):
                list(indexnow.sitemap_urls(path, None))

    def test_archive_redirects(self):
        import check_archive_redirects
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_redirects").write_text("/tags/test/page/6/ /tags/test/ 301\n")
            archive = root / "tags/test"
            archive.mkdir(parents=True)
            self.assertEqual(len(list(check_archive_redirects.check(root))), 1)
            (archive / "index.html").touch()
            self.assertEqual(list(check_archive_redirects.check(root)), [])
            page = archive / "page/6"
            page.mkdir(parents=True)
            (page / "index.html").touch()
            self.assertIn("masking", next(check_archive_redirects.check(root)))
