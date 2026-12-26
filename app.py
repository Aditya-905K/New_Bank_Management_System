"""
Streamlit front-end for the Bank Management System.

Run with:
    pip install streamlit pandas psycopg2-binary
    streamlit run app.py

Set BACKEND_MODULE to the filename (without .py) of your bank code.
"""

import html
import importlib

import pandas as pd
import streamlit as st

BACKEND_MODULE = "main"

backend = importlib.import_module(BACKEND_MODULE)
BankSystem = backend.BankSystem
Account = backend.Account
Audit = backend.Audit

MONEY_ACTIONS = ("Amount Deposited!", "Amount Withdrawn!")
HIDDEN = "••••••"

st.set_page_config(page_title="Bank Management System", page_icon="🏦", layout="centered")


# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------
LIGHT = "--bg:#f5f8f8; --text:#0e1f2b; --field:#ffffff; --line:#cfdada;"
DARK = "--bg:#0e1719; --text:#e8f1f0; --field:#172629; --line:#2d4447;"

CSS = """
.stApp { background: var(--bg); color: var(--text); }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2.2rem; max-width: 880px; }

.stApp h1, .stApp h3, .stApp label, .stApp summary,
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stCaptionContainer"] { color: var(--text); }

.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"],
.stApp input, .stApp [data-testid="stNumberInput"] button,
.stApp [data-baseweb="input"] button,
.stApp pre, .stApp code, [data-testid="stToast"] {
    background: var(--field) !important; color: var(--text) !important;
    -webkit-text-fill-color: var(--text);
}
.stApp input::placeholder { -webkit-text-fill-color: var(--text); opacity: .5; }
.stApp [data-testid="stForm"], .stApp [data-testid="stExpander"] details {
    border: 1px solid var(--line); border-radius: 14px;
}
.stApp [data-testid="stExpander"] summary { background: transparent; }
.stApp table, .stApp th, .stApp td { color: var(--text) !important; border-color: var(--line) !important; }
[data-testid="stToast"] p { color: var(--text); }

.stApp button[kind^="secondary"], .stApp [data-testid="stFormSubmitButton"] button {
    background: #0f3d3e; border: 1px solid #2b7a78; color: #f3fbf9; border-radius: 10px;
}
.stApp button[kind^="secondary"]:hover, .stApp [data-testid="stFormSubmitButton"] button:hover {
    background: #14575a; color: #fff;
}
.stApp button p { color: inherit !important; }

.card {
    background: #0f3d3e; color: #f3fbf9; border-radius: 18px;
    padding: 20px 26px; margin: .6rem 0;
}
.card div { opacity: .75; font-size: .9rem; }
.card strong { display: block; font-size: 1.8rem; font-variant-numeric: tabular-nums; }
"""


def apply_theme(choice: str) -> None:
    if choice == "Light":
        variables = f":root {{ {LIGHT} color-scheme: light; }}"
    elif choice == "Dark":
        variables = f":root {{ {DARK} color-scheme: dark; }}"
    else:  # System: follow the device setting
        variables = (
            f":root {{ {LIGHT} color-scheme: light; }}"
            f"@media (prefers-color-scheme: dark) {{ :root {{ {DARK} color-scheme: dark; }} }}"
        )
    st.markdown(f"<style>{variables}{CSS}</style>", unsafe_allow_html=True)


def header() -> None:
    """Theme switcher on the top right, then the app title."""
    _, right = st.columns([3, 2])
    with right:
        choice = st.radio(
            "Theme", ["System", "Light", "Dark"], key="theme",
            horizontal=True, label_visibility="collapsed",
        )
    apply_theme(choice)
    st.title("🏦 Bank Management System")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
@st.cache_resource
def get_bank() -> BankSystem:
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
    for key in ("acc_no", "pin", "new_acc_no", "show_balance", "show_acc", "page"):
        st.session_state.pop(key, None)


def toggle(key: str) -> None:
    st.session_state[key] = not st.session_state.get(key, False)


def valid_pin(pin: str) -> bool:
    return len(pin) == 4 and pin.isdigit()


def refresh_account():
    account = Account.load_from_db(st.session_state.acc_no, st.session_state.pin)
    if not account:
        logout()
        flash("Your session expired. Sign in again.", "⚠️")
        st.rerun()
    return account


def build_history_df(logs: list, money_only: bool) -> pd.DataFrame:
    rows = []
    for log in logs:
        is_money = log["action"] in MONEY_ACTIONS
        if money_only and not is_money:
            continue
        rows.append({
            "Date": log["timestamp"].strftime("%d %b %Y, %H:%M") if log["timestamp"] else "",
            "Activity": log["action"].rstrip("!"),
            # Non-money logs store the balance, so keep it blank to avoid leaking it
            "Amount (₹)": float(log["amount"] or 0) if is_money else None,
        })
    return pd.DataFrame(rows, columns=["Date", "Activity", "Amount (₹)"])


def show_table(df: pd.DataFrame) -> None:
    view = df.copy()
    view["Amount (₹)"] = view["Amount (₹)"].map(lambda x: "" if pd.isna(x) else inr(x))
    view.index = range(1, len(view) + 1)
    st.table(view)


# ---------------------------------------------------------------------------
# Signed-out view
# ---------------------------------------------------------------------------
def auth_view(bank: BankSystem) -> None:
    choice = st.radio(
        "What would you like to do?", ["Sign in", "Open a new account"],
        key="auth_choice", horizontal=True,
    )

    if choice == "Sign in":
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
                    logout()
                    st.session_state.acc_no = account.get_account_number()
                    st.session_state.pin = pin
                    flash(f"Welcome back, {account.get_name()}.", "👋")
                    st.rerun()
                else:
                    st.error("Account number or PIN is incorrect.")
        return

    with st.form("create_form"):
        name = st.text_input("Full name")
        c1, c2 = st.columns(2)
        pin = c1.text_input("Choose a PIN", type="password", max_chars=4)
        confirm = c2.text_input("Confirm PIN", type="password", max_chars=4)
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
                st.error("Couldn't open the account. Check the database connection.")

    if st.session_state.get("new_acc_no"):
        st.success("Account opened. Save this account number, you need it to sign in.")
        st.code(st.session_state.new_acc_no, language=None)


# ---------------------------------------------------------------------------
# Signed-in view
# ---------------------------------------------------------------------------
def dashboard(bank: BankSystem) -> None:
    account = refresh_account()
    acc_no = account.get_account_number()
    pin = st.session_state.pin
    logs = Audit.get_single_audit_logs(acc_no) or []

    st.subheader(f"👤 {account.get_name()}")

    # Menu on the left, sign out pushed to the right corner
    menu, corner = st.columns([5, 1])
    with menu:
        page = st.radio(
            "Menu", ["Overview", "Deposit", "Withdraw", "History", "Settings"],
            key="page", horizontal=True, label_visibility="collapsed",
        )
    with corner:
        if st.button("Sign out", use_container_width=True):
            logout()
            flash("You're signed out.", "🔒")
            st.rerun()
    st.divider()

    if page == "Overview":
        show_balance = st.session_state.get("show_balance", False)
        show_acc = st.session_state.get("show_acc", False)
        left, right = st.columns(2)
        with left:
            value = inr(account.get_balance()) if show_balance else HIDDEN
            st.markdown(f'<div class="card"><div>Available balance</div><strong>{value}</strong></div>',
                        unsafe_allow_html=True)
            st.button("Hide balance" if show_balance else "Show balance",
                      on_click=toggle, args=("show_balance",), use_container_width=True)
        with right:
            value = html.escape(acc_no) if show_acc else HIDDEN
            st.markdown(f'<div class="card"><div>Account number</div><strong>{value}</strong></div>',
                        unsafe_allow_html=True)
            st.button("Hide account number" if show_acc else "Show account number",
                      on_click=toggle, args=("show_acc",), use_container_width=True)

        st.markdown("**Recent activity**")
        recent = build_history_df(logs, money_only=True).head(5)
        if recent.empty:
            st.info("No transactions yet. Make a deposit to get started.")
        else:
            show_table(recent)

    elif page in ("Deposit", "Withdraw"):
        with st.form(f"{page}_form", clear_on_submit=True):
            amount = st.number_input(
                f"Amount to {page.lower()} (₹)", min_value=0.01, max_value=10_000_000.0,
                value=100.0, step=100.0, format="%.2f",
            )
            go = st.form_submit_button(page, use_container_width=True)
        if go:
            if page == "Deposit":
                if bank.deposite(acc_no, pin, amount):
                    flash(f"{inr(amount)} deposited.")
                    st.rerun()
                else:
                    st.error("The deposit failed. Try again.")
            elif amount > account.get_balance():
                st.error("Insufficient balance.")
            elif bank.withdrawn(acc_no, pin, amount):
                flash(f"{inr(amount)} withdrawn.")
                st.rerun()
            else:
                st.error("The withdrawal failed. Try again.")

    elif page == "History":
        money_only = st.toggle("Show deposits and withdrawals only", value=True)
        df = build_history_df(logs, money_only)
        if df.empty:
            st.info("Nothing to show yet.")
        else:
            show_table(df)
            st.download_button("Download CSV", df.to_csv(index=False).encode("utf-8"),
                               file_name="statement.csv", mime="text/csv")

    else:
        settings_page(bank, account, acc_no, pin)


def settings_page(bank, account, acc_no: str, pin: str) -> None:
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


def main() -> None:
    header()
    bank = get_bank()
    show_flash()
    if st.session_state.get("acc_no"):
        dashboard(bank)
    else:
        auth_view(bank)


main()