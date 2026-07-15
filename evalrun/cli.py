import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from .cases import Case, CaseError, load_cases
from .store import RunStore


def normalize(value: str) -> str:
    return ' '.join(value.strip().lower().split())


def exact_match(expected: str, actual: str) -> bool:
    return normalize(expected) == normalize(actual)


@dataclass(frozen=True)
class Result:
    case_id: str
    prompt: str
    expected: str
    actual: str
    passed: bool


class StubModel:
    '''Deterministic local model that returns fixture replies.'''

    def __init__(self, replies: dict[str, str] | None = None) -> None:
        self.replies = replies or {}

    def reply(self, prompt: str) -> str:
        return self.replies.get(prompt, '')


def run_cases(
    cases: list[Case],
    model: StubModel,
    store: RunStore | None = None,
    scorer: str = 'exact',
    source: str = 'cases.ini',
) -> list[Result]:
    if scorer != 'exact':
        raise ValueError(f'unsupported scorer: {scorer}')
    run_id = None
    if store is not None:
        run_id = store.create_run(source=source, scorer=scorer, total=len(cases))
    results: list[Result] = []
    passed_count = 0
    for case in cases:
        actual = model.reply(case.prompt)
        passed = exact_match(case.expected, actual)
        result = Result(case.case_id, case.prompt, case.expected, actual, passed)
        results.append(result)
        if passed:
            passed_count += 1
        if store is not None and run_id is not None:
            store.add_result(run_id, case.case_id, case.prompt, case.expected, actual, passed)
    if store is not None and run_id is not None:
        store.complete_run(run_id, passed_count)
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='evalrun',
        description='Run prompt cases against a local stub and score exact matches.',
    )
    parser.add_argument('cases', type=Path, help='INI file with prompt cases')
    parser.add_argument('--scorer', choices=['exact'], default='exact')
    parser.add_argument('--db', type=Path, default=Path('evalruns.sqlite3'))
    parser.add_argument('--quiet', action='store_true')
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        cases = load_cases(args.cases)
    except CaseError as exc:
        print(f'evalrun: {exc}', file=sys.stderr)
        return 2
    replies = {case.prompt: case.stub for case in cases}
    model = StubModel(replies)
    store = RunStore(args.db)
    try:
        results = run_cases(cases, model, store=store, scorer=args.scorer, source=str(args.cases))
    finally:
        store.close()
    passed = sum(1 for result in results if result.passed)
    if not args.quiet:
        for result in results:
            status = 'PASS' if result.passed else 'FAIL'
            print(f'{status} {result.case_id}')
        print(f'{passed}/{len(results)} passed')
    return 0 if passed == len(results) else 1
