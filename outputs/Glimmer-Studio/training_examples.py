"""Offline synthetic demonstrations. No chat hooks, training, or import of existing runs."""
import argparse
import asyncio
from contextlib import ExitStack
import json
from pathlib import Path
import secrets
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if __name__ == '__main__':
    sys.path.insert(0, str(HERE))


def verified(actual, expected):
    # Persist only our own checked projection. Never serialize raw tool output.
    if type(actual) is not type(expected) or actual != expected:
        raise ValueError('Synthetic check failed. No example saved.')
    return expected


async def demonstrate(seed, root):
    import workshop as w
    calls = []

    async def run(name, args, expected):
        response = await w.server.call_tool(name, args)
        if response.is_error:
            raise ValueError('Tool failed. No example saved.')
        result = json.loads(response.content[0].text)
        for key, value in expected.items():
            field = result
            for part in key.split("."):
                field = field[part]
            verified(field, value)
        calls.append(dict(tool=name, arguments=args, checked_fields=expected))

    # The CLI is a dedicated process. No tool server, owner workspace or model is needed.
    with ExitStack() as stack:
        for attr, name in [('BOX', 'Inbox'), ('OUT', 'Results')]:
            folder = root/name
            folder.mkdir()
            stack.enter_context(patch.object(w, attr, folder))
        stack.enter_context(patch.object(w.learning, 'enabled', return_value=False))
        count, width, height = 2 + seed // 2 % 4, 10 + seed // 8 % 60, 12 + seed // 480 % 80
        if seed % 2:
            gap = 1 + seed // 38400 % 3
            length = width * count
            pocket = [length + seed // 115200 % 10, height + 6]
            prompt = (f'Place {count} tiles of {width} by {height} mm side by side along X, touching. '
                      f'Will the group fit a {pocket} mm XY pocket with {gap} mm clearance on each outer side?')
            await run('calculate', dict(expression=f'{count} * {width}'), dict(result=length))
            margins = [pocket[0] - length - 2*gap, pocket[1] - height - 2*gap]
            fits = min(margins) >= 0
            await run('check_fit', dict(part_mm=[length,height], space_mm=pocket, clearance_per_side_mm=gap),
                      dict(fits=fits, remaining_xy_mm=margins))
            answer = ('Yes.' if fits else 'No.') + f' The group spans {length} by {height} mm. Remaining X and Y after clearance are {margins} mm.'
        else:
            pack = 2 + seed // 38400 % 12
            data = f'bin,units\nA,{width}\nB,{count}\nA,{height}\n'
            (w.BOX/'stock.csv').write_bytes(data.encode('ascii'))
            prompt = (f'Inbox/stock.csv contains\n{data}How many complete packs of {pack} can bin A supply? '
                      'Use the file and report leftover units.')
            total = width + height
            await run('summarize_csv', dict(file='Inbox/stock.csv', where="bin == 'A'", value='units'),
                      {'matching_rows': 2, 'value.total': total})
            packs, left = divmod(total, pack)
            await run('calculate', dict(expression=f'floor({total} / {pack})'), dict(result=packs))
            await run('calculate', dict(expression=f'{total} - {packs} * {pack}'), dict(result=left))
            answer = f'{total} units make {packs} complete packs with {left} units left.'
    return dict(source='synthetic-script-v1', prompt=prompt, calls=calls, answer=answer)


def main(argv=None, *, destination=HERE/'Training examples'):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collect', action='store_true', help='Run and review one generated example.')
    if not parser.parse_args(argv).collect:
        print('Collection is off. Use --collect for one local review.')
        return
    with tempfile.TemporaryDirectory() as temp:
        example = asyncio.run(demonstrate(secrets.randbelow(1152000), Path(temp).resolve()))
    record = json.dumps(example, ensure_ascii=True, allow_nan=False)
    print(json.dumps(example, indent=2))
    if input('Type SAVE to approve this example locally, or press Enter to discard. ') != 'SAVE':
        return
    destination.mkdir(exist_ok=True)
    if destination.resolve() != destination:
        raise ValueError('Training folder must be local and unlinked.')
    path = destination/(secrets.token_hex(12)+'.jsonl')
    with path.open('x', encoding='utf8') as stream:
        stream.write(record+'\n')
    print('Saved', path)


if __name__ == '__main__':
    main()
