from unittest import TestCase


class Anything:
    """Anything class. When you check if the instance of this class is equal, it will always return True."""
    def __eq__(self, _) -> bool:
        return True


class Test(TestCase):
    def test_anything(self):
        self.assertTrue(1 == Anything())
        self.assertTrue(Anything() == 1)
        self.assertTrue(Anything() == Anything())
