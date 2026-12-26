"""
Streamlit front-end for the Bank Management System.

Run with:
    pip install streamlit pandas psycopg2-binary
    streamlit run app.py

IMPORTANT: change BACKEND_MODULE below to the filename (without .py) of your
existing bank code - the file that contains Account, Audit and BankSystem.
"""

import html
import importlib

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Backend import  (edit this one line to match your file name)
# ---------------------------------------------------------------------------
BACKEND_MODULE = "main"

backend = importlib.import_module(BACKEND_MODULE)
BankSystem = backend.BankSystem
Account = backend.Account
Audit = backend.Audit

# ---------------------------------------------------------------------------
# Page setup + styling
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Ledger", page_icon="🏦", layout="centered")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    --ink: #0e1f2b;
    --teal: #0f3d3e;
    --teal-2: #14575a;
    --mint: #5eead4;
    --brass: #d9b36c;
    --line: rgba(128, 128, 128, 0.22);
    --soft: rgba(128, 128, 128, 0.07);
}

html, body, [class*="css"], .stApp {
    font-family: 'Manrope', system-ui, sans-serif;
}

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 760px; }

/* Brand */
.brand { display: flex; align-items: center; gap: .6rem; margin-bottom: .4rem; }
.brand .mark {
    width: 34px; height: 34px; border-radius: 10px;
    background: var(--teal); color: var(--mint);
    display: grid; place-items: center; font-weight: 800; font-size: 1.1rem;
}
.brand .name { font-weight: 800; font-size: 1.25rem; letter-spacing: -.01em; }
.tagline { opacity: .65; margin: 0 0 1.6rem 0; }

/* The one memorable element: the balance card */
.balance-card {
    background: var(--teal);
    color: #f3fbf9;
    border-radius: 22px;
    padding: 28px 30px 24px;
    margin: .4rem 0 1.4rem;
    border: 1px solid rgba(94, 234, 212, .18);
    box-shadow: 0 18px 40px -22px rgba(15, 61, 62, .9);
}
.balance-card .label { font-size: .9rem; opacity: .72; font-weight: 500; }
.balance-card .amount {
    font-size: 3rem; font-weight: 800; letter-spacing: -.03em;
    font-variant-numeric: tabular-nums; margin: .2rem 0 1.1rem;
}
.balance-card .amount span { color: var(--brass); margin-right: .15rem; }
.balance-card .meta {
    display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
    font-size: .88rem; opacity: .85; font-weight: 500;
    border-top: 1px solid rgba(243, 251, 249, .14); padding-top: .9rem;
}
.balance-card .meta b { font-weight: 700; letter-spacing: .04em; }

/* Stat tiles */
.tile {
    border: 1px solid var(--line); background: var(--soft);
    border-radius: 14px; padding: 14px 18px;
}
.tile .t-label { font-size: .82rem; opacity: .65; font-weight: 500; }
.tile .t-value { font-size: 1.35rem; font-weight: 700; font-variant-numeric: tabular-nums; }

/* Inputs + buttons */
.stTextInput input, .stNumberInput input { border-radius: 10px; }
div.stButton > button,
div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stDownloadButton"] > button {
    border-radius: 10px; font-weight: 700; padding: .55rem 1.3rem;
    border: 1px solid var(--teal); background: var(--teal); color: #f3fbf9;
    transition: background .15s ease, border-color .15s ease;
}
div.stButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stDownloadButton"] > button:hover {
    background: var(--teal-2); border-color: var(--teal-2); color: #fff;
}
div.stButton > button:focus-visible,
div[data-testid="stFormSubmitButton"] > button:focus-visible {
    outline: 2px solid var(--mint); outline-offset: 2px;
}

/* Tabs */
button[data-baseweb="tab"] { font-weight: 600; }
div[data-testid="stForm"] { border-radius: 16px; border: 1px solid var(--line); padding: 1.3rem; }
div[data-testid="stExpander"] { border-radius: 14px; }
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
@st.cache_resource
def get_bank() -> BankSystem:
    """Create the BankSystem once (it initialises the tables on construction)."""
    return BankSystem()


def inr(value) -> str:
    return f"₹{float(value):,.2f}"


def flash(message: str, icon: str = "✅") -> None:
    st.session_state["_flash"] = (message, icon)


def show_flash() -> None:
    item = st.session_state.pop("_flash", None)
    if item:
        st.toast(item[0], icon=item[1])


def logout() -> None:
    for key in ("acc_no", "pin", "new_acc_no"):
        st.session_state.pop(key, None)


def valid_pin(pin: str) -> bool:
    return len(pin) == 4 and pin.isdigit()


def refresh_account():
    """Reload the logged-in account straight from the DB (no audit entry)."""
    account = Account.load_from_db(st.session_state.acc_no, st.session_state.pin)
    if not account:
        logout()
        flash("Your session expired. Sign in again.", "⚠️")
        st.rerun()
    return account


def brand() -> None:
    st.markdown(
        '<div class="brand"><div class="mark">L</div><div class="name">Ledger</div></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Signed-out view
# ---------------------------------------------------------------------------
def auth_view(bank: BankSystem) -> None:
    brand()
    st.markdown('<p class="tagline">Simple banking. Your money, your PIN.</p>', unsafe_allow_html=True)

    sign_in, open_account = st.tabs(["Sign in", "Open an account"])

    with sign_in:
        with st.form("login_form"):
            acc_no = st.text_input("Account number", placeholder="10-character account number")
            pin = st.text_input("PIN", type="password", max_chars=4, placeholder="4 digits")
            submitted = st.form_submit_button("Sign in", use_container_width=True)

        if submitted:
            acc_no = acc_no.strip().upper()
            if not acc_no:
                st.error("Enter your account number.")
            elif not valid_pin(pin):
                st.error("Your PIN is exactly 4 digits.")
            else:
                account = bank.read_account(acc_no, pin)
                if account:
                    st.session_state.acc_no = account.get_account_number()
                    st.session_state.pin = pin
                    flash(f"Welcome back, {account.get_name()}.", "👋")
                    st.rerun()
                else:
                    st.error("Account number or PIN is incorrect.")

    with open_account:
        with st.form("create_form"):
            name = st.text_input("Full name", placeholder="As you want it on the account")
            c1, c2 = st.columns(2)
            pin = c1.text_input("Choose a PIN", type="password", max_chars=4, placeholder="4 digits")
            confirm = c2.text_input("Confirm PIN", type="password", max_chars=4, placeholder="4 digits")
            created = st.form_submit_button("Open account", use_container_width=True)

        if created:
            st.session_state.pop("new_acc_no", None)
            if not name.strip():
                st.error("Enter your name.")
            elif not valid_pin(pin):
                st.error("Your PIN must be exactly 4 digits.")
            elif pin != confirm:
                st.error("The PINs don't match.")
            else:
                account = bank.create_account(name.strip(), pin)
                if account:
                    st.session_state.new_acc_no = account.get_account_number()
                else:
                    st.error("Couldn't open the account. Check the database connection and try again.")

        if st.session_state.get("new_acc_no"):
            st.success("Account opened. Save this account number - you need it to sign in.")
            st.code(st.session_state.new_acc_no, language=None)
            st.caption("We can't recover a lost account number or PIN.")


# ---------------------------------------------------------------------------
# Signed-in view
# ---------------------------------------------------------------------------
def build_history_df(logs: list, money_only: bool) -> pd.DataFrame:
    rows = []
    for log in logs:
        action = log["action"].rstrip("!")
        is_money = log["action"] in ("Amount Deposited!", "Amount Withdrawn!")
        if money_only and not is_money:
            continue
        rows.append(
            {
                "Date": log["timestamp"].strftime("%d %b %Y, %H:%M") if log["timestamp"] else "",
                "Activity": action,
                "Amount (₹)": float(log["amount"] or 0),
            }
        )
    return pd.DataFrame(rows, columns=["Date", "Activity", "Amount (₹)"])


def tile(label: str, value: str) -> str:
    return f'<div class="tile"><div class="t-label">{label}</div><div class="t-value">{value}</div></div>'


def dashboard(bank: BankSystem) -> None:
    account = refresh_account()
    acc_no = account.get_account_number()
    pin = st.session_state.pin
    logs = Audit.get_single_audit_logs(acc_no) or []

    # Header
    left, right = st.columns([4, 1])
    with left:
        brand()
    with right:
        if st.button("Sign out", use_container_width=True):
            logout()
            flash("You're signed out.", "🔒")
            st.rerun()

    # Balance card
    st.markdown(
        f"""
<div class="balance-card">
    <div class="label">Available balance</div>
    <div class="amount"><span>₹</span>{account.get_balance():,.2f}</div>
    <div class="meta">
        <div>{html.escape(account.get_name())}</div>
        <div>Account <b>{html.escape(acc_no)}</b></div>
    </div>
</div>
""",
        unsafe_allow_html=True,
    )

    overview, deposit, withdraw, history, settings = st.tabs(
        ["Overview", "Deposit", "Withdraw", "History", "Settings"]
    )

    # ---- Overview ---------------------------------------------------------
    with overview:
        deposited = sum(float(l["amount"] or 0) for l in logs if l["action"] == "Amount Deposited!")
        withdrawn = sum(float(l["amount"] or 0) for l in logs if l["action"] == "Amount Withdrawn!")
        moves = sum(1 for l in logs if l["action"] in ("Amount Deposited!", "Amount Withdrawn!"))

        c1, c2, c3 = st.columns(3)
        c1.markdown(tile("Total deposited", inr(deposited)), unsafe_allow_html=True)
        c2.markdown(tile("Total withdrawn", inr(withdrawn)), unsafe_allow_html=True)
        c3.markdown(tile("Transactions", str(moves)), unsafe_allow_html=True)

        st.markdown("&nbsp;", unsafe_allow_html=True)
        st.markdown("**Recent activity**")
        recent = build_history_df(logs, money_only=True).head(5)
        if recent.empty:
            st.info("No transactions yet. Make a deposit to get started.")
        else:
            st.dataframe(
                recent,
                hide_index=True,
                use_container_width=True,
                column_config={"Amount (₹)": st.column_config.NumberColumn(format="₹%.2f")},
            )

    # ---- Deposit ----------------------------------------------------------
    with deposit:
        with st.form("deposit_form", clear_on_submit=True):
            amount = st.number_input(
                "Amount to deposit (₹)", min_value=0.01, max_value=10_000_000.0,
                value=100.0, step=100.0, format="%.2f",
            )
            go = st.form_submit_button("Deposit", use_container_width=True)
        if go:
            if bank.deposite(acc_no, pin, amount):
                flash(f"{inr(amount)} deposited.")
                st.rerun()
            else:
                st.error("The deposit failed. Try again.")

    # ---- Withdraw ---------------------------------------------------------
    with withdraw:
        with st.form("withdraw_form", clear_on_submit=True):
            amount = st.number_input(
                "Amount to withdraw (₹)", min_value=0.01, max_value=10_000_000.0,
                value=100.0, step=100.0, format="%.2f",
            )
            go = st.form_submit_button("Withdraw", use_container_width=True)
        if go:
            if amount > account.get_balance():
                st.error(f"You only have {inr(account.get_balance())} available.")
            elif bank.withdrawn(acc_no, pin, amount):
                flash(f"{inr(amount)} withdrawn.")
                st.rerun()
            else:
                st.error("The withdrawal failed. Try again.")

    # ---- History ----------------------------------------------------------
    with history:
        money_only = st.toggle("Show deposits and withdrawals only", value=True)
        df = build_history_df(logs, money_only)
        if df.empty:
            st.info("Nothing to show yet.")
        else:
            st.dataframe(
                df,
                hide_index=True,
                use_container_width=True,
                column_config={"Amount (₹)": st.column_config.NumberColumn(format="₹%.2f")},
            )
            st.download_button(
                "Download CSV",
                df.to_csv(index=False).encode("utf-8"),
                file_name=f"statement_{acc_no}.csv",
                mime="text/csv",
            )

    # ---- Settings ---------------------------------------------------------
    with settings:
        st.markdown("**Account name**")
        with st.form("name_form"):
            new_name = st.text_input("Name on the account", value=account.get_name())
            save_name = st.form_submit_button("Save name")
        if save_name:
            new_name = new_name.strip()
            if not new_name:
                st.error("The name can't be empty.")
            elif new_name == account.get_name():
                st.info("That's already your name.")
            else:
                account.set_name(new_name)
                if bank.update_account(account):
                    Audit.log_action(acc_no, new_name, "Detail Updated!", account.get_balance())
                    flash("Name updated.")
                    st.rerun()
                else:
                    st.error("Couldn't update the name.")

        st.markdown("**Change PIN**")
        with st.form("pin_form", clear_on_submit=True):
            current = st.text_input("Current PIN", type="password", max_chars=4)
            c1, c2 = st.columns(2)
            new_pin = c1.text_input("New PIN", type="password", max_chars=4)
            confirm = c2.text_input("Confirm new PIN", type="password", max_chars=4)
            save_pin = st.form_submit_button("Update PIN")
        if save_pin:
            if current != pin:
                st.error("Your current PIN is incorrect.")
            elif not valid_pin(new_pin):
                st.error("Your new PIN must be exactly 4 digits.")
            elif new_pin != confirm:
                st.error("The new PINs don't match.")
            elif new_pin == current:
                st.error("Choose a PIN different from your current one.")
            else:
                account.set_pin_hash(new_pin)
                if bank.update_account(account):
                    Audit.log_action(acc_no, account.get_name(), "PIN Updated!", account.get_balance())
                    logout()
                    flash("PIN updated. Sign in with your new PIN.", "🔑")
                    st.rerun()
                else:
                    st.error("Couldn't update the PIN.")

        with st.expander("Close account"):
            st.warning("This permanently deletes your account and its full transaction history.")
            sure = st.checkbox("I understand this can't be undone")
            confirm_pin = st.text_input("Enter your PIN to confirm", type="password", max_chars=4, key="close_pin")
            if st.button("Close my account", disabled=not sure):
                if confirm_pin != pin:
                    st.error("Your PIN is incorrect.")
                elif bank.delete_account(acc_no, pin):
                    logout()
                    flash("Your account has been closed.", "👋")
                    st.rerun()
                else:
                    st.error("Couldn't close the account.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> None:
    bank = get_bank()
    show_flash()
    if st.session_state.get("acc_no"):
        dashboard(bank)
    else:
        auth_view(bank)


main()