import unittest
from litepreflight import scan, inspect_book


class Checks(unittest.TestCase):
    def test_shell(self):
        self.assertEqual(list(scan("!ls\n!pip install x")), [(1, "LP01"), (2, "LP04")])

    def test_literals(self):
        self.assertFalse(list(scan('"""hello\n!ls\n"""\n# import subprocess')))

    def test_imports(self):
        self.assertEqual(list(scan("import subprocess as s\nfrom google import colab")),
                         [(1, "LP03"), (2, "LP06")])

    def test_paths(self):
        for path in ["/home/x", "C:/data/x", "~/x"]:
            self.assertEqual(list(scan(f"open({path!r})")), [(1, "LP02")])
        self.assertFalse(list(scan("open('data/x')\npd.read_csv('https://example.org/x')")))

    def test_magic(self):
        self.assertEqual(list(scan("%%bash\nls")), [(1, "LP05")])

    def test_bad_python(self):
        self.assertEqual(list(scan("x =")), [(1, "LP07")])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            list(inspect_book({"cells": [{"cell_type": "code", "source": [1]}]}))

    def test_numbering(self):
        result = list(inspect_book({"cells": [{"cell_type": "markdown"},
            {"cell_type": "code", "source": ["%pip install pandas\n", "import tkinter"]}]}))
        self.assertEqual((result[0]["cell"], result[0]["line"]), (2, 2))
