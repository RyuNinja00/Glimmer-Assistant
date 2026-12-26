"""Extract bounded test evidence from recognized runner summaries, without running anything."""
import re


def plain(output):
    """Use the same terminal text for test summaries, deliberate bugs and the displayed result."""
    if '\x1b' in output:
        output = re.sub(r'\x1b\[[0-9;?]*[ -/]*[@-~]', '', output)
    return output.replace('\r\n', '\n').replace('\r', '\n')


def summary(output):
    text = plain(output)
    found = re.search(r'(?m)^Ran (\d{1,9}) tests? in [\d.]+s\n\s*(OK|FAILED)(?: \(([^\n]{0,300})\))?\s*$', text)
    if found:
        counts = {k.strip(): int(v) for k, v in re.findall(r'([a-zA-Z ]+)=(\d{1,9})', found[3] or '')}
        total = int(found[1])
        failed = sum(counts.get(k, 0) for k in ('failures', 'errors', 'unexpected successes'))
        if found[2] == 'FAILED':
            failed = max(1, failed)
        skipped = counts.get('skipped', 0) + counts.get('expected failures', 0)
        first = re.search(r'(?m)^(?:FAIL|ERROR): ([^\n]+)', text)
        return result('unittest', total, failed, skipped, first)

    found = re.search(r'(?m)^(?:=+ *)?((?:\d{1,9} (?:passed|failed|skipped|deselected|xfailed|xpassed|errors?|warnings?)(?:, )?)+) in [\d.]+s(?: .*)?$', text)
    if found:
        counts = {k: int(v) for v, k in re.findall(r'(\d{1,9}) (\w+)', found[1])}
        failed = sum(counts.get(k, 0) for k in ('failed', 'error', 'errors'))
        skipped = counts.get('skipped', 0) + counts.get('xfailed', 0)
        total = counts.get('passed', 0) + counts.get('xpassed', 0) + failed + skipped
        if total or 'deselected' in counts:
            first = re.search(r'(?m)^(?:FAILED|ERROR) (\S+::\S+)', text)
            return result('pytest', total, failed, skipped, first)

    counts = {k: int(v) for k, v in re.findall(r'(?m)^(?:#|ℹ) (tests|pass|fail|cancelled|skipped|todo) (\d{1,9}) *$', text)}
    if {'tests', 'pass', 'fail'} <= counts.keys():
        first = re.search(r'(?m)^(?:not ok \d+ - |✖ )([^\n]+?)(?: \([\d.]+ms\))?$', text)
        return result('node', counts['tests'], counts['fail']+counts.get('cancelled', 0),
                      counts.get('skipped', 0)+counts.get('todo', 0), first)


def result(runner, total, failed, skipped, first):
    row = dict(runner=runner, total=total, passed=max(0, total-failed-skipped), failed=failed, skipped=skipped)
    if first and failed:
        row['failure'] = first[1].strip()[:180]
    return row
