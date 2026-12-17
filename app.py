import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import fitz
import pytesseract
import os
import re
from datetime import datetime
import pymupdf


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SmartSpend",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# LIGHT BEAUTIFUL UI
# ============================================================

st.markdown("""
<style>

.stApp {
    background-color: #f7f9fc;
    color: #172033;
}

section[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid #e5e7eb;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.hero {
    background: linear-gradient(135deg, #ffffff, #eef6ff);
    border: 1px solid #dbeafe;
    border-radius: 24px;
    padding: 32px;
    margin-bottom: 28px;
}

.hero-title {
    font-size: 45px;
    font-weight: 800;
    color: #172033;
}

.hero-subtitle {
    font-size: 20px;
    color: #64748b;
    margin-top: 5px;
}

.hero-text {
    font-size: 17px;
    color: #475569;
    margin-top: 18px;
}

.metric-card {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 18px;
    padding: 22px;
    box-shadow: 0px 5px 18px rgba(15, 23, 42, 0.05);
}

.metric-label {
    font-size: 15px;
    color: #64748b;
}

.metric-value {
    font-size: 31px;
    font-weight: 800;
    color: #172033;
    margin-top: 5px;
}

.section-title {
    font-size: 28px;
    font-weight: 800;
    color: #172033;
    margin-top: 25px;
    margin-bottom: 15px;
}

.insight-box {
    background: #eff6ff;
    border-left: 5px solid #2563eb;
    border-radius: 10px;
    padding: 15px;
    margin-bottom: 12px;
    color: #172033;
}

.success-box {
    background: #f0fdf4;
    border-left: 5px solid #16a34a;
    border-radius: 10px;
    padding: 15px;
    margin-bottom: 12px;
    color: #172033;
}

.warning-box {
    background: #fff7ed;
    border-left: 5px solid #f97316;
    border-radius: 10px;
    padding: 15px;
    margin-bottom: 12px;
    color: #172033;
}

.stButton > button {
    border-radius: 10px;
}

/* keep text dark even when the computer is in dark mode */
.stApp h1, .stApp h2, .stApp h3,
[data-testid="stWidgetLabel"] p,
[data-testid="stCheckbox"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]:not(button *) p,
[data-testid="stExpander"] summary p,
button[role="tab"] p,
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] p,
[data-baseweb="tab"] p, [role="tab"] p {
    color: #172033 !important;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# TESSERACT CONFIGURATION
# ============================================================

# Main Windows installation path
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ============================================================
# MERCHANT CATEGORY RULES
# ============================================================

MERCHANT_RULES = {

    "Food": [
        "swiggy",
        "zomato",
        "domino",
        "pizza hut",
        "mcdonald",
        "kfc",
        "starbucks",
        "blinkit",
        "zepto",
        "instamart"
    ],

    "Shopping": [
        "amazon",
        "flipkart",
        "myntra",
        "ajio",
        "meesho",
        "nykaa",
        "decathlon",
        "reliance"
    ],

    "Entertainment": [
        "netflix",
        "spotify",
        "youtube",
        "hotstar",
        "prime video",
        "bookmyshow",
        "book my show",
        "adobe",
        "sony liv"
    ],

    "Transport": [
        "uber",
        "ola",
        "redbus",
        "rapido",
        "irctc",
        "makemytrip",
        "goibibo",
        "indigo",
        "air india"
    ],

    "Bills": [
        "airtel",
        "jio",
        "vodafone",
        "vi ",
        "electricity",
        "bescom",
        "tsspdcl",
        "apspdcl"
    ],

    "Fuel": [
        "bpcl",
        "hpcl",
        "iocl",
        "indian oil",
        "petrol"
    ],

    "Hotels": [
        "agoda",
        "oyo",
        "hotel"
    ],

    "Taxes": [
        "goods & service",
        "gst"
    ],

    "Fees": [
        "markup",
        "foreign currency",
        "forex",
        "fee",
        "charges",
        "annual fee"
    ]
}


# ============================================================
# CLEAN MERCHANT NAME
# ============================================================

def clean_merchant(description):

    text = description.strip()

    # OCR often reads * as a quote mark
    text = re.sub(r"(?i)^(raz|pho|cas|pyu|payu)\s*[*\"'’]+", "", text)

    # Drop reference codes such as SWIGGY*BLR45821
    text = text.split("*")[0]

    text = re.sub(r"(?i)\bagada\b", "Agoda", text)

    # OCR may join or split words: RAZSWIGGY, RAZ°SWIGGY, RASS WIGGY
    letters = re.sub(r"[^a-z]", "", text.lower())
    if "swiggy" in letters or "swigqy" in letters or "sw1ggy" in text.lower():
        return "Swiggy"
    if "redbus" in letters:
        return "Redbus"

    for name in ["Swiggy", "Zomato", "Amazon", "Flipkart", "Netflix", "Spotify",
                 "Uber", "Redbus", "Agoda", "BPCL", "Book My Show", "Airtel", "IRCTC"]:
        if re.search(r"\b" + name, text, re.IGNORECASE):
            return name

    return " ".join(text.split()).title()


# ============================================================
# CATEGORY DETECTION
# ============================================================

def categorize_merchant(merchant):

    text = merchant.lower()

    for category, keywords in MERCHANT_RULES.items():

        for keyword in keywords:

            if re.search(r"\b" + re.escape(keyword.strip()) + (r"\b" if len(keyword.strip()) <= 4 else ""), text):
                return category

    return "Other"


# ============================================================
# STATEMENT READER
# ============================================================

ROW = re.compile(
    r"^(?:.*\s)?(\d{1,2}[ /-](?:[A-Za-z]{3}|\d{2})[ /-]\d{2,4})\s+(.+?)\s+"
    r"(?:₹|Rs\.?|INR)?\s*([\d,]+\.\d{2})(?:\s*(CR|Cr|DR|Dr))?$"
)
CREDIT_WORDS = ("payment received", "refund", "reversal", "cashback")
GATEWAYS = {"raz", "pho", "cas", "pyu", "payu"}   # text before * that is not the shop


def read_lines(pdf_bytes, password=None):
    """Return the PDF text row by row, keeping table columns on the same line."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    if doc.needs_pass and not doc.authenticate(password or ""):
        raise ValueError("This PDF is locked. Enter the correct password.")
    all_words = [page.get_text("words") for page in doc]
    tables = []
    for words in all_words:
        for d in words:
            if d[4] == "Date" and any(w[4] == "Description" and abs(w[1] - d[1]) <= 3 for w in words):
                # keep only words below the header and right of the Date column
                tables.append([w for w in words if w[0] >= d[0] - 8 and w[1] > d[1] + 3])
                break
    lines = []
    for words in (tables or all_words):
        rows = []   # [y_centre, words]
        for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
            y = (w[1] + w[3]) / 2
            if rows and abs(y - rows[-1][0]) <= 3:
                rows[-1][1].append(w)
            else:
                rows.append([y, [w]])
        lines += [" ".join(w[4] for w in sorted(ws, key=lambda w: w[0])) for _, ws in rows]
    return lines


def find_new_debits(pdf_bytes, password=None):
    """Read the bank's New Debits total from a text PDF. Returns 0.0 if not found."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    if doc.needs_pass and not doc.authenticate(password or ""):
        raise ValueError("This PDF is locked. Enter the correct password.")
    text = " ".join(page.get_text(sort=True) for page in doc)
    found = re.search(r"New\s+Debits\D{0,20}?([\d,]+\.\d{2})", text)
    return float(found.group(1).replace(",", "")) if found else 0.0


def valid_date(text):
    for fmt in ("%d %b %Y", "%d-%b-%Y", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            datetime.strptime(text, fmt)
            return True
        except ValueError:
            pass
    return False


def fix_date(date):
    # OCR sometimes reads a leading 2 as 7, e.g. "77 Jul"
    if not valid_date(date) and date.startswith("7") and valid_date("2" + date[1:]):
        return "2" + date[1:], True
    return date, not valid_date(date)


def parse(lines):
    out = []
    for line in lines:
        m = ROW.match(line.strip())
        if not m:
            continue
        date, desc, amount, mark = m.groups()
        date, check = fix_date(date)
        credit = (mark or "").upper() == "CR" or any(w in desc.lower() for w in CREDIT_WORDS)
        out.append({"Date": date, "Original Description": desc,
                    "Merchant": clean_merchant(desc),
                    "Amount": float(amount.replace(",", "")),
                    "Type": "Credit" if credit else "Debit",
                    "Check Date": check})
    return out


def reconcile(transactions, statement_new_debits):
    """Compare with the total printed by the bank. A difference of 0.00 is a pass."""
    total = sum(t["Amount"] for t in transactions if t["Type"] == "Debit")
    return round(total - statement_new_debits, 2)


def ocr_new_debits(pdf_bytes):
    """Read New Debits from the summary box of a screenshot. Returns 0.0 if not found."""
    import io
    from PIL import Image

    page = pymupdf.open(stream=pdf_bytes, filetype="pdf")[0]
    clip = pymupdf.Rect(0, 0, page.rect.width * .37, page.rect.height)
    for scale in (3, 4, 5):
        png = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip).tobytes("png")
        image = Image.open(io.BytesIO(png)).convert("L")
        text = pytesseract.image_to_string(image, config="--psm 6")
        found = re.search(r"New\s+Debits\D{0,10}?([\d,]+\.\d{2})", text)
        if found:
            return float(found.group(1).replace(",", ""))
    return 0.0


def read_scan(pdf_bytes, new_debits, password=None):
    """OCR page 1's transaction table (RBL screenshot layout) until the total matches.
    Returns (transactions, difference). Check the rows if difference is not 0."""
    import io
    import pytesseract
    from PIL import Image

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    if doc.needs_pass and not doc.authenticate(password or ""):
        raise ValueError("This PDF is locked. Enter the correct password.")
    page = doc[0]
    w, h = page.rect.width, page.rect.height
    clip = pymupdf.Rect(w * .36, h * .19, w, h * .52)
    best = ([], None)
    for scale in (3, 4, 5, 6):
        png = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip).tobytes("png")
        image = Image.open(io.BytesIO(png)).convert("L")
        for psm in (6, 4):
            rows = parse(pytesseract.image_to_string(image, config=f"--psm {psm}").splitlines())
            if not rows:
                continue
            diff = reconcile(rows, new_debits)
            if best[1] is None or abs(diff) < abs(best[1]):
                best = (rows, diff)
            if diff == 0:
                return best
    return best


# ============================================================
# DEMO DATA
# ============================================================

def get_demo_data():

    data = [

        [
            "05/08/2026",
            "SWIGGY*BLR45821",
            "Swiggy",
            "Food",
            450
        ],

        [
            "07/08/2026",
            "AMAZON MKTPLACE*7845",
            "Amazon",
            "Shopping",
            1299
        ],

        [
            "09/08/2026",
            "NETFLIX.COM",
            "Netflix",
            "Entertainment",
            649
        ],

        [
            "12/08/2026",
            "UBER INDIA",
            "Uber",
            "Transport",
            280
        ],

        [
            "15/08/2026",
            "SPOTIFY P2P",
            "Spotify",
            "Entertainment",
            119
        ],

        [
            "18/08/2026",
            "SWIGGY*BLR99127",
            "Swiggy",
            "Food",
            620
        ],

        [
            "20/08/2026",
            "AMAZON MKTPLACE*1182",
            "Amazon",
            "Shopping",
            899
        ],

        [
            "25/08/2026",
            "NETFLIX.COM",
            "Netflix",
            "Entertainment",
            649
        ],

        [
            "28/08/2026",
            "UBER INDIA",
            "Uber",
            "Transport",
            315
        ],

        [
            "30/08/2026",
            "FOREIGN CURRENCY MARKUP",
            "Foreign Currency Markup",
            "Fees",
            45
        ]
    ]

    return pd.DataFrame(
        data,
        columns=[
            "Date",
            "Original Description",
            "Merchant",
            "Category",
            "Amount"
        ]
    )


# ============================================================
# RECURRING PAYMENT DETECTION
# ============================================================

def detect_recurring(df):

    repeats = []

    for merchant, rows in df.groupby("Merchant", sort=False):

        if len(rows) >= 2:
            repeats.append({
                "Merchant": merchant,
                "Occurrences": len(rows),
                "Amounts": " + ".join(f"{a:,.2f}" for a in rows["Amount"]),
                "Total": round(rows["Amount"].sum(), 2)
            })

    return repeats


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.markdown(
    "## 📄 Statement"
)

st.sidebar.write(
    "Upload a credit-card statement to analyse spending."
)

uploaded_file = st.sidebar.file_uploader(
    "Upload Credit Card PDF",
    type=["pdf"]
)

password = st.sidebar.text_input(
    "PDF password (only if locked)",
    type="password"
)

printed = st.sidebar.number_input(
    "New Debits printed on statement (₹)",
    min_value=0.0,
    format="%.2f"
)

use_demo = st.sidebar.checkbox(
    "Use Demo Data",
    value=False
)


# ============================================================
# HEADER
# ============================================================

st.markdown("""
<div class="hero">

<div class="hero-title">
💳 SmartSpend
</div>

<div class="hero-subtitle">
Credit Card Statement Analyser & Spend Categoriser
</div>

<div class="hero-text">
Turn complicated credit-card statements into clear,
organised and actionable spending insights.
</div>

</div>
""", unsafe_allow_html=True)


# ============================================================
# DATA LOADING
# ============================================================

df = pd.DataFrame()

if use_demo:

    df = get_demo_data()

elif uploaded_file:

    data = uploaded_file.getvalue()

    try:
        with st.spinner("Reading statement..."):
            lines = read_lines(data, password)
            rows = parse(lines)
            if not printed:
                printed = find_new_debits(data, password)

            # No text rows found: this is a screenshot or scan
            if not rows:
                if not printed:
                    printed = ocr_new_debits(data)
                if not printed:
                    st.info("This is an image PDF. Type the New Debits amount in the sidebar.")
                    st.stop()
                rows, _ = read_scan(data, printed, password)

    except ValueError as error:
        st.error(str(error))
        st.stop()

    except pytesseract.TesseractNotFoundError:
        st.error("Tesseract OCR is not installed.")
        st.stop()

    if not rows:
        st.warning("No transactions found. This bank layout may not be supported yet.")
        st.stop()

    with st.expander("Text read from the PDF (for fixing problems)"):
        st.text("\n".join(lines) or "No text layer: this is an image PDF.")

    st.subheader("Check and correct the rows")
    df = st.data_editor(pd.DataFrame(rows), hide_index=True)

    if printed:
        difference = reconcile(df.to_dict("records"), printed)
        if difference == 0:
            st.success("Total matches the statement.")
        else:
            st.warning(f"Total differs from the statement by ₹{difference:,.2f}")
    else:
        st.info("Type the New Debits amount in the sidebar to check accuracy.")

    df["Category"] = df["Merchant"].apply(categorize_merchant)
    df.loc[df["Type"] == "Credit", "Category"] = "Card Payment / Refund"

else:

    st.info("Upload a statement PDF from the sidebar or enable Demo Data.")


# ============================================================
# DISPLAY RESULTS
# ============================================================

if not df.empty:

    df["Amount"] = pd.to_numeric(
        df["Amount"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["Amount"]
    )

    # all rows are listed; payments are not counted as spending
    all_rows = df
    if "Type" in df.columns:
        df = df[df["Type"] == "Debit"]

    total_spending = df[
        "Amount"
    ].sum()

    transaction_count = len(all_rows)

    average_transaction = (
        total_spending /
        len(df)
        if len(df)
        else 0
    )

    recurring = detect_recurring(
        df
    )

    fee_df = df[
        df["Category"] == "Fees"
    ]

    fee_count = len(
        fee_df
    )

    fee_total = fee_df[
        "Amount"
    ].sum()


    # ========================================================
    # METRIC CARDS
    # ========================================================

    c1, c2, c3, c4 = st.columns(4)

    with c1:

        st.markdown(
            f"""
            <div class="metric-card">

            <div class="metric-label">
            💰 Total Spending
            </div>

            <div class="metric-value">
            ₹{total_spending:,.2f}
            </div>

            </div>
            """,
            unsafe_allow_html=True
        )


    with c2:

        st.markdown(
            f"""
            <div class="metric-card">

            <div class="metric-label">
            💳 Transactions
            </div>

            <div class="metric-value">
            {transaction_count}
            </div>

            </div>
            """,
            unsafe_allow_html=True
        )


    with c3:

        st.markdown(
            f"""
            <div class="metric-card">

            <div class="metric-label">
            🔄 Repeat Merchants
            </div>

            <div class="metric-value">
            {len(recurring)}
            </div>

            </div>
            """,
            unsafe_allow_html=True
        )


    with c4:

        st.markdown(
            f"""
            <div class="metric-card">

            <div class="metric-label">
            💸 Markup / Fees
            </div>

            <div class="metric-value">
            {fee_count}
            </div>

            </div>
            """,
            unsafe_allow_html=True
        )


    # ========================================================
    # TABS
    # ========================================================

    dashboard_tab, transaction_tab, insight_tab = st.tabs(
        [
            "📊 Dashboard",
            "💳 Transactions",
            "💡 Smart Insights"
        ]
    )


    # ========================================================
    # DASHBOARD
    # ========================================================

    with dashboard_tab:

        st.markdown(
            '<div class="section-title">'
            '📊 Spending Overview'
            '</div>',
            unsafe_allow_html=True
        )

        category_summary = (
            df.groupby(
                "Category"
            )["Amount"]
            .sum()
            .sort_values(
                ascending=False
            )
        )

        left, right = st.columns(
            [1.2, 1]
        )


        with left:

            st.subheader(
                "Spending by Category"
            )

            fig, ax = plt.subplots(
                figsize=(7, 4)
            )

            category_summary.plot(
                kind="bar",
                ax=ax
            )

            ax.set_xlabel(
                "Category"
            )

            ax.set_ylabel(
                "Amount (₹)"
            )

            ax.set_title(
                "Spending Distribution"
            )

            plt.xticks(
                rotation=30
            )

            plt.tight_layout()

            st.pyplot(
                fig
            )


        with right:

            st.subheader(
                "Category Summary"
            )

            summary = (
                category_summary
                .reset_index()
            )

            summary.columns = [
                "Category",
                "Amount"
            ]

            st.dataframe(
                summary,
                use_container_width=True,
                hide_index=True
            )


        # ====================================================
        # QUICK INSIGHTS
        # ====================================================

        st.subheader(
            "💡 Quick Insights"
        )

        if not category_summary.empty:

            highest_category = (
                category_summary
                .index[0]
            )

            highest_amount = (
                category_summary
                .iloc[0]
            )

            st.markdown(
                f"""
                <div class="insight-box">
                📌 Highest spending category:
                <b>{highest_category}</b>
                — ₹{highest_amount:,.2f}
                </div>
                """,
                unsafe_allow_html=True
            )


        if recurring:

            recurring_names = ", ".join(
                f"{item['Merchant']} ({item['Occurrences']} times, ₹{item['Total']:,.2f})"
                for item in recurring
            )

            st.markdown(
                f"""
                <div class="success-box">
                🔄 Repeat merchants:
                <b>{recurring_names}</b>
                </div>
                """,
                unsafe_allow_html=True
            )


        if fee_count > 0:

            st.markdown(
                f"""
                <div class="warning-box">
                💸 Possible markup / fees detected:
                <b>₹{fee_total:,.2f}</b>
                </div>
                """,
                unsafe_allow_html=True
            )


    # ========================================================
    # TRANSACTIONS
    # ========================================================

    with transaction_tab:

        st.markdown(
            '<div class="section-title">'
            '🧾 Cleaned Transactions'
            '</div>',
            unsafe_allow_html=True
        )

        st.write(
            "SmartSpend converts raw merchant descriptions "
            "into readable merchant names and categories."
        )

        st.dataframe(
            all_rows,
            use_container_width=True,
            hide_index=True
        )

        csv_data = all_rows.to_csv(
            index=False
        ).encode(
            "utf-8"
        )

        st.download_button(
            "⬇️ Download Transactions CSV",
            data=csv_data,
            file_name="smartspend_transactions.csv",
            mime="text/csv"
        )


    # ========================================================
    # SMART INSIGHTS
    # ========================================================

    with insight_tab:

        st.markdown(
            '<div class="section-title">'
            '💡 Smart Insights'
            '</div>',
            unsafe_allow_html=True
        )


        # ----------------------------------------------------
        # RECURRING PAYMENTS
        # ----------------------------------------------------

        st.subheader(
            "🔄 Repeat Merchants"
        )

        if recurring:

            for item in recurring:

                st.markdown(
                    f"""
                    <div class="success-box">

                    <b>{item["Merchant"]}</b>

                    <br>

                    Appears
                    <b>{item["Occurrences"]}</b>
                    times.

                    <br>

                    {item["Amounts"]} =
                    <b>₹{item["Total"]:,.2f}</b>

                    </div>
                    """,
                    unsafe_allow_html=True
                )

        else:

            st.info(
                "No merchant appears more than once "
                "in this statement."
            )


        # ----------------------------------------------------
        # FEES / MARKUP
        # ----------------------------------------------------

        st.subheader(
            "💸 Foreign Markup / Fees"
        )

        if fee_count:

            st.dataframe(
                fee_df,
                use_container_width=True,
                hide_index=True
            )

            st.markdown(
                f"""
                <div class="warning-box">

                Total possible fees / markup:
                <b>₹{fee_total:,.2f}</b>

                </div>
                """,
                unsafe_allow_html=True
            )

        else:

            st.success(
                "No fee or markup transactions detected."
            )


        # ----------------------------------------------------
        # MERCHANT CLEANING
        # ----------------------------------------------------

        st.subheader(
            "🧹 Merchant Cleaning"
        )

        merchant_view = df[
            [
                "Original Description",
                "Merchant",
                "Category"
            ]
        ]

        st.dataframe(
            merchant_view,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# FOOTER
# ============================================================

st.markdown(
    """
<hr>

<div style="
text-align:center;
color:#64748b;
padding:20px;
">

<b>💳 SmartSpend</b>

<br>

Credit Card Statement Analyser & Spend Categoriser

<br>

<small>
Hackathon • P011 Consumer Finance
</small>

</div>
""",
    unsafe_allow_html=True
)