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


    return additional(text)


def additional(text):
    """Require runner-shaped summaries with consistent counts, including skipped tests."""
    for runner, pattern in (
        ('jest',r'^[ \t]*Tests:[ \t]+(.+?),[ \t]*(\d{1,9}) total[ \t]*$'),
        ('vitest',r'^[ \t]*Tests[ \t]+(.+?)[ \t]+\((\d{1,9})\)[ \t]*$')):
        matches = re.findall(pattern, text, re.M)
        if matches:
            total = failed = skipped = 0
            for details, n in matches:
                counts = re.findall(r'(\d{1,9}) (passed|failed|skipped|todo|pending)\b', details)
                if not counts or sum(int(i) for i,_ in counts) != int(n):
                    return None
                total += int(n)
                failed += sum(int(i) for i,k in counts if k=='failed')
                skipped += sum(int(i) for i,k in counts if k not in ('passed','failed'))
            return result(runner,total,failed,skipped,re.search(r'(?m)^\s*(?:●|FAIL|×)\s+([^\n]+)',text))

    match = re.search(r'(?m)^[ \t]*(\d{1,9}) passing \([\d.]+(?:ms|s|m)\)[ \t]*$'
                      r'(?:\n[ \t]*(\d{1,9}) pending[ \t]*$)?(?:\n[ \t]*(\d{1,9}) failing[ \t]*$)?',text)
    if match:
        passed, skipped, failed = map(int,match.groups('0'))
        return result('mocha',passed+skipped+failed,failed,skipped,re.search(r'(?m)^\s*1\) ([^\n]+)',text))

    cargo = re.findall(r'(?m)^test result: (ok|FAILED)\. (\d{1,9}) passed; (\d{1,9}) failed; (\d{1,9}) ignored;', text)
    if cargo:
        if any((state=='ok') != (int(f)==0) for state,p,f,s in cargo):
            return None
        passed,failed,skipped = (sum(int(r[k]) for r in cargo) for k in (1,2,3))
        return result('cargo',passed+failed+skipped,failed,skipped,re.search(r'(?m)^test (.+?) \.\.\. FAILED$',text))

    dotnet = re.findall(r'(?m)^(Passed|Failed)!?\s*-\s*Failed:\s*(\d{1,9}),\s*Passed:\s*(\d{1,9}),\s*Skipped:\s*(\d{1,9}),\s*Total:\s*(\d{1,9})(?:,|$)',text)
    if dotnet:
        if any(int(f)+int(p)+int(s)!=int(n) or (state=='Passed')!=(int(f)==0) for state,f,p,s,n in dotnet):
            return None
        failed,skipped,total = (sum(int(r[k]) for r in dotnet) for k in (1,3,4))
        return result('dotnet',total,failed,skipped,re.search(r'(?m)^\s*Failed ([^\n]+)',text))

    # VSTest 16.7 emits separate lines. Its failure marker can arrive on
    # stderr before or after the counts, so verify both parts independently.
    blocks = re.findall(r'(?m)^Total tests: *(\d{1,9}) *\n'
                        r'((?:[ \t]+(?:Passed|Failed|Skipped): *\d{1,9} *(?:\n|\Z)){1,3})',text)
    if blocks:
        markers = re.findall(r'(?m)^Test Run (Successful|Failed)\. *$',text)
        if len(markers)!=len(blocks):
            return None
        total = failed = skipped = failures = 0
        for n, block in blocks:
            counts = re.findall(r'(Passed|Failed|Skipped): *(\d{1,9})', block)
            values = {k:int(v) for k,v in counts}
            if len(values)!=len(counts) or sum(values.values())!=int(n):
                return None
            total += int(n)
            failed += values.get('Failed',0)
            skipped += values.get('Skipped',0)
            failures += bool(values.get('Failed'))
        if markers.count('Failed')!=failures:
            return None
        return result('dotnet',total,failed,skipped,re.search(r'(?m)^ +(?:X|Failed) ([^\n]+)',text))

    # Default Go output counts packages. Avoid claiming individual test counts.
    packages = re.findall(r'(?m)^(ok|FAIL)[ \t]+\S+[ \t]+(?:[\d.]+s|\(cached\))(?:[ \t]+coverage: .*)?[ \t]*$',text)
    if packages:
        row = result('go',len(packages),packages.count('FAIL'),0,re.search(r'(?m)^--- FAIL: (\S+)',text))
        row['unit'] = 'packages'
        return row


def report_path(args, cwd, root):
    """Read only an explicitly requested JUnit destination inside this throwaway project."""
    from pathlib import Path
    for i, arg in enumerate(args):
        key, eq, path = arg.partition('=')
        if key not in ('--junitxml','--junit-xml','--junit-report'):
            continue
        if not eq:
            path = args[i+1] if i+1<len(args) else ''
        dest = Path(cwd)/path
        if path and dest.resolve()==dest and dest.is_relative_to(root):
            return dest


def report_stamp(path):
    try:
        if path and path.resolve()==path and path.is_file():
            st = path.stat()
            if st.st_nlink==1 and st.st_size<=4_000_000:
                return st.st_ino, st.st_size, st.st_mtime_ns
    except OSError:
        pass


def junit(path, before):
    """Ignore stale, unreadable or inconsistent reports. Never resolve external entities."""
    after = report_stamp(path)
    if not after or after == before:
        return None
    from lxml import etree
    try:
        root = etree.fromstring(path.read_bytes(),etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
        if root.getroottree().docinfo.doctype or etree.QName(root).localname not in ('testsuite','testsuites'):
            return None
        cases = root.findall('.//{*}testcase')
        if not cases or int(root.get('tests',len(cases))) != len(cases):
            return None
        failed = sum(any(c.find('{*}'+tag) is not None for tag in ('failure','error')) for c in cases)
        skipped = sum(c.find('{*}skipped') is not None for c in cases)
        if failed+skipped > len(cases):
            return None
        for suite in root.iter('{*}testsuite','{*}testsuites'):
            if (int(suite.get('errors','0')) or int(suite.get('failures','0'))) and not failed:
                return None
        return result('junit',len(cases),failed,skipped,None)
    except (ValueError, OSError, etree.XMLSyntaxError):
        return None


def result(runner, total, failed, skipped, first):
    row = dict(runner=runner, total=total, passed=max(0, total-failed-skipped), failed=failed, skipped=skipped)
    if first and failed:
        row['failure'] = first[1].strip()[:180]
    return row
