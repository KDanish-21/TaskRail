"""Framework-independent installation and build contract checks."""
import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestV15Compatibility(unittest.TestCase):
    def test_python_and_bench_allow_v15(self):
        try:
            import tomllib
        except ModuleNotFoundError:  # Python 3.10, used by the v15 CI job
            import tomli as tomllib
        from packaging.specifiers import SpecifierSet

        config = tomllib.loads((ROOT / 'pyproject.toml').read_text())
        self.assertIn('3.10', SpecifierSet(config['project']['requires-python']))
        self.assertIn('15.0.0', SpecifierSet(config['tool']['bench']['frappe-dependencies']['frappe']))

    def test_workspace_navigation_uses_v15_route(self):
        hooks = ast.parse((ROOT / 'taskrail/hooks.py').read_text())
        apps = next(ast.literal_eval(node.value) for node in hooks.body
                    if isinstance(node, ast.Assign) and any(
                        isinstance(t, ast.Name) and t.id == 'add_to_apps_screen' for t in node.targets))
        self.assertEqual(apps[0]['route'], '/app/taskrail')
        self.assertIn('href="/app/taskrail"', (ROOT / 'frontend/src/App.vue').read_text(encoding='utf-8'))

    def test_python_sources_parse_on_python310(self):
        for path in (ROOT / 'taskrail').rglob('*.py'):
            with self.subTest(path=str(path)):
                ast.parse(path.read_text(encoding='utf-8'), feature_version=(3, 10))

    def test_built_template_and_assets_exist(self):
        import re
        html = (ROOT / 'taskrail/www/taskrail.html').read_text(encoding='utf-8')
        self.assertIn('csrf_token', (ROOT / 'taskrail/www/taskrail.py').read_text())
        self.assertIn('boot', html)
        assets = re.findall(r'(?:src|href)="/assets/taskrail/frontend/([^"]+)"', html)
        self.assertTrue(assets)
        for asset in assets:
            self.assertTrue((ROOT / 'taskrail/public/frontend' / asset).is_file(), asset)


if __name__ == '__main__':
    unittest.main()
