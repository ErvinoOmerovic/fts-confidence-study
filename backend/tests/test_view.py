import unittest

from src.view import View


class TestView(unittest.TestCase):
    def test_truncate(self):
        self.assertEqual(View(range(5))[:3].tolist(), [0, 1, 2])
        self.assertEqual(View(range(5))[-2:].tolist(), [3, 4])
        self.assertEqual(View(range(5))[-3:-1].tolist(), [2, 3])

    def test_index(self):
        self.assertEqual(View(range(5))[4], 4)
        self.assertEqual(View(range(5))[-5], 0)

        self.assertRaises(IndexError, lambda: View(range(5))[5])
        self.assertRaises(IndexError, lambda: View(range(5))[-6])

    def test_reverse(self):
        self.assertEqual(View(range(5))[::-1].tolist(), [4, 3, 2, 1, 0])
        self.assertEqual(View(range(5))[:0:-1].tolist(), [4, 3, 2, 1])
        self.assertEqual(View(range(5))[:-1:-1].tolist(), [])

    def test_len(self):
        for i in range(100):
            v = View(range(i))
            self.assertEqual(len(v), i, f"Failed at {i=}")
            self.assertEqual(len(v[0:]), i, f"Failed at {i=}")
            self.assertEqual(len(v[1:]), max(0, i - 1), f"Failed at {i=}")
            self.assertEqual(len(v[:-1]), max(0, i - 1), f"Failed at {i=}")
            self.assertEqual(len(v[1:-1]), max(0, i - 2), f"Failed at {i=}")
            self.assertEqual(len(v[:0]), 0, f"Failed at {i=}")

            for k in range(max(-5, -i), 5):
                self.assertEqual(
                    len(v[: i + k]), max(0, min(i, i + k)), f"Failed at {i=}, {k=}"
                )

            for k in range(2, 7):
                self.assertEqual(len(v[::k]), (i - 1) // k + 1, f"Failed at {i=}, {k=}")

    def test_len_reverse(self):
        for i in range(100):
            v = View(range(i))
            self.assertEqual(len(v[::-1]), i, f"Failed at {i=}")
            self.assertEqual(len(v[-1::-1]), i, f"Failed at {i=}")
            self.assertEqual(len(v[-2::-1]), max(0, i - 1), f"Failed at {i=}")
            self.assertEqual(len(v[:0:-1]), max(0, i - 1), f"Failed at {i=}")
            self.assertEqual(len(v[-2:0:-1]), max(0, i - 2), f"Failed at {i=}")
            self.assertEqual(len(v[:-1:-1]), 0, f"Failed at {i=}")

            for k in range(2, 7):
                self.assertEqual(
                    len(v[::-k]), (i - 1) // k + 1, f"Failed at {i=}, {k=}"
                )


if __name__ == "__main__":
    unittest.main()
