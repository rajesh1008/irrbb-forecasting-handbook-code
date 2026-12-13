import unittest
from corners17 import grid
class Corners(unittest.TestCase):
    def test_internal(self):
        self.assertEqual(grid('internal')['amounts'],[[27375,9125],[16425,5475]])
        self.assertEqual(grid('internal')['interaction'],1460000//200)
        self.assertEqual(2190000*425//10000-146000,-52925)
    def test_external(self):
        for route,expected in [('fixed',[12775,-5475]),('floating',[27375,9125])]:
            self.assertEqual(grid(route)['amounts'][1],expected)
            self.assertEqual(grid(route)['interaction'],0)
        with self.assertRaises(ValueError):grid('unknown')
