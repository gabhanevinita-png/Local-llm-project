import sys, unittest
sys.path.insert(0, ".")
from optimizer import optimize, compare


class T(unittest.TestCase):
    def test_shorter(self):
        p = ("Can you please provide me with a detailed explanation of the five students "
             "who have obtained the highest marks in their Operating System end semester "
             "examination, including their names and individual marks?")
        r = compare(p, optimize(p, "aggressive"))
        self.assertLess(r["optimized_tokens"], r["original_tokens"])

    def test_never_longer(self):
        r = compare("Top 5 students", optimize("Top 5 students"))
        self.assertGreaterEqual(r["tokens_saved"], 0)

    def test_quotes_protected(self):
        self.assertIn('"please keep five"', optimize('Show "please keep five" please'))


if __name__ == "__main__":
    unittest.main()
