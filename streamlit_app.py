"""
Sahulat Booking Management App
------------------------------
A beginner-friendly Streamlit app to add bookings, view them,
and estimate booking costs (including a late-cancellation fee).

Run it with:  streamlit run streamlit_app.py
"""

import os                      # used to check whether the CSV file exists
from datetime import date      # used for the default booking date

import pandas as pd            # used to work with tables and CSV files
import streamlit as st         # used to build the web interface

# ----------------------------------------------------------------------
# 1. SETTINGS
# ----------------------------------------------------------------------

# Name of the CSV file where all bookings are saved
CSV_FILE = "bookings.csv"

# Column names used in the table and the CSV file
COLUMNS = [
    "Customer Name",
    "Customer ID",
    "Service Name",
    "Area",
    "Booking Date",
    "Price (PKR)",
]

# Basic page setup (title shown in the browser tab, layout style)
st.set_page_config(page_title="Sahulat Booking Manager", page_icon="🗓️", layout="centered")


# ----------------------------------------------------------------------
# 2. HELPER FUNCTIONS
# ----------------------------------------------------------------------

def load_bookings():
    """Load bookings from the CSV file.
    If the file is missing, empty or damaged, return an empty table
    so the app never crashes."""
    # If the file does not exist yet, start with an empty table
    if not os.path.exists(CSV_FILE):
        return pd.DataFrame(columns=COLUMNS)

    try:
        df = pd.read_csv(CSV_FILE)
    except pd.errors.EmptyDataError:
        # The file exists but has nothing inside it
        return pd.DataFrame(columns=COLUMNS)
    except Exception as error:
        # Any other problem while reading the file
        st.error(f"Could not read the bookings file: {error}")
        return pd.DataFrame(columns=COLUMNS)

    # Make sure every expected column exists (in case the file was edited by hand)
    for column in COLUMNS:
        if column not in df.columns:
            df[column] = ""

    # Keep only our columns, in the right order
    df = df[COLUMNS]

    # Make sure prices are numbers (bad values become 0)
    df["Price (PKR)"] = pd.to_numeric(df["Price (PKR)"], errors="coerce").fillna(0)
    return df


def save_booking(new_booking):
    """Add one new booking to the CSV file WITHOUT losing old records.
    Returns True if saved successfully, otherwise False."""
    try:
        # Step 1: load all existing bookings
        existing = load_bookings()

        # Step 2: turn the new booking into a one-row table
        new_row = pd.DataFrame([new_booking], columns=COLUMNS)

        # Step 3: join old + new bookings together
        if existing.empty:
            combined = new_row
        else:
            combined = pd.concat([existing, new_row], ignore_index=True)

        # Step 4: write everything back to the CSV file
        combined.to_csv(CSV_FILE, index=False)
        return True
    except PermissionError:
        st.error("Could not save: the CSV file is open in another program. Close it and try again.")
    except Exception as error:
        st.error(f"Could not save the booking: {error}")
    return False


def parse_price(text):
    """Convert text typed by the user into a valid price.
    Returns (price, error_message). If the price is valid, error_message is None."""
    # Remove spaces and commas so "1,500" also works
    cleaned = text.strip().replace(",", "")

    if cleaned == "":
        return None, "Price cannot be empty."

    try:
        price = float(cleaned)
    except ValueError:
        return None, "Price must be a number, for example 1500."

    if price != price or price in (float("inf"), float("-inf")):
        return None, "Price must be a real number."

    if price <= 0:
        return None, "Price must be greater than 0."

    return price, None


# ----------------------------------------------------------------------
# 3. PAGES
# ----------------------------------------------------------------------

def page_add_booking():
    """Page where the user adds a new booking."""
    st.header("➕ Add Booking")
    st.write("Fill in the details below and click **Save Booking**.")

    # A form groups all inputs together and submits them with one button
    with st.form("booking_form"):
        customer_name = st.text_input("Customer Name")
        customer_id = st.text_input("Customer ID")
        service_name = st.text_input("Service Name")
        area = st.text_input("Area")
        booking_date = st.date_input("Booking Date", value=date.today())
        price_text = st.text_input("Service Price (PKR)", placeholder="e.g. 1500")

        submitted = st.form_submit_button("Save Booking")

    # This code runs only after the button is clicked
    if submitted:
        # Collect all validation problems in a list
        errors = []

        if customer_name.strip() == "":
            errors.append("Customer name is required.")
        if customer_id.strip() == "":
            errors.append("Customer ID is required.")
        if service_name.strip() == "":
            errors.append("Service name is required.")
        if area.strip() == "":
            errors.append("Area is required.")

        price, price_error = parse_price(price_text)
        if price_error:
            errors.append(price_error)

        if errors:
            # Show every problem so the user can fix them
            for message in errors:
                st.error(message)
        else:
            booking = {
                "Customer Name": customer_name.strip(),
                "Customer ID": customer_id.strip(),
                "Service Name": service_name.strip(),
                "Area": area.strip(),
                "Booking Date": booking_date.strftime("%Y-%m-%d"),
                "Price (PKR)": price,
            }
            if save_booking(booking):
                st.success(f"Booking saved for {booking['Customer Name']} (PKR {price:,.2f}).")


def page_view_bookings():
    """Page that shows all saved bookings and totals."""
    st.header("📋 View Bookings")

    bookings = load_bookings()

    if bookings.empty:
        st.info("No bookings saved yet. Use **Add Booking** to create one.")
        return

    # Calculate totals
    total_bookings = len(bookings)
    total_amount = bookings["Price (PKR)"].sum()

    # Show totals side by side
    col1, col2 = st.columns(2)
    col1.metric("Total Bookings", total_bookings)
    col2.metric("Total Amount", f"PKR {total_amount:,.2f}")

    # Show the table
    st.dataframe(bookings, use_container_width=True, hide_index=True)


def page_cost_estimator():
    """Page that estimates the final cost, with an optional late-cancellation fee."""
    st.header("🧮 Cost Estimator")
    st.write("Estimate the final amount for a booking.")

    price_text = st.text_input("Service Price (PKR)", placeholder="e.g. 2000")
    late_cancel = st.checkbox("Cancelled late? (add late-cancellation fee)")
    fee_percent = st.slider("Late-cancellation fee (% of service price)", 0, 100, 20)

    if st.button("Calculate"):
        price, price_error = parse_price(price_text)

        if price_error:
            st.error(price_error)
            return

        # Fee is only added when the booking was cancelled late
        fee = price * fee_percent / 100 if late_cancel else 0.0
        final_amount = price + fee

        st.subheader("Cost Summary")
        st.write(f"Service price: **PKR {price:,.2f}**")
        st.write(f"Late-cancellation fee: **PKR {fee:,.2f}**")
        st.success(f"Final amount: PKR {final_amount:,.2f}")


# ----------------------------------------------------------------------
# 4. MAIN APP (sidebar menu)
# ----------------------------------------------------------------------

def main():
    st.title("Sahulat Booking Management")

    # Sidebar menu
    st.sidebar.title("Menu")
    choice = st.sidebar.radio(
        "Go to",
        ["Add Booking", "View Bookings", "Cost Estimator"],
    )

    # Show the page the user picked
    if choice == "Add Booking":
        page_add_booking()
    elif choice == "View Bookings":
        page_view_bookings()
    else:
        page_cost_estimator()


main()
