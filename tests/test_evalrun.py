import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evalrun.cases import Case, CaseError, load_cases
from evalrun.cli import StubModel, exact_match, main, normalize, run_cases
from evalrun.store import RunStore

CASE_TEXT = '''
[capital]
prompt = What is the capital of France?
expected = Paris
stub = Paris

[math]
prompt = What is 2 + 2?
expected = 4
stub = 4
'''

FAIL_TEXT = '''
[bad]
prompt = Return yes
expected = yes
stub = no
'''


class CaseParsingTest(unittest.TestCase):
    def test_load_cases_reads_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.ini'
            path.write_text(CASE_TEXT, encoding='utf-8')
            cases = load_cases(path)
        self.assertEqual([case.case_id for case in cases], ['capital', 'math'])
        self.assertEqual(cases[0].stub, 'Paris')

    def test_missing_expected_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cases.ini'
            path.write_text('''[bad]
prompt = hi
''', encoding='utf-8')
            with self.assertRaises(CaseError):
                load_cases(path)


class ScoringTest(unittest.TestCase):
    def test_normalize_collapses_whitespace(self):
        self.assertEqual(normalize('  Hello   World  '), 'hello world')

    def test_exact_match_ignores_case_and_padding(self):
        self.assertTrue(exact_match(' Paris ', 'paris'))
        self.assertFalse(exact_match('4', 'four'))


class RunnerTest(unittest.TestCase):
    def test_run_cases_scores_without_store(self):
        cases = [Case('a', 'p', 'yes', 'yes'), Case('b', 'q', 'no', 'yes')]
        results = run_cases(cases, StubModel({'p': 'yes', 'q': 'yes'}))
        self.assertEqual([result.passed for result in results], [True, False])

    def test_run_cases_persists_to_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = RunStore(Path(tmp) / 'runs.sqlite3')
            try:
                cases = [Case('a', 'p', 'yes', 'yes')]
                results = run_cases(cases, StubModel({'p': 'yes'}), store=store, source='unit')
                run = store.get_run(1)
                rows = store.get_results(1)
            finally:
                store.close()
        self.assertEqual(results[0].case_id, 'a')
        self.assertEqual(run['passed'], 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['score'], 1)


class CliTest(unittest.TestCase):
    def test_main_returns_zero_when_all_cases_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp) / 'cases.ini'
            cases.write_text(CASE_TEXT, encoding='utf-8')
            db = Path(tmp) / 'runs.sqlite3'
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(cases), '--db', str(db), '--quiet'])
            self.assertEqual(code, 0)
            self.assertTrue(db.exists())

    def test_main_returns_one_when_a_case_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp) / 'cases.ini'
            cases.write_text(FAIL_TEXT, encoding='utf-8')
            db = Path(tmp) / 'runs.sqlite3'
            code = main([str(cases), '--db', str(db), '--quiet'])
        self.assertEqual(code, 1)


if __name__ == '__main__':
    unittest.main()
