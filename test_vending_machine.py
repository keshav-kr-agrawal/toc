import unittest
from vending_machine import VendingMachine, State, make_change


class TestVendingMachineFSM(unittest.TestCase):
    def setUp(self):
        self.vm = VendingMachine()

    def test_start_state_idle(self):
        self.assertEqual(self.vm.state, State.IDLE)
        self.assertEqual(self.vm.balance, 0)

    def test_insert_money_moves_to_accepting(self):
        r = self.vm.insert_money(50)
        self.assertTrue(r["ok"])
        self.assertEqual(self.vm.state, State.ACCEPTING_MONEY)
        self.assertEqual(self.vm.balance, 50)

    def test_invalid_denomination_rejected(self):
        r = self.vm.insert_money(7)
        self.assertFalse(r["ok"])
        self.assertEqual(self.vm.balance, 0)
        self.assertEqual(self.vm.state, State.IDLE)

    def test_exact_payment_dispenses_no_change(self):
        self.vm.insert_money(20)
        r = self.vm.select_product("A1")  # water 20
        self.assertTrue(r["ok"])
        self.assertEqual(r["change_amount"], 0)
        self.assertEqual(self.vm.state, State.IDLE)
        self.assertEqual(self.vm.products["A1"].stock, 4)

    def test_overpayment_returns_change(self):
        self.vm.insert_money(100)
        r = self.vm.select_product("A3")  # chocolate 40
        self.assertTrue(r["ok"])
        self.assertEqual(r["change_amount"], 60)
        self.assertEqual(r["change"], {50: 1, 10: 1})
        self.assertEqual(self.vm.balance, 0)

    def test_insufficient_balance_then_topup(self):
        self.vm.insert_money(20)
        r = self.vm.select_product("B3")  # juice 60
        self.assertFalse(r["ok"])
        self.assertEqual(self.vm.state, State.INSUFFICIENT_BALANCE)
        self.vm.insert_money(50)
        r = self.vm.select_product("B3")
        self.assertTrue(r["ok"])
        self.assertEqual(r["change_amount"], 10)
        self.assertEqual(self.vm.state, State.IDLE)

    def test_select_without_money_is_insufficient(self):
        r = self.vm.select_product("A2")
        self.assertFalse(r["ok"])
        self.assertEqual(self.vm.state, State.INSUFFICIENT_BALANCE)

    def test_out_of_stock_then_choose_another(self):
        self.vm.products["B3"].stock = 0
        self.vm.insert_money(100)
        r = self.vm.select_product("B3")
        self.assertFalse(r["ok"])
        self.assertEqual(self.vm.state, State.OUT_OF_STOCK)
        self.assertEqual(self.vm.balance, 100)  # money not lost
        r = self.vm.select_product("A1")
        self.assertTrue(r["ok"])

    def test_cancel_refunds_full_balance(self):
        self.vm.insert_money(50)
        self.vm.insert_money(20)
        r = self.vm.cancel()
        self.assertTrue(r["ok"])
        self.assertEqual(r["refund"], 70)
        self.assertEqual(self.vm.balance, 0)
        self.assertEqual(self.vm.state, State.IDLE)

    def test_cancel_with_no_balance(self):
        r = self.vm.cancel()
        self.assertTrue(r["ok"])
        self.assertEqual(r["refund"], 0)

    def test_invalid_product_code(self):
        self.vm.insert_money(50)
        r = self.vm.select_product("Z9")
        self.assertFalse(r["ok"])
        self.assertEqual(self.vm.balance, 50)

    def test_restock(self):
        self.vm.products["A3"].stock = 0
        r = self.vm.restock("A3", 5)
        self.assertTrue(r["ok"])
        self.assertEqual(self.vm.products["A3"].stock, 5)

    def test_stock_decrements_and_sales_tracked(self):
        self.vm.insert_money(50)
        self.vm.select_product("B1")  # cold drink 50
        self.assertEqual(self.vm.items_sold, 1)
        self.assertEqual(self.vm.total_sales, 50)

    def test_trace_records_full_transaction(self):
        self.vm.insert_money(50)
        self.vm.select_product("A3")
        states = [(t["from"], t["to"]) for t in self.vm.trace]
        self.assertIn(("IDLE", "ACCEPTING_MONEY"), states)
        self.assertIn(("ACCEPTING_MONEY", "DISPENSING"), states)
        self.assertIn(("DISPENSING", "RETURNING_CHANGE"), states)
        self.assertIn(("RETURNING_CHANGE", "IDLE"), states)

    def test_make_change_greedy(self):
        self.assertEqual(make_change(0), {})
        self.assertEqual(make_change(85), {50: 1, 20: 1, 10: 1, 5: 1})
        self.assertEqual(make_change(500), {500: 1})

    def test_multiple_purchases(self):
        for code, amt in [("A1", 20), ("A2", 50), ("B2", 50)]:
            self.vm.insert_money(amt)
            self.assertTrue(self.vm.select_product(code)["ok"])
            self.assertEqual(self.vm.state, State.IDLE)
        self.assertEqual(self.vm.items_sold, 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
