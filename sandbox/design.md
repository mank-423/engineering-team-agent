# Detailed Design: Trading Simulation Account Management System

## 1) Goal

Build a simple account management system for a trading simulation platform that supports:

- Account creation
- Deposits and withdrawals
- Recording share buys and sells with quantity
- Portfolio valuation using `get_share_price(symbol)`
- Profit/loss reporting from initial deposit
- Holdings reporting at any point in time
- Transaction history listing
- Validation to prevent:
  - negative cash balance on withdrawal
  - buying shares beyond available cash
  - selling shares that are not owned

The system will be implemented in a single-directory UV Python project with Gradio installed.

---

## 2) Proposed File Structure

All files live in the same directory.

- `models.py`
- `portfolio_service.py`
- `price_provider.py`
- `app.py`
- `test_portfolio_service.py`

---

## 3) Domain Model

### 3.1 Core Concepts

- **Account**: Represents one simulated trading account.
- **Cash balance**: Available uninvested funds.
- **Holdings**: Quantity of shares held per symbol.
- **Transactions**: Audit trail of all financial and trading activity.
- **Portfolio value**: Cash + market value of holdings.
- **Profit/Loss**: Portfolio value - initial deposited capital.

---

## 4) Backend Module Design

## File: `models.py`

### Purpose
Define immutable/simple data structures for account state and transaction records.

### Classes

#### `TransactionType`
Enum-like constant set for transaction categories.

Suggested values:
- `"deposit"`
- `"withdrawal"`
- `"buy"`
- `"sell"`

#### `TransactionRecord`
Represents one action against an account.

**Fields**
- `transaction_id: int`
- `account_id: str`
- `transaction_type: str`
- `symbol: str | None`
- `quantity: int | None`
- `unit_price: float | None`
- `cash_delta: float`
- `timestamp: str`
- `notes: str | None`

#### `Account`
Represents an individual account and its state.

**Fields**
- `account_id: str`
- `owner_name: str`
- `initial_deposit: float`
- `cash_balance: float`
- `holdings: dict[str, int]`
- `transactions: list[TransactionRecord]`

---

## File: `price_provider.py`

### Purpose
Provide the share price lookup interface and a test implementation.

### Functions

#### `get_share_price(symbol: str) -> float`
Returns the current price for a share symbol.

#### `get_test_share_price(symbol: str) -> float`
Test implementation with fixed prices.

**Expected fixed prices**
- `AAPL`
- `TSLA`
- `GOOGL`

If the symbol is unknown, the function should raise a `ValueError`.

---

## File: `portfolio_service.py`

### Purpose
Encapsulate all business logic for account management, transaction validation, holdings, valuation, and P/L calculation.

### Exceptions

#### `AccountNotFoundError(Exception)`
Raised when an account ID is unknown.

#### `InsufficientFundsError(Exception)`
Raised when a deposit/withdrawal/buy would violate available cash rules.

#### `InsufficientHoldingsError(Exception)`
Raised when attempting to sell shares not owned in sufficient quantity.

#### `InvalidTransactionError(Exception)`
Raised for invalid inputs such as non-positive deposit amount or invalid quantity.

---

### Class: `PortfolioService`

This is the main backend service.

#### Constructor
`PortfolioService(price_fn: callable)`

- `price_fn` is a callable compatible with `get_share_price(symbol)`.

---

### Public Methods

#### `create_account(owner_name: str, initial_deposit: float) -> str`
Creates a new account and returns the new `account_id`.

Rules:
- `initial_deposit` must be positive.
- New account starts with:
  - `cash_balance = initial_deposit`
  - empty holdings
  - empty transaction list
  - `initial_deposit` stored for profit/loss calculations

#### `deposit(account_id: str, amount: float) -> TransactionRecord`
Adds cash to the account.

Rules:
- `amount > 0`
- cash balance increases by amount

#### `withdraw(account_id: str, amount: float) -> TransactionRecord`
Withdraws cash from the account.

Rules:
- `amount > 0`
- must not leave `cash_balance < 0`

#### `buy_shares(account_id: str, symbol: str, quantity: int) -> TransactionRecord`
Buys shares and decreases cash balance.

Rules:
- `quantity > 0`
- symbol must resolve to a valid price
- total cost = `quantity * current_share_price`
- must not exceed available cash
- holdings for `symbol` increase by `quantity`

#### `sell_shares(account_id: str, symbol: str, quantity: int) -> TransactionRecord`
Sells shares and increases cash balance.

Rules:
- `quantity > 0`
- account must already hold at least `quantity` shares of `symbol`
- holdings for `symbol` decrease by `quantity`
- if holdings reach zero, symbol may be removed from holdings

#### `get_holdings(account_id: str) -> dict[str, int]`
Returns current holdings by symbol.

#### `get_transaction_history(account_id: str) -> list[TransactionRecord]`
Returns the account transaction history in chronological order.

#### `get_portfolio_value(account_id: str) -> float`
Returns:
- `cash_balance + sum(holding_qty * current_share_price(symbol))`

#### `get_profit_loss(account_id: str) -> float`
Returns:
- `get_portfolio_value(account_id) - initial_deposit`

#### `get_account_summary(account_id: str) -> dict`
Returns a structured summary for UI rendering.

Suggested keys:
- `account_id`
- `owner_name`
- `cash_balance`
- `initial_deposit`
- `portfolio_value`
- `profit_loss`
- `holdings`
- `transaction_count`

#### `list_accounts() -> list[dict]`
Returns all accounts with lightweight summary fields for UI selection.

---

### Internal Helper Methods

These should remain backend-private, but are part of the design.

#### `_get_account(account_id: str) -> Account`
Fetches an account or raises `AccountNotFoundError`.

#### `_next_account_id() -> str`
Generates a unique account identifier.

#### `_record_transaction(...) -> TransactionRecord`
Creates and appends a transaction record.

Suggested signature:
`_record_transaction(account: Account, transaction_type: str, symbol: str | None, quantity: int | None, unit_price: float | None, cash_delta: float, notes: str | None = None) -> TransactionRecord`

#### `_validate_quantity(quantity: int) -> None`
Raises `InvalidTransactionError` if quantity is invalid.

#### `_validate_amount(amount: float) -> None`
Raises `InvalidTransactionError` if amount is invalid.

#### `_calculate_market_value(holdings: dict[str, int]) -> float`
Sums current market value across all holdings.

---

## 5) Business Rules

### 5.1 Account Creation
- An account must be created before any other operation.
- The initial deposit is the baseline for profit/loss.
- Initial deposit should be recorded as the first cash funding amount, but it does not need to be a transaction if the design treats it as account bootstrap. If included in history, mark it clearly as `"deposit"` with note `"initial deposit"`.

### 5.2 Withdrawals
- Withdrawals must not produce negative cash balance.
- No margin or overdraft behavior.

### 5.3 Buying Shares
- Buying consumes cash at current market price.
- Must validate against current cash balance before mutating state.
- Quantity must be a positive integer.

### 5.4 Selling Shares
- Selling requires ownership of sufficient quantity.
- Sale proceeds are based on current market price.
- Quantity must be a positive integer.

### 5.5 Portfolio Value
- Use live `get_share_price(symbol)` for all valuation.
- Cash + market value of all held shares.

### 5.6 Profit/Loss
- Based on current portfolio value minus initial deposit.
- This is not realized/unrealized separated; it is a single total P/L number.

### 5.7 Transaction History
- Must preserve chronological order.
- Every deposit, withdrawal, buy, and sell should be recorded.

---

## 6) Frontend Design

## File: `app.py`

### Purpose
Provide a Gradio 6 UI for interacting with the backend service.

### Gradio 6 API Guidance for Frontend Engineer

Important Gradio 6 changes and usage notes:

1. **App-level config moved to `launch()`**
   - In Gradio 6, theme and CSS should be passed to `demo.launch(...)`, not to `gr.Blocks(...)`.
   - Correct:
     - `with gr.Blocks() as demo: ...`
     - `demo.launch(theme=gr.themes.Soft(), css="...")`
   - Avoid older pattern:
     - `gr.Blocks(theme=..., css=...)`

2. **Use standard event wiring**
   - `.click(fn, inputs=..., outputs=...)`
   - `.submit(...)` for text inputs if desired
   - `gr.on(triggers=[...], fn=..., inputs=..., outputs=...)` is supported for multi-trigger behavior

3. **Return values**
   - Return plain values for component outputs.
   - Return component objects only when changing component configuration, not just value.

4. **Data table component**
   - Use `gr.Dataframe(...)` as the component name in current examples/docs.
   - It can display lists of rows or tabular summaries.

5. **Layout**
   - Use `with gr.Blocks():`, `with gr.Row():`, `with gr.Column():`, and `with gr.Tab("..."):`.

6. **Launch**
   - Use `demo.launch()` or `demo.launch(theme=..., css=...)`.
   - Do not rely on constructor-level theme/css in Gradio 6.

---

### UI Sections

#### Tab 1: Account Management
Create account, select account, show summary.

Components:
- `owner_name_input: gr.Textbox`
- `initial_deposit_input: gr.Number`
- `create_account_button: gr.Button`
- `account_selector: gr.Dropdown`
- `account_summary_output: gr.JSON` or `gr.Markdown`

#### Tab 2: Cash Transactions
Deposit and withdraw funds.

Components:
- `deposit_amount_input: gr.Number`
- `withdraw_amount_input: gr.Number`
- `deposit_button: gr.Button`
- `withdraw_button: gr.Button`
- `cash_action_status: gr.Textbox` or `gr.Markdown`

#### Tab 3: Trade Shares
Buy and sell shares.

Components:
- `symbol_input: gr.Textbox`
- `quantity_input: gr.Number`
- `buy_button: gr.Button`
- `sell_button: gr.Button`
- `trade_status: gr.Textbox`

#### Tab 4: Holdings and Performance
Display holdings, portfolio value, and profit/loss.

Components:
- `holdings_output: gr.Dataframe` or `gr.JSON`
- `portfolio_value_output: gr.Number`
- `profit_loss_output: gr.Number`

#### Tab 5: Transaction History
Show account transactions over time.

Components:
- `transactions_output: gr.Dataframe`

---

### Frontend Functions

#### `refresh_account_selector() -> tuple[list[str], str | None]`
Returns updated dropdown choices and current selected account if still valid.

#### `create_account_ui(owner_name: str, initial_deposit: float) -> tuple[str, list[str], dict]`
Creates account and returns:
- status text
- updated dropdown choices
- refreshed summary payload

#### `deposit_ui(account_id: str, amount: float) -> str`
Performs a deposit and returns status text.

#### `withdraw_ui(account_id: str, amount: float) -> str`
Performs a withdrawal and returns status text.

#### `buy_ui(account_id: str, symbol: str, quantity: float) -> str`
Performs a buy and returns status text.

#### `sell_ui(account_id: str, symbol: str, quantity: float) -> str`
Performs a sell and returns status text.

#### `load_account_summary(account_id: str) -> dict | str`
Returns summary data for display.

#### `load_holdings(account_id: str) -> list[list]`
Returns tabular holdings data for display.

#### `load_transactions(account_id: str) -> list[list]`
Returns tabular transaction data for display.

#### `load_performance(account_id: str) -> tuple[float, float]`
Returns portfolio value and profit/loss.

---

### UI Wiring Plan

Use one shared backend service instance in `app.py`, initialized with the test price function:
- `service = PortfolioService(price_fn=get_test_share_price)`

Recommended event flow:
- Create account button updates:
  - account dropdown choices
  - summary panel
- Deposit / withdraw / buy / sell buttons update:
  - status output
  - account summary
  - holdings
  - portfolio value
  - profit/loss
  - transaction history

Suggested use of chained events:
- After each transaction, call helper refresh functions or use a single function returning all needed outputs.

---

## 7) Expected Backend Output Shapes

### 7.1 Account Summary Dictionary
Suggested format:
```text
{
  "account_id": "...",
  "owner_name": "...",
  "cash_balance": 0.0,
  "initial_deposit": 0.0,
  "portfolio_value": 0.0,
  "profit_loss": 0.0,
  "holdings": {"AAPL": 10},
  "transaction_count": 3
}
```

### 7.2 Holdings Table
Suggested row schema:
- `symbol`
- `quantity`
- `current_price`
- `market_value`

### 7.3 Transactions Table
Suggested row schema:
- `timestamp`
- `transaction_type`
- `symbol`
- `quantity`
- `unit_price`
- `cash_delta`
- `notes`

---

## 8) Test Design

## File: `test_portfolio_service.py`

### Purpose
Unit tests for backend behavior only.

### Test Coverage Areas

#### Account lifecycle
- create account with valid initial deposit
- reject zero/negative initial deposit

#### Cash operations
- deposit success
- withdraw success
- withdraw rejected when exceeding balance
- reject zero/negative deposit or withdrawal

#### Trading operations
- buy shares success
- reject buy when cash insufficient
- sell shares success
- reject sell when holdings insufficient
- reject zero/negative quantity
- reject unknown symbol

#### Portfolio calculations
- holdings reflect buy/sell activity
- portfolio value includes cash + market value
- profit/loss is based on initial deposit

#### Transaction history
- all successful actions recorded
- ordering preserved

#### Price provider integration
- fixed test prices return expected values

---

## 9) Engineer Assignments

## backend_engineer

### Responsibilities
Implement all backend business logic and domain models.

### Deliverables
- `models.py`
- `price_provider.py`
- `portfolio_service.py`

### Required functions/classes to implement
- `TransactionType`
- `TransactionRecord`
- `Account`
- `get_share_price(symbol: str) -> float`
- `get_test_share_price(symbol: str) -> float`
- `PortfolioService`
- Exceptions:
  - `AccountNotFoundError`
  - `InsufficientFundsError`
  - `InsufficientHoldingsError`
  - `InvalidTransactionError`

### Notes
- Keep all files in the same directory.
- Do not introduce third-party dependencies.
- Use the injected price function for valuation so tests can use the fixed-price implementation.

---

## frontend_engineer

### Responsibilities
Implement the Gradio 6 app.

### Deliverables
- `app.py`

### Required work
- Build a multi-tab Gradio Blocks UI
- Wire all controls to the backend service
- Display account summary, holdings, transactions, portfolio value, and profit/loss
- Handle errors gracefully and show them in the UI
- Use Gradio 6 API patterns correctly:
  - `with gr.Blocks():`
  - `demo.launch(theme=..., css=...)` if styling is needed
  - `gr.Dataframe`, `gr.JSON`, `gr.Number`, `gr.Textbox`, `gr.Button`
  - `.click(...)`, `.submit(...)`, and optionally `gr.on(...)`

### Important Gradio 6 reminders
- Do not pass `theme` or `css` to `gr.Blocks(...)`
- Pass them to `launch()`
- Use current component names and event syntax from Gradio 6

---

## test_engineer

### Responsibilities
Write unit tests for backend functionality.

### Deliverables
- `test_portfolio_service.py`

### Required work
- Verify all validation rules
- Verify valuation and P/L math
- Verify transaction history and holdings
- Verify price lookup behavior
- Ensure tests are deterministic using the fixed test price function

### Notes
- Tests should instantiate `PortfolioService(price_fn=get_test_share_price)`
- No UI tests are required
- Focus on backend correctness and edge cases

---

## 10) Integration Expectations

### Backend ↔ Frontend
- Frontend should call backend service methods only.
- Backend should not depend on Gradio.
- A single service instance is sufficient for the app runtime.

### Backend ↔ Tests
- Tests should import backend modules directly.
- Tests should use the fixed price function to avoid nondeterminism.

---

## 11) Recommended Method Signatures Summary

### `price_provider.py`
- `get_share_price(symbol: str) -> float`
- `get_test_share_price(symbol: str) -> float`

### `portfolio_service.py`
- `class PortfolioService:`
  - `__init__(self, price_fn: callable)`
  - `create_account(self, owner_name: str, initial_deposit: float) -> str`
  - `deposit(self, account_id: str, amount: float) -> TransactionRecord`
  - `withdraw(self, account_id: str, amount: float) -> TransactionRecord`
  - `buy_shares(self, account_id: str, symbol: str, quantity: int) -> TransactionRecord`
  - `sell_shares(self, account_id: str, symbol: str, quantity: int) -> TransactionRecord`
  - `get_holdings(self, account_id: str) -> dict[str, int]`
  - `get_transaction_history(self, account_id: str) -> list[TransactionRecord]`
  - `get_portfolio_value(self, account_id: str) -> float`
  - `get_profit_loss(self, account_id: str) -> float`
  - `get_account_summary(self, account_id: str) -> dict`
  - `list_accounts(self) -> list[dict]`

### `app.py`
- `refresh_account_selector() -> tuple[list[str], str | None]`
- `create_account_ui(owner_name: str, initial_deposit: float) -> tuple[str, list[str], dict]`
- `deposit_ui(account_id: str, amount: float) -> str`
- `withdraw_ui(account_id: str, amount: float) -> str`
- `buy_ui(account_id: str, symbol: str, quantity: float) -> str`
- `sell_ui(account_id: str, symbol: str, quantity: float) -> str`
- `load_account_summary(account_id: str) -> dict | str`
- `load_holdings(account_id: str) -> list[list]`
- `load_transactions(account_id: str) -> list[list]`
- `load_performance(account_id: str) -> tuple[float, float]`

---

## 12) Success Criteria

The implementation is complete when:

- Users can create an account
- Users can deposit and withdraw cash
- Users can buy and sell shares with validation
- Holdings, portfolio value, and profit/loss are correctly reported
- Transaction history is available
- The Gradio 6 UI works end-to-end
- Unit tests pass using the fixed share prices for `AAPL`, `TSLA`, and `GOOGL`

