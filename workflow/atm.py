"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take as many of this tray's notes as fit and pass the rest to ``self.next``; if the rest of
        the chain cannot make it, try again with one note fewer (so 60 from {50: 1, 20: 3} is 3 x 20).
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        most = min(self.count, amount // self.denomination)
        for own in range(most, -1, -1):
            rest = amount - own * self.denomination
            if rest == 0:
                return {self.denomination: own} if own else {}
            if self.next is None:
                continue
            try:
                result = self.next.plan(rest)
            except CannotDispenseError:
                continue
            return {self.denomination: own, **result} if own else result
        raise CannotDispenseError(f"{amount} cannot be made from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        for tray, following in zip(self._trays, self._trays[1:]):
            tray.set_next(following)
        self._head = self._trays[0] if self._trays else None

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError("amount must be a positive whole number")
        if amount > self.balance:
            raise InsufficientFundsError(f"the ATM holds {self.balance}, {amount} requested")
        plan = self._head.plan(amount)
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
