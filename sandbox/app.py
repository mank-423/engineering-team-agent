from __future__ import annotations

import gradio as gr

from portfolio_service import (
    AccountNotFoundError,
    InsufficientFundsError,
    InsufficientHoldingsError,
    InvalidTransactionError,
    PortfolioService,
)
from price_provider import get_test_share_price

service = PortfolioService(price_fn=get_test_share_price)

CSS = """
:root {
  --brand-gold: #ecad0a;
  --brand-blue: #209dd7;
  --brand-purple: #753991;
  --bg-soft: rgba(255,255,255,0.06);
  --border-soft: rgba(128,128,128,0.22);
}

.gradio-container {
  max-width: 1200px !important;
}

#hero {
  padding: 1.1rem 1.25rem;
  border-radius: 18px;
  border: 1px solid var(--border-soft);
  background: linear-gradient(135deg, rgba(236,173,10,0.14), rgba(32,157,215,0.10), rgba(117,57,145,0.10));
}

#hero h1 { margin: 0; font-size: 2rem; }
#hero p { margin: 0.35rem 0 0; opacity: 0.84; }

.card {
  border: 1px solid var(--border-soft);
  border-radius: 16px;
  padding: 1rem;
  background: var(--bg-soft);
}

.small-muted { opacity: 0.72; font-size: 0.92rem; }
"""


def _account_choices():
    return [f"{a['account_id']} - {a['owner_name']}" for a in service.list_accounts()]


def _extract_account_id(selection):
    if not selection:
        return None
    return selection.split(" - ", 1)[0]


def _safe_call(fn, *args):
    try:
        return fn(*args)
    except (AccountNotFoundError, InsufficientFundsError, InsufficientHoldingsError, InvalidTransactionError, ValueError) as exc:
        return f"Error: {exc}"


def refresh_account_selector(current_selection=None):
    choices = _account_choices()
    if current_selection in choices:
        return gr.update(choices=choices, value=current_selection)
    return gr.update(choices=choices, value=choices[0] if choices else None)


def _account_summary_payload(account_id: str):
    if not account_id:
        return {}
    return service.get_account_summary(account_id)


def create_account_ui(owner_name: str, initial_deposit: float):
    account_id = service.create_account(owner_name, initial_deposit)
    choices = _account_choices()
    selection = f"{account_id} - {owner_name}"
    summary = service.get_account_summary(account_id)
    return (
        f"Created account {account_id} for {owner_name}.",
        gr.update(choices=choices, value=selection),
        summary,
        load_holdings(selection),
        *load_performance(selection),
        load_transactions(selection),
    )


def deposit_ui(account_id: str, amount: float):
    account_id = _extract_account_id(account_id)
    service.deposit(account_id, amount)
    selection = f"{account_id} - {service.get_account_summary(account_id)['owner_name']}"
    return (
        f"Deposited ${amount:,.2f}.",
        _account_summary_payload(account_id),
        load_holdings(selection),
        *load_performance(selection),
        load_transactions(selection),
    )


def withdraw_ui(account_id: str, amount: float):
    account_id = _extract_account_id(account_id)
    service.withdraw(account_id, amount)
    selection = f"{account_id} - {service.get_account_summary(account_id)['owner_name']}"
    return (
        f"Withdrew ${amount:,.2f}.",
        _account_summary_payload(account_id),
        load_holdings(selection),
        *load_performance(selection),
        load_transactions(selection),
    )


def buy_ui(account_id: str, symbol: str, quantity: float):
    account_id = _extract_account_id(account_id)
    service.buy_shares(account_id, symbol, int(quantity))
    selection = f"{account_id} - {service.get_account_summary(account_id)['owner_name']}"
    return (
        f"Bought {int(quantity)} shares of {symbol.upper()}.",
        _account_summary_payload(account_id),
        load_holdings(selection),
        *load_performance(selection),
        load_transactions(selection),
    )


def sell_ui(account_id: str, symbol: str, quantity: float):
    account_id = _extract_account_id(account_id)
    service.sell_shares(account_id, symbol, int(quantity))
    selection = f"{account_id} - {service.get_account_summary(account_id)['owner_name']}"
    return (
        f"Sold {int(quantity)} shares of {symbol.upper()}.",
        _account_summary_payload(account_id),
        load_holdings(selection),
        *load_performance(selection),
        load_transactions(selection),
    )


def load_account_summary(account_id: str):
    account_id = _extract_account_id(account_id)
    if not account_id:
        return {}
    return service.get_account_summary(account_id)


def load_holdings(account_id: str):
    account_id = _extract_account_id(account_id)
    if not account_id:
        return []
    rows = []
    for symbol, quantity in service.get_holdings(account_id).items():
        price = get_test_share_price(symbol)
        rows.append([symbol, quantity, price, quantity * price])
    return rows


def load_transactions(account_id: str):
    account_id = _extract_account_id(account_id)
    if not account_id:
        return []
    rows = []
    for tx in service.get_transaction_history(account_id):
        rows.append([
            tx.timestamp,
            tx.transaction_type,
            tx.symbol,
            tx.quantity,
            tx.unit_price,
            tx.cash_delta,
            tx.notes,
        ])
    return rows


def load_performance(account_id: str):
    account_id = _extract_account_id(account_id)
    if not account_id:
        return 0.0, 0.0
    return service.get_portfolio_value(account_id), service.get_profit_loss(account_id)


def _transaction_handler(fn, *args):
    try:
        return fn(*args)
    except (AccountNotFoundError, InsufficientFundsError, InsufficientHoldingsError, InvalidTransactionError, ValueError) as exc:
        return (
            f"Error: {exc}",
            gr.update(),
            [],
            0.0,
            0.0,
            [],
        )


def _account_select_update(selection):
    return (
        load_account_summary(selection),
        load_holdings(selection),
        *load_performance(selection),
        load_transactions(selection),
    )


with gr.Blocks() as demo:
    gr.Markdown(
        """
        <div id="hero">
          <h1>Trading Simulation Account Management</h1>
          <p>Create accounts, manage cash, trade shares, and review live portfolio performance.</p>
        </div>
        """,
    )

    with gr.Row():
        with gr.Column(scale=4):
            with gr.Group(elem_classes=["card"]):
                gr.Markdown("### Account Controls")
                owner_name_input = gr.Textbox(label="Owner Name", placeholder="Enter account owner name")
                initial_deposit_input = gr.Number(label="Initial Deposit", value=1000.0, precision=2)
                create_account_button = gr.Button("Create Account", variant="primary")
                account_selector = gr.Dropdown(label="Select Account", choices=[], value=None)
                status_output = gr.Textbox(label="Status", interactive=False)
                gr.Markdown("<div class='small-muted'>Create one account to begin, then use the tabs below to manage cash and trades.</div>")

        with gr.Column(scale=5):
            with gr.Group(elem_classes=["card"]):
                gr.Markdown("### Live Summary")
                account_summary_output = gr.JSON(label="Account Summary")
                portfolio_value_output = gr.Number(label="Portfolio Value", precision=2)
                profit_loss_output = gr.Number(label="Profit / Loss", precision=2)

    with gr.Tab("Cash Transactions"):
        with gr.Row():
            with gr.Column():
                deposit_amount_input = gr.Number(label="Deposit Amount", value=100.0, precision=2)
                deposit_button = gr.Button("Deposit", variant="primary")
            with gr.Column():
                withdraw_amount_input = gr.Number(label="Withdraw Amount", value=100.0, precision=2)
                withdraw_button = gr.Button("Withdraw", variant="stop")

    with gr.Tab("Trade Shares"):
        with gr.Row():
            with gr.Column():
                symbol_input = gr.Textbox(label="Symbol", placeholder="AAPL, TSLA, GOOGL")
            with gr.Column():
                quantity_input = gr.Number(label="Quantity", value=1, precision=0)
        with gr.Row():
            buy_button = gr.Button("Buy Shares", variant="primary")
            sell_button = gr.Button("Sell Shares", variant="stop")

    with gr.Tab("Holdings and Performance"):
        holdings_output = gr.Dataframe(
            headers=["symbol", "quantity", "current_price", "market_value"],
            interactive=False,
            row_count=5,
        )

    with gr.Tab("Transaction History"):
        transactions_output = gr.Dataframe(
            headers=["timestamp", "transaction_type", "symbol", "quantity", "unit_price", "cash_delta", "notes"],
            interactive=False,
            row_count=8,
        )

    create_account_button.click(
        create_account_ui,
        inputs=[owner_name_input, initial_deposit_input],
        outputs=[status_output, account_selector, account_summary_output, holdings_output, portfolio_value_output, profit_loss_output, transactions_output],
    )

    account_selector.change(
        _account_select_update,
        inputs=account_selector,
        outputs=[account_summary_output, holdings_output, portfolio_value_output, profit_loss_output, transactions_output],
    )

    deposit_button.click(
        lambda acc, amt: _safe_call(deposit_ui, acc, amt),
        inputs=[account_selector, deposit_amount_input],
        outputs=[status_output, account_summary_output, holdings_output, portfolio_value_output, profit_loss_output, transactions_output],
    )

    withdraw_button.click(
        lambda acc, amt: _safe_call(withdraw_ui, acc, amt),
        inputs=[account_selector, withdraw_amount_input],
        outputs=[status_output, account_summary_output, holdings_output, portfolio_value_output, profit_loss_output, transactions_output],
    )

    buy_button.click(
        lambda acc, sym, qty: _safe_call(buy_ui, acc, sym, qty),
        inputs=[account_selector, symbol_input, quantity_input],
        outputs=[status_output, account_summary_output, holdings_output, portfolio_value_output, profit_loss_output, transactions_output],
    )

    sell_button.click(
        lambda acc, sym, qty: _safe_call(sell_ui, acc, sym, qty),
        inputs=[account_selector, symbol_input, quantity_input],
        outputs=[status_output, account_summary_output, holdings_output, portfolio_value_output, profit_loss_output, transactions_output],
    )

if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft(primary_hue="amber", secondary_hue="blue", neutral_hue="slate"), css=CSS)
