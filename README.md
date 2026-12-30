# Vending Machine Simulation Using Finite State Machine

**BCS503 Theory of Computation — Assignment 2, Topic 11**
**Team:** Ishaan Gupta (1BI24CS080) and Keshav Kumar Agrawal (1BI24CS100) · Dept. of CSE, Bangalore Institute of Technology

**Live demo (GitHub Pages):** https://keshav-kr-agrawal.github.io/toc/

An interactive vending machine modelled as a deterministic Finite State Machine (FSM). Insert coins/notes, select a product, and watch the machine move through explicit states — with stock checking, insufficient-balance handling, out-of-stock handling, dispensing, change return, and cancel/refund. Every transition is logged in a state trace.

## Problem Statement

A vending machine must never dispense a product without sufficient payment, never lose a customer's money when a product is out of stock, and always return correct change or a full refund on cancel. These rules depend on the *sequence* of past actions, which is exactly what a Finite State Machine models: the current state summarises everything relevant about the past, and each input event causes a defined transition.

## TOC Concepts Used

The machine is a deterministic finite automaton-style FSM:

**M = (Q, Σ, δ, q₀, F)**

| Symbol | Meaning |
|---|---|
| Q | {IDLE, ACCEPTING_MONEY, INSUFFICIENT_BALANCE, OUT_OF_STOCK, DISPENSING, RETURNING_CHANGE, REFUNDING} |
| Σ | {INSERT_MONEY, SELECT_PRODUCT, CANCEL, DISPENSE_COMPLETE, CHANGE_RETURNED, REFUND_COMPLETE, RESTOCK, RESET} |
| δ | Transition function (table below), with guards on stock and balance for SELECT_PRODUCT |
| q₀ | IDLE |
| F | {IDLE} — a completed transaction returns to the accepting/ready state |

This is the same idea as a DFA recognising a language: a *valid transaction* is a string of events that takes the machine from IDLE back to IDLE through DISPENSING, while invalid sequences (for example, dispensing without payment) have no transition and are rejected.

## State Diagram

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> ACCEPTING_MONEY: INSERT_MONEY
    IDLE --> INSUFFICIENT_BALANCE: SELECT_PRODUCT (no money)
    IDLE --> OUT_OF_STOCK: SELECT_PRODUCT (no stock)
    ACCEPTING_MONEY --> ACCEPTING_MONEY: INSERT_MONEY
    ACCEPTING_MONEY --> DISPENSING: SELECT_PRODUCT [balance >= price, stock > 0]
    ACCEPTING_MONEY --> INSUFFICIENT_BALANCE: SELECT_PRODUCT [balance < price]
    ACCEPTING_MONEY --> OUT_OF_STOCK: SELECT_PRODUCT [stock = 0]
    ACCEPTING_MONEY --> REFUNDING: CANCEL
    INSUFFICIENT_BALANCE --> ACCEPTING_MONEY: INSERT_MONEY
    INSUFFICIENT_BALANCE --> REFUNDING: CANCEL
    OUT_OF_STOCK --> DISPENSING: SELECT_PRODUCT [other product]
    OUT_OF_STOCK --> REFUNDING: CANCEL
    DISPENSING --> RETURNING_CHANGE: DISPENSE_COMPLETE
    RETURNING_CHANGE --> IDLE: CHANGE_RETURNED
    REFUNDING --> IDLE: REFUND_COMPLETE
    IDLE --> [*]
```

## Transition Table δ(state, event)

| Current State | Event | Guard | Next State |
|---|---|---|---|
| IDLE | INSERT_MONEY | valid denomination | ACCEPTING_MONEY |
| IDLE | SELECT_PRODUCT | balance < price | INSUFFICIENT_BALANCE |
| IDLE | SELECT_PRODUCT | stock = 0 | OUT_OF_STOCK |
| ACCEPTING_MONEY | INSERT_MONEY | valid denomination | ACCEPTING_MONEY |
| ACCEPTING_MONEY | SELECT_PRODUCT | balance ≥ price, stock > 0 | DISPENSING |
| ACCEPTING_MONEY | SELECT_PRODUCT | balance < price | INSUFFICIENT_BALANCE |
| ACCEPTING_MONEY | SELECT_PRODUCT | stock = 0 | OUT_OF_STOCK |
| ACCEPTING_MONEY | CANCEL | — | REFUNDING |
| INSUFFICIENT_BALANCE | INSERT_MONEY | — | ACCEPTING_MONEY |
| INSUFFICIENT_BALANCE | CANCEL | — | REFUNDING |
| OUT_OF_STOCK | SELECT_PRODUCT | other product valid | DISPENSING / INSUFFICIENT_BALANCE |
| OUT_OF_STOCK | CANCEL | — | REFUNDING |
| DISPENSING | DISPENSE_COMPLETE | — | RETURNING_CHANGE |
| RETURNING_CHANGE | CHANGE_RETURNED | — | IDLE |
| REFUNDING | REFUND_COMPLETE | — | IDLE |

## Products

| Code | Product | Price (₹) | Initial Stock |
|---|---|---|---|
| A1 | Water Bottle | 20 | 5 |
| A2 | Potato Chips | 30 | 4 |
| A3 | Chocolate Bar | 40 | 3 |
| B1 | Cold Drink | 50 | 4 |
| B2 | Biscuits | 25 | 6 |
| B3 | Fruit Juice | 60 | 2 |

Accepted denominations: ₹5, ₹10, ₹20, ₹50, ₹100, ₹200, ₹500. Change is returned greedily in the largest denominations first.

## Features

- Realistic vending machine UI: glass front with product shelves, coin slot animation, keypad (A/B + 1–3), LCD state/balance display, dispense tray with product-drop animation, change tray with coins/notes
- Stepwise animated transitions: DISPENSING → RETURNING_CHANGE → IDLE are shown live, not skipped
- Interactive FSM state diagram highlighting the current state, transition table highlighting the current state's rows
- Live state trace log of every δ transition
- Analytics: revenue, items sold, transactions, refunds, per-product stock bars
- Admin mode: restock all products, reset machine
- Keyboard support: `1`–`7` insert money, `A`/`B` then `1`–`3` select product, `Esc` cancel/refund
- Built-in test panel: 10 scenario tests run in the browser; 16 Python unit tests for the same FSM
- Fully responsive, single file, no build step, works offline and on GitHub Pages

## How to Run

### Web application (no build step)

Live: https://keshav-kr-agrawal.github.io/toc/

Or open `index.html` in any browser. Insert money, click a product (or use the keypad/keyboard), and observe the state, balance, dispense slot, state trace log, transition table, and built-in test cases panel.

### Python CLI

```bash
python3 vending_machine.py            # interactive CLI
python3 vending_machine.py --demo     # scripted demonstration with state trace
python3 -m unittest test_vending_machine -v   # run tests
```

CLI commands: `insert <amount>`, `select <code>`, `cancel`, `restock <code>`, `status`, `trace`, `quit`.

## Test Cases

| # | Test Case | Expected Result | Status |
|---|---|---|---|
| 1 | Insert ₹50 | ACCEPTING_MONEY, balance ₹50 | PASS |
| 2 | Exact payment ₹20 → Water Bottle (A1) | Dispensed, change ₹0, back to IDLE | PASS |
| 3 | Overpay ₹100 → Chocolate Bar (A3, ₹40) | Change ₹60 (₹50 + ₹10) | PASS |
| 4 | Insufficient ₹20 → Fruit Juice (B3, ₹60) | INSUFFICIENT_BALANCE, money kept | PASS |
| 5 | Top up +₹50 after insufficient, select Juice | Dispensed, change ₹10 | PASS |
| 6 | Select out-of-stock product | OUT_OF_STOCK, balance not lost | PASS |
| 7 | Cancel after inserting ₹70 | Full refund ₹70, IDLE | PASS |
| 8 | Insert invalid denomination ₹7 | Rejected, balance ₹0 | PASS |
| 9 | Stock after purchase | Decreases by 1 | PASS |
| 10 | Full purchase state trace | IDLE → ACCEPTING_MONEY → DISPENSING → RETURNING_CHANGE → IDLE | PASS |

Python suite: **16 unit tests, all passing** (`test_vending_machine.py`). Web app includes the same 10 scenario tests in its Test Cases panel.

## Project Structure

```
bcs503-toc-vending-machine-fsm/
├── index.html                  # Interactive web vending machine (HTML/CSS/JS)
├── vending_machine.py          # Python FSM implementation + CLI + demo
├── test_vending_machine.py     # 16 unit tests
├── README.md
├── docs/
│   └── BCS503_TOC_Assignment_2__2026-27.docx   # Assignment guidelines
├── report/
│   ├── BCS503_Vending_Machine_FSM_Report.pdf   # Project report (A4)
│   └── BCS503_Vending_Machine_FSM_Report.docx  # Editable report source
└── screenshots/
    ├── web-app-demo.png
    ├── fsm-diagram.png
    └── python-cli-demo.png
```

## Viva Questions and Answers

**Q1. Why is a vending machine a Finite State Machine?**
Its behaviour depends on a finite set of situations (waiting, holding money, dispensing, refunding) and each input (coin, selection, cancel) moves it between these situations in a defined way. No unlimited memory is needed — the current state plus balance and stock decide the next action.

**Q2. What are Q, Σ, δ, q₀ and F in your project?**
Q is the seven states, Σ is the eight events, δ is the transition table with guards, q₀ is IDLE, and F is {IDLE} because a successful transaction ends back at the ready state.

**Q3. Is your FSM deterministic?**
Yes. For a given state and event, the guards (stock > 0, balance ≥ price) are mutually exclusive, so exactly one next state is possible — like a DFA, unlike an NFA which could take several paths.

**Q4. How does the machine prevent dispensing without payment?**
There is no transition into DISPENSING unless the guard balance ≥ price and stock > 0 holds. Selecting with less money goes to INSUFFICIENT_BALANCE instead, so the invalid sequence is simply not accepted, just as a DFA rejects strings outside its language.

**Q5. What happens to the customer's money on out-of-stock or cancel?**
The balance is preserved in OUT_OF_STOCK so another product can be chosen, and CANCEL moves to REFUNDING, returns the full balance, and ends in IDLE. Money is never lost in any transition.

**Q6. How is change calculated?**
Change = balance − price, returned greedily using the largest denominations first (₹500 down to ₹5), which gives the minimum number of coins/notes for these denominations.

**Q7. Difference between DFA and this FSM?**
A DFA only accepts or rejects strings; this FSM also produces output (dispensing, change, refund), making it a Mealy-style machine where output depends on state and input. The state-transition core is identical.

**Q8. What are the limitations and future enhancements?**
Balance and stock are counters outside the finite control (a pure DFA cannot count arbitrary amounts). Enhancements: UPI/card payment states, exact-change-only mode, maintenance mode, sales analytics, and a coin-inventory check before accepting large notes.

## References

1. Hopcroft, J. E., Motwani, R., Ullman, J. D. — *Introduction to Automata Theory, Languages, and Computation*, Pearson.
2. Sipser, M. — *Introduction to the Theory of Computation*, Cengage.
3. Aho, A. V., Lam, M. S., Sethi, R., Ullman, J. D. — *Compilers: Principles, Techniques, and Tools*, Pearson (finite automata in lexical analysis and controllers).
4. BCS503 Assignment 2 guidelines, Dept. of CSE, BIT, 2026–2027.
