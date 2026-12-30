#!/usr/bin/env python3
"""
Vending Machine Simulation Using Finite State Machine (FSM)
BCS503 Theory of Computation - Assignment 2, Topic 11
Team: Ishaan Gupta and Keshav Kumar Agrawal

The machine is modelled as a deterministic finite automaton (DFA-style FSM):
    M = (Q, Sigma, delta, q0, F)
    Q     = set of states
    Sigma = set of input events
    delta = transition function  delta(state, event) -> next_state
    q0    = IDLE (start state)
    F     = {IDLE} (accepting / ready state after a completed transaction)

Every user action is an input symbol. The current state plus the event
decides the next state through the explicit TRANSITIONS table below.
No action is allowed unless a transition exists for it, which is exactly
how a real vending-machine controller prevents invalid sequences such as
dispensing without payment.
"""
from dataclasses import dataclass, field
from enum import Enum


class State(Enum):
    IDLE = "IDLE"                            # waiting, balance = 0
    ACCEPTING_MONEY = "ACCEPTING_MONEY"      # balance > 0, no product yet
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"  # selected, need more money
    OUT_OF_STOCK = "OUT_OF_STOCK"            # selected product unavailable
    DISPENSING = "DISPENSING"                # product being delivered
    RETURNING_CHANGE = "RETURNING_CHANGE"    # change being returned
    REFUNDING = "REFUNDING"                  # cancel: money being returned


class Event(Enum):
    INSERT_MONEY = "INSERT_MONEY"
    SELECT_PRODUCT = "SELECT_PRODUCT"
    CANCEL = "CANCEL"
    DISPENSE_COMPLETE = "DISPENSE_COMPLETE"
    CHANGE_RETURNED = "CHANGE_RETURNED"
    REFUND_COMPLETE = "REFUND_COMPLETE"
    RESTOCK = "RESTOCK"
    RESET = "RESET"


# Explicit transition function delta(state, event) -> next_state.
# SELECT_PRODUCT is refined by guards (stock and balance) in select():
# the table lists every state reachable from a selection.
TRANSITIONS = {
    (State.IDLE, Event.INSERT_MONEY): State.ACCEPTING_MONEY,
    (State.IDLE, Event.SELECT_PRODUCT): State.INSUFFICIENT_BALANCE,
    (State.IDLE, Event.CANCEL): State.IDLE,
    (State.IDLE, Event.RESTOCK): State.IDLE,
    (State.IDLE, Event.RESET): State.IDLE,
    (State.ACCEPTING_MONEY, Event.INSERT_MONEY): State.ACCEPTING_MONEY,
    (State.ACCEPTING_MONEY, Event.SELECT_PRODUCT): State.DISPENSING,
    (State.ACCEPTING_MONEY, Event.CANCEL): State.REFUNDING,
    (State.ACCEPTING_MONEY, Event.RESET): State.IDLE,
    (State.INSUFFICIENT_BALANCE, Event.INSERT_MONEY): State.ACCEPTING_MONEY,
    (State.INSUFFICIENT_BALANCE, Event.SELECT_PRODUCT): State.DISPENSING,
    (State.INSUFFICIENT_BALANCE, Event.CANCEL): State.REFUNDING,
    (State.INSUFFICIENT_BALANCE, Event.RESET): State.IDLE,
    (State.OUT_OF_STOCK, Event.INSERT_MONEY): State.ACCEPTING_MONEY,
    (State.OUT_OF_STOCK, Event.SELECT_PRODUCT): State.DISPENSING,
    (State.OUT_OF_STOCK, Event.CANCEL): State.REFUNDING,
    (State.OUT_OF_STOCK, Event.RESTOCK): State.ACCEPTING_MONEY,
    (State.OUT_OF_STOCK, Event.RESET): State.IDLE,
    (State.DISPENSING, Event.DISPENSE_COMPLETE): State.RETURNING_CHANGE,
    (State.RETURNING_CHANGE, Event.CHANGE_RETURNED): State.IDLE,
    (State.REFUNDING, Event.REFUND_COMPLETE): State.IDLE,
}

DENOMINATIONS = [500, 200, 100, 50, 20, 10, 5]  # rupees, for change making
ACCEPTED = [5, 10, 20, 50, 100, 200, 500]


@dataclass
class Product:
    code: str
    name: str
    price: int
    stock: int


def default_products():
    return {
        "A1": Product("A1", "Water Bottle", 20, 5),
        "A2": Product("A2", "Potato Chips", 30, 4),
        "A3": Product("A3", "Chocolate Bar", 40, 3),
        "B1": Product("B1", "Cold Drink", 50, 4),
        "B2": Product("B2", "Biscuits", 25, 6),
        "B3": Product("B3", "Fruit Juice", 60, 2),
    }


def make_change(amount):
    """Greedy change in available denominations. Returns {denom: count}."""
    change = {}
    for d in DENOMINATIONS:
        while amount >= d:
            change[d] = change.get(d, 0) + 1
            amount -= d
    return change


@dataclass
class VendingMachine:
    products: dict = field(default_factory=default_products)
    state: State = State.IDLE
    balance: int = 0
    trace: list = field(default_factory=list)
    selected: str = None
    last_dispensed: str = None
    last_change: dict = field(default_factory=dict)
    last_refund: int = 0
    total_sales: int = 0
    items_sold: int = 0

    # ---- FSM core -------------------------------------------------------
    def _transition(self, event, next_state, note=""):
        old = self.state
        self.state = next_state
        entry = {"from": old.value, "event": event.value,
                 "to": next_state.value, "balance": self.balance, "note": note}
        self.trace.append(entry)
        return entry

    def _allowed(self, event):
        return (self.state, event) in TRANSITIONS

    # ---- Events ---------------------------------------------------------
    def insert_money(self, amount):
        if amount not in ACCEPTED:
            return {"ok": False, "message": f"Rs {amount} not accepted. Use {ACCEPTED}."}
        if not self._allowed(Event.INSERT_MONEY):
            return {"ok": False, "message": f"Cannot insert money in state {self.state.value}."}
        self.balance += amount
        nxt = TRANSITIONS[(self.state, Event.INSERT_MONEY)]
        self._transition(Event.INSERT_MONEY, nxt, f"Inserted Rs {amount}")
        return {"ok": True, "message": f"Inserted Rs {amount}. Balance Rs {self.balance}."}

    def select_product(self, code):
        code = code.upper()
        if code not in self.products:
            return {"ok": False, "message": f"Invalid product code {code}."}
        if not self._allowed(Event.SELECT_PRODUCT):
            return {"ok": False, "message": f"Cannot select in state {self.state.value}."}
        p = self.products[code]
        self.selected = code
        # Guard 1: stock
        if p.stock <= 0:
            self._transition(Event.SELECT_PRODUCT, State.OUT_OF_STOCK,
                             f"{p.name} out of stock")
            return {"ok": False, "message": f"{p.name} is out of stock. Choose another or cancel for refund."}
        # Guard 2: balance
        if self.balance < p.price:
            need = p.price - self.balance
            self._transition(Event.SELECT_PRODUCT, State.INSUFFICIENT_BALANCE,
                             f"{p.name} Rs {p.price}, need Rs {need} more")
            return {"ok": False, "message": f"Insufficient balance. {p.name} costs Rs {p.price}, insert Rs {need} more."}
        # Success path: DISPENSING -> RETURNING_CHANGE -> IDLE
        self._transition(Event.SELECT_PRODUCT, State.DISPENSING, f"Selected {p.name}")
        p.stock -= 1
        self.items_sold += 1
        self.total_sales += p.price
        self.last_dispensed = p.name
        change_amount = self.balance - p.price
        self.last_change = make_change(change_amount)
        self.balance = 0
        self._transition(Event.DISPENSE_COMPLETE, State.RETURNING_CHANGE,
                         f"Dispensed {p.name}")
        self._transition(Event.CHANGE_RETURNED, State.IDLE,
                         f"Change Rs {change_amount} returned")
        self.selected = None
        return {"ok": True, "message": f"Dispensed {p.name}. Change returned: Rs {change_amount} {self.last_change if change_amount else ''}".strip(),
                "change": self.last_change, "change_amount": change_amount}

    def cancel(self):
        if self.balance == 0:
            self._transition(Event.CANCEL, State.IDLE, "Cancel with no balance")
            return {"ok": True, "message": "Nothing to refund.", "refund": 0}
        if not self._allowed(Event.CANCEL):
            return {"ok": False, "message": f"Cannot cancel in state {self.state.value}."}
        refund = self.balance
        self.last_refund = refund
        self.balance = 0
        self._transition(Event.CANCEL, State.REFUNDING, f"Refund Rs {refund}")
        self._transition(Event.REFUND_COMPLETE, State.IDLE, "Refund complete")
        self.selected = None
        return {"ok": True, "message": f"Cancelled. Refunded Rs {refund}.", "refund": refund}

    def restock(self, code, qty=5):
        code = code.upper()
        if code not in self.products:
            return {"ok": False, "message": f"Invalid product code {code}."}
        self.products[code].stock += qty
        if self._allowed(Event.RESTOCK):
            nxt = TRANSITIONS[(self.state, Event.RESTOCK)]
            # Keep ACCEPTING_MONEY if money is inserted, else IDLE
            if self.balance > 0 and nxt == State.IDLE:
                nxt = State.ACCEPTING_MONEY
            self._transition(Event.RESTOCK, nxt, f"Restocked {code} +{qty}")
        return {"ok": True, "message": f"Restocked {self.products[code].name}: stock {self.products[code].stock}."}

    def reset(self):
        refund = self.balance
        self.balance = 0
        self.selected = None
        self._transition(Event.RESET, State.IDLE, "Machine reset")
        return {"ok": True, "message": f"Reset. Refunded Rs {refund}." if refund else "Reset."}

    def status(self):
        return {"state": self.state.value, "balance": self.balance,
                "products": {c: {"name": p.name, "price": p.price, "stock": p.stock}
                             for c, p in self.products.items()},
                "total_sales": self.total_sales, "items_sold": self.items_sold}


def demo():
    vm = VendingMachine()
    print("=== Vending Machine FSM Demo ===")
    for action in [lambda: vm.insert_money(50),
                   lambda: vm.select_product("A3"),   # chocolate 40, change 10
                   lambda: vm.insert_money(20),
                   lambda: vm.select_product("B3"),   # juice 60, insufficient
                   lambda: vm.insert_money(50),
                   lambda: vm.select_product("B3"),   # now dispenses, change 10
                   lambda: vm.insert_money(100),
                   lambda: vm.cancel()]:              # refund 100
        print(action()["message"], "| state:", vm.state.value, "| balance:", vm.balance)
    print("\nState trace:")
    for i, t in enumerate(vm.trace, 1):
        print(f"{i:2}. {t['from']:22} --{t['event']:18}--> {t['to']:22} {t['note']}")
    print("\nStatus:", vm.status())


def cli():
    vm = VendingMachine()
    print("Vending Machine FSM (BCS503). Commands: insert <amt> | select <code> | cancel | restock <code> | status | trace | quit")
    print("Products:", ", ".join(f"{c} {p.name} Rs{p.price} (stock {p.stock})" for c, p in vm.products.items()))
    while True:
        try:
            cmd = input(f"[{vm.state.value} | Rs {vm.balance}] > ").strip().split()
        except (EOFError, KeyboardInterrupt):
            break
        if not cmd:
            continue
        op = cmd[0].lower()
        if op == "quit":
            break
        elif op == "insert" and len(cmd) == 2 and cmd[1].isdigit():
            print(vm.insert_money(int(cmd[1]))["message"])
        elif op == "select" and len(cmd) == 2:
            print(vm.select_product(cmd[1])["message"])
        elif op == "cancel":
            print(vm.cancel()["message"])
        elif op == "restock" and len(cmd) == 2:
            print(vm.restock(cmd[1])["message"])
        elif op == "status":
            print(vm.status())
        elif op == "trace":
            for t in vm.trace:
                print(t)
        else:
            print("Unknown command.")


if __name__ == "__main__":
    import sys
    if "--demo" in sys.argv:
        demo()
    else:
        cli()
