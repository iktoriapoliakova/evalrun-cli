import configparser
from dataclasses import dataclass
from pathlib import Path


class CaseError(ValueError):
    '''Raised when a case file cannot be loaded.'''


@dataclass(frozen=True)
class Case:
    case_id: str
    prompt: str
    expected: str
    stub: str = ''


def load_cases(path: Path) -> list[Case]:
    '''Load prompt cases from an INI file.'''
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with path.open('r', encoding='utf-8') as handle:
            parser.read_file(handle)
    except OSError as exc:
        raise CaseError(f'cannot read {path}: {exc}') from exc
    except configparser.Error as exc:
        raise CaseError(f'invalid INI in {path}: {exc}') from exc
    cases = []
    for name in parser.sections():
        prompt = parser.get(name, 'prompt', fallback='').strip()
        expected = parser.get(name, 'expected', fallback='').strip()
        stub = parser.get(name, 'stub', fallback='').strip()
        if not prompt:
            raise CaseError(f'case {name!r} has no prompt')
        if not expected:
            raise CaseError(f'case {name!r} has no expected value')
        cases.append(Case(case_id=name, prompt=prompt, expected=expected, stub=stub))
    if not cases:
        raise CaseError('case file contains no sections')
    return cases
