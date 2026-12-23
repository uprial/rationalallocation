"""Регрессии проверки воспроизводимости. Без сети и изменений dist."""
from pathlib import Path
import shutil
import json
import os
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

from lxml import html

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / name) for name in ('scripts', 'tests/published', 'tests/browser')]


class Inventory(unittest.TestCase):
    def test_rial_piggy_bank_on_both_pages(self):
        dist = ROOT / 'dist'
        for page in ('index.html', 'brochure.html'):
            with self.subTest(page=page):
                document = html.parse(str(dist / page))
                self.assertEqual(document.xpath('//head/link[@rel="icon"]/@href'), ['favicon.svg'])
                self.assertEqual(document.xpath('//header//img/@src'), ['mark.svg'])
                mark = document.xpath('//header//img')[0]
                self.assertEqual(mark.get('width'), mark.attrib['height'])
        for name in ('mark.svg', 'favicon.svg'):
            svg = ElementTree.parse(dist / name).getroot()
            self.assertEqual(svg.get('viewBox'), '0 0 64 64')
            self.assertIsNotNone(svg.find('.//{*}path[@stroke="#068056"]'))
        favicon = ElementTree.parse(dist / 'favicon.svg').getroot()
        self.assertIn('prefers-color-scheme:dark', favicon.findtext('{*}style', ''))
        self.assertIsNotNone(favicon.find('.//{*}path[@stroke="#68f3a5"]'))

    def test_r68_git_snapshots_reject_tracked_outputs_before_build(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            shutil.copytree(ROOT / 'scripts', folder / 'scripts')
            (folder / 'scripts/check.py').write_text("print('executed build')")
            (folder / 'package-lock.json').write_text('{}')
            (folder / 'node_modules').mkdir()
            (folder / 'dist').mkdir()
            (folder / 'dist/generated.js').write_text('example')
            env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}

            def git(*args):
                return subprocess.check_output(['git', *args], cwd=folder, env=env, text=True).strip()

            git('init', '--quiet')
            git('add', '--force', 'scripts', 'dist', 'package-lock.json')
            tree = git('write-tree')
            for hook in ('pre-commit', 'pre-push'):
                with self.subTest(hook=hook):
                    result = subprocess.run([sys.executable, '-B', 'scripts/git-check.py', hook],
                                            cwd=folder, env=env, text=True, capture_output=True,
                                            input=f'refs/heads/main {tree} refs/heads/main {"0"*40}\n')
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn('dist/generated.js', result.stderr)

    def test_r69_optimized_python_must_not_silently_drop_assertions(self):
        result = subprocess.run([sys.executable, '-O', '-B', ROOT / 'scripts/check.py', '--help'],
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('PYTHONOPTIMIZE', result.stderr)

    def test_r63_incomplete_extra_empty_or_linked_file(self):
        from build import PUBLIC, inventory
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            for name in PUBLIC - {'style.css'}:
                (folder / name).write_bytes(b'x')
            with self.assertRaisesRegex(ValueError, 'style.css'):
                inventory(folder)
            style = folder / 'style.css'
            style.symlink_to(folder / 'app.js')
            with self.assertRaisesRegex(ValueError, 'style.css'):
                inventory(folder)
            style.unlink()
            style.touch()
            with self.assertRaisesRegex(ValueError, 'style.css'):
                inventory(folder)
            style.write_bytes(b'x')
            # Keep the independent file list separate from the build allowlist.
            expected = set('''index.html brochure.html style.css brochure.css brochure.js mark.svg favicon.svg
                manrope.ttf OFL.txt unicode-license.txt lucide-license.txt jspdf-license.txt
                icons.js geography.js logic.js content.js catalog.js accounts.js review.js
                registry.js portfolio.js plan-view.js export.js country.js app.js fonts.js pdf-lib.js'''.split())
            self.assertEqual({item.name for item in inventory(folder)}, expected)
            (folder / 'private.txt').touch()
            with self.assertRaisesRegex(ValueError, 'private.txt'):
                inventory(folder)

    def test_r63_one_different_byte(self):
        from verify_live import compare
        with tempfile.TemporaryDirectory() as work:
            item = Path(work) / 'file.js'
            item.write_bytes(b'abc')
            compare(item, b'abc', 'same')
            with self.assertRaisesRegex(ValueError, 'file.js'):
                compare(item, b'abd', 'other')

    def test_r63_empty_build_cannot_match_the_domain(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder / 'dist').mkdir()
            script = folder / 'tests/published/verify_live.py'
            script.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / 'tests/published/verify_live.py', script)
            (folder / 'scripts').symlink_to(ROOT / 'scripts', target_is_directory=True)
            result = subprocess.run([sys.executable, '-B', script], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn('index.html', result.stderr)


class Comparison(unittest.TestCase):
    def test_r67_changed_broker_is_saved_without_losing_history(self):
        # Alter one independent expectation in a child process. Never write into the real fixtures.
        with tempfile.TemporaryDirectory() as work:
            history = Path(work) / 'history.json'
            previous = 'LT/LT//long'
            history.write_text(json.dumps([previous]))
            program = ("require('../fixtures/ru-by.json').brokers.LT.BY = ['IB'];"
                       "require('./ru-by.cjs')")
            env = dict(os.environ, RA_FAILURES=str(history), QA_OUT=work)
            result = subprocess.run(['node', '-e', program], cwd=ROOT / 'tests/change',
                                    env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('LT/BY brokers', result.stderr)
            self.assertEqual(json.loads(history.read_text()), sorted([previous, 'LT/BY//long/LT/EUR//temporary/95000']))

    def test_r64_compare_each_order_and_identity(self):
        from compare import compare_cases
        fields = ('profile',)
        a = dict(profile='LT', observed={'orders': [['T212', 'VWCE', '80%']]})
        b = dict(profile='US', observed={'orders': [['SCH', 'VT', '32%']]})
        compare_cases([a, b], [b, a], fields, 2)
        for remote in ([a], [b, b], [a, dict(b, profile='DE')], [a, dict(b, observed={})],
                       [a, dict(b, observed={'orders': [['SCH', 'VT', '33%']]})]):
            with self.subTest(remote=remote), self.assertRaises(ValueError):
                compare_cases([a, b], remote, fields, 2)

    def test_profiles_keep_all_assertions_and_distinct_actions(self):
        from scenarios import group_cases
        for opts, checks, count in [(['--smoke'], 166, 164), (['--combined'], 746, 582),
                                     (['--combined', '--live'], 528, 418)]:
            groups, jobs = group_cases(opts)
            self.assertEqual(len(jobs), count)
            self.assertEqual(sum(len(items) for _, items in jobs), checks)
            for answers, labels in jobs:
                self.assertEqual(len({case[2] == 'change' for _, case in labels}), 1)
                for group, case in labels:
                    self.assertEqual(dict(groups[group])[case], answers)
        self.assertEqual(group_cases(['--combined', '--live']), group_cases(['--combined', '--paired']))

    def test_r64_wrong_visible_reason_with_same_stop_code(self):
        from rendered import observation
        from compare import compare_cases
        fields = ('c', 'p', 'mode', 'h')
        row = dict(c='BE', p='BY', mode='basic', h=0, stop='country', orders=[])

        def result(reason):
            view = dict(stop=reason, text=reason, links=[], orders=[], mix=[], future=[], pdf=False)
            return dict(row, observed=observation(view))

        a = result('Остановка по стране')
        b = result('Остановка по возрасту')
        with self.assertRaisesRegex(ValueError, 'BE'):
            compare_cases([a], [b], fields, 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
