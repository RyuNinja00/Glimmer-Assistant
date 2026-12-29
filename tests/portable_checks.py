"""Fast source checks with only CPython and Git. Safe to run without Studio, CAD or a GPU."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
DESK = ROOT/'outputs/Glimmer-Studio'
sys.path.insert(0,str(DESK))
import call_repair
import code_calls
import code_sections
import project_files


class Portable(unittest.TestCase):
    def test_runtime_compiles(self):
        for folder in [DESK, ROOT/'work/windows']:
            for path in folder.glob('*.py'):
                with self.subTest(file=path.name):
                    compile(path.read_bytes(),str(path),'exec')

    def test_installed_cad_dependencies(self):
        manifest = json.loads((DESK/'dependencies.json').read_bytes())
        for name, wanted in manifest.items():
            self.assertEqual(hashlib.sha256((DESK.parent/name).read_bytes()).hexdigest(),wanted,name)

    def test_lines_and_arguments(self):
        self.assertEqual(project_files.lines('x\f\u2028\r\n2\r3\n'),['x\f\u2028','2','3'])
        fields = {'first_line':{'type':'integer'}}
        self.assertEqual(call_repair.repair(dict(start_line=200),fields),({'first_line':200},1))
        args, _ = call_repair.repair(dict(start_line=200,first_line=3),fields)
        self.assertEqual(args,dict(first_line=3,start_line=200))

    def test_static_search(self):
        self.assertEqual(code_sections.portable_marks('function price() {\n const x = 1;\n return x\n}'),[(1,'price')])
        files = {'invoice.py':'from fees import charge as bill\ndef pay(): return bill()'}
        self.assertEqual(code_calls.index(files)['fees.charge'],[('invoice.py',2,'pay')])


if __name__=='__main__':
    unittest.main()
