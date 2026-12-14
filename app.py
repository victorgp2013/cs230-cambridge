#[DEPLOY] IDENTIFY & EXPLAIN
# Link: https://cs230-cambridge-bgskhncraq347ok7pmbjgg.streamlit.app/
# CSVs and the app.py were added to a GitHub repository, code finds them with APP_FOLDER, requirements.txt file lists streamlit, 
# pandas and pydeck for Streamlit cloud to install.
# The saved favorites part does not persist on Streamlit cloud because the system resets when the app restarts, unlike running the code locally    

# Run with: streamlit run app.py
"""
Victor Gouveia Peres - Section 2
Dataset: Airbnb Camb Listings & Reviews
App URL: https://cs230-cambridge-bgskhncraq347ok7pmbjgg.streamlit.app/
A price-conscious guest who wants an entire home in Cambridge for a
2-night stay uses this app to find listings under a price, compare
median prices by neighbourhood, and see how reviews for a
neighbourhood have changed over time.

LLM used: Muse, as a coding partner. I reviewed, tested, and
changed the code it suggested.
"""

import csv
import os

import pandas as pd
import streamlit as st

try:
    import pydeck as pdk
except ImportError:
    pdk = None


# ----------------------------------------------------------------------
# Load and clean the data
# ----------------------------------------------------------------------

# Find the data files next to this app file, wherever it is run from.
APP_FOLDER = os.path.dirname(os.path.abspath(__file__))

#[INPUT_CHECK] IDENTIFY & EXPLAIN
# If the file is missing, excepts the FileNotFoundError and names the file missing.
try:
    listings = pd.read_csv(os.path.join(APP_FOLDER, "airbnb_camb_listings.csv"))
    reviews = pd.read_csv(os.path.join(APP_FOLDER, "airbnb_camb_reviews.csv"))
except FileNotFoundError as error:
    st.error(f"A data file is missing: {error.filename}. "
             "Keep both CSV files in the same folder as app.py.")
    st.stop()

# Prices can contain $ and commas. Remove them, then convert to numbers.
# Listings with no price become NaN and are left out of price calculations.
listings["price"] = (
    listings["price"]
    .astype(str)
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
)
listings["price"] = pd.to_numeric(listings["price"], errors="coerce")

# Background filter for the intended user: an entire home that can be
# booked for a 2-night stay, so minimum_nights must be 2 or less.
# This leaves 370 of the 1,462 listings.
base = listings[
    (listings["room_type"] == "Entire home/apt")
    & (listings["minimum_nights"] <= 2)
].copy()

st.title("Cambridge Airbnb: Entire Homes for a 2-Night Stay")
st.write(
    "For a price-conscious guest who wants an entire home in Cambridge "
    "for 2 nights. Every question below uses only entire-home listings "
    "with a minimum stay of 2 nights or less "
    f"({len(base)} of {len(listings)} listings). "
    "Listings with no price in the data are excluded from price results, "
    "so counts can differ between questions."
)


# ----------------------------------------------------------------------
# Question 1: Which entire-home listings are under a chosen price?
# ----------------------------------------------------------------------

st.header("1. Entire homes under your price")
max_price = st.slider(
    "Maximum price per night ($)",
    min_value=0,
    max_value=500,
    value=200,
    step=10,
)

# Two conditions together: the background filter above, plus the price.
under_price = base[base["price"] <= max_price].copy()
st.write(f"Matching listings: {len(under_price)}")

if under_price.empty:
    st.warning(
        "No entire-home listings for a 2-night stay are at or below "
        f"${max_price}. Try raising the maximum price."
    )
else:
    # Average price of the matching listings, calculated with my own
    # loop first, then checked against the Pandas result.
    
    #[MANUAL_CALC] IDENTIFY & EXPLAIN
    # Total price and price count are set, pd.notna(price) skips listings with no price, that would normally break the code,
    # and for each iteration the price is added to total price, and the count goes up by one. then it gets averaged, and compared to Pandas average, if they disagree, 
    # the app shows a warning.

    total_price = 0.0
    priced_count = 0
    for price in under_price["price"]:
        if pd.notna(price):
            total_price = total_price + price
            priced_count = priced_count + 1

    if priced_count > 0:
        loop_average = total_price / priced_count
        pandas_average = under_price["price"].mean()
        if abs(loop_average - pandas_average) > 0.01:
            st.warning("Average price does not match between methods.")
        st.write(f"Average price of these listings: ${loop_average:,.2f}")

    # Customized map: orange dots, hover shows price and neighbourhood.
    if pdk is not None:
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=under_price,
            get_position=["longitude", "latitude"],
            get_radius=100,
            get_fill_color=[255, 100, 50, 180],
            pickable=True,
        )
        view_state = pdk.ViewState(
            latitude=42.3731,
            longitude=-71.1047,
            zoom=12.5,
            pitch=0,
        )
        deck = pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            tooltip={
                "text": "Price: ${price}\n"
                        "Neighbourhood: {neighbourhood}\n"
                        "Minimum nights: {minimum_nights}"
            },
        )
        st.pydeck_chart(deck)
    else:
        # Fallback if PyDeck is not available on this computer.
        st.map(
            under_price,
            latitude="latitude",
            longitude="longitude",
            color="#FF6432",
            size=60,
        )
    st.caption("Each dot is one matching listing. Hover for its price.")


# ----------------------------------------------------------------------
# Question 2: Which neighbourhoods have the lowest median price?
# ----------------------------------------------------------------------

st.header("2. Median price by neighbourhood")
all_neighbourhoods = sorted(base["neighbourhood"].dropna().unique())
selected_neighbourhoods = st.multiselect(
    "Neighbourhoods to compare",
    options=all_neighbourhoods,
    default=all_neighbourhoods,
)

if len(selected_neighbourhoods) == 0:
    st.warning("Select at least one neighbourhood to see the chart.")
else:
    selected = base[base["neighbourhood"].isin(selected_neighbourhoods)]

    # Count listings per neighbourhood with a loop and a dictionary,
    # then answer the same question with Pandas and confirm they match.

    #[LOOP_VS_PANDAS] REVISE / REWRITE
    # Question: How many listings are in each neighbourhood?
    # AI VERSION
    # loop_counts = {}
    # for neighbourhood in selected["neighbourhood"]:
    #     if neighbourhood in loop_counts:
    #         loop_counts[neighbourhood] = loop_counts[neighbourhood] + 1
    #     else:
    #         loop_counts[neighbourhood] = 1
    # MY VERSION: In my version, the line loop_counts[neighbourhood] = loop_counts.get(neighbourhood, 0) + 1 handles both cases that the AI needed an if statement to handle.
    loop_counts = {}

    for neighbourhood in selected["neighbourhood"]: # Loops through neighbourhoods
        loop_counts[neighbourhood] = loop_counts.get(neighbourhood, 0) + 1 #Returns current count, or 0 if new, then adds 1
        
    pandas_counts = selected["neighbourhood"].value_counts().to_dict()
    counts_match = loop_counts == pandas_counts

    # Median (not average) price, so a few very expensive listings do
    # not pull a whole neighbourhood up. Sorted cheapest first.
    median_price = (
        selected.groupby("neighbourhood")["price"]
        .median()
        .sort_values()
        .reset_index()
        .rename(columns={"price": "median_price"})
    )
    median_price["listings"] = median_price["neighbourhood"].map(loop_counts)

    st.vega_lite_chart(
        median_price,
        {
            "mark": {"type": "bar", "color": "#E4572E"},
            "encoding": {
                "x": {
                    "field": "neighbourhood",
                    "type": "nominal",
                    "sort": {"field": "median_price", "order": "ascending"},
                    "title": "Neighbourhood",
                    "axis": {"labelAngle": -35},
                },
                "y": {
                    "field": "median_price",
                    "type": "quantitative",
                    "title": "Median price per night ($)",
                },
                "tooltip": [
                    {"field": "neighbourhood", "title": "Neighbourhood"},
                    {"field": "median_price", "title": "Median price ($)"},
                    {"field": "listings", "title": "Listings"},
                ],
            },
            "title": "Median entire-home price by neighbourhood",
            "height": 360,
        },
    )
    st.dataframe(median_price, hide_index=True)
    if not counts_match:
        st.warning("Listing counts do not match between methods.")


# ----------------------------------------------------------------------
# Question 3: How have reviews changed over time in a neighbourhood?
# ----------------------------------------------------------------------

st.header("3. Reviews over time")
chosen_neighbourhood = st.selectbox(
    "Neighbourhood",
    options=all_neighbourhoods,
    index=all_neighbourhoods.index("East Cambridge"),
)

# Join each review to its listing so the review gets a neighbourhood.
reviews["date"] = pd.to_datetime(reviews["date"], errors="coerce")
reviews = reviews.dropna(subset=["date"])
reviews["year"] = reviews["date"].dt.year
listing_neighbourhood = base[["id", "neighbourhood"]]
reviews_with_area = reviews.merge(
    listing_neighbourhood,
    left_on="listing_id",
    right_on="id",
    how="inner",
)

first_year = int(reviews_with_area["year"].min())
last_year = int(reviews_with_area["year"].max())
year_range = st.slider(
    "Year range",
    min_value=first_year,
    max_value=last_year,
    value=(2015, last_year),
)

if year_range[0] > year_range[1]:
    st.warning("The start year must be before the end year.")
else:
    area_reviews = reviews_with_area[
        (reviews_with_area["neighbourhood"] == chosen_neighbourhood)
        & (reviews_with_area["year"] >= year_range[0])
        & (reviews_with_area["year"] <= year_range[1])
    ]

    if area_reviews.empty:
        st.warning(
            f"No reviews for {chosen_neighbourhood} between "
            f"{year_range[0]} and {year_range[1]}. "
            "Try a wider year range or another neighbourhood."
        )
    else:
        # Count reviews per year, filling years with no reviews with 0
        # so the line does not skip them.
        reviews_per_year = (
            area_reviews.groupby("year")
            .size()
            .reindex(range(year_range[0], year_range[1] + 1), fill_value=0)
            .reset_index(name="reviews")
        )
        st.vega_lite_chart(
            reviews_per_year,
            {
                "mark": {"type": "line", "point": True, "color": "#1B7F79"},
                "encoding": {
                    "x": {
                        "field": "year",
                        "type": "quantitative",
                        "title": "Year",
                        "axis": {"format": "d"},
                    },
                    "y": {
                        "field": "reviews",
                        "type": "quantitative",
                        "title": "Number of reviews",
                    },
                    "tooltip": [
                        {"field": "year", "title": "Year"},
                        {"field": "reviews", "title": "Reviews"},
                    ],
                },
                "title": f"Reviews per year in {chosen_neighbourhood}",
                "height": 320,
            },
        )
        st.write(
            f"{chosen_neighbourhood} had {len(area_reviews):,} reviews "
            f"for these listings from {year_range[0]} to {year_range[1]}. "
            "Reviews are a sign of how often listings were stayed in, "
            "not a direct count of bookings."
        )


# ----------------------------------------------------------------------
# Save a favourite neighbourhood to a file, then read the file back
# ----------------------------------------------------------------------
#[FILE_IO] AUGMENT
# Original code saved every click, even duplicates;
#  I added a check that reads the saved list first and warns
#  instead of writing if the neighbourhood is already there.

st.header("Save a favourite neighbourhood")
st.write(
    "Save the neighbourhood from Question 3 to a small CSV file. "
    "The saved favourites are read back from that file and shown below."
)

favourites_file = os.path.join(APP_FOLDER, "favourites.csv")

if st.button(f"Save {chosen_neighbourhood} as a favourite"):
    try:
        file_exists = os.path.exists(favourites_file)
        if file_exists:
            favourites = pd.read_csv(favourites_file)
            saved_neighbourhoods = favourites["neighbourhood"].tolist()
        else:
            saved_neighbourhoods = []
        if chosen_neighbourhood in saved_neighbourhoods:
            st.warning(f"{chosen_neighbourhood} is already saved.")
        else:
            with open(favourites_file, "a", newline="") as file:
                writer = csv.writer(file)
                if not file_exists:
                    writer.writerow(["neighbourhood"])
                writer.writerow([chosen_neighbourhood])
            st.success(f"Saved {chosen_neighbourhood} to {favourites_file}.")
    except (OSError, pd.errors.ParserError) as error:
        st.warning(f"Could not save the favourite: {error}")

try:
    if os.path.exists(favourites_file):
        favourites = pd.read_csv(favourites_file)
        if favourites.empty:
            st.write("No favourites saved yet.")
        else:
            st.write("Your saved favourites:")
            st.dataframe(favourites, hide_index=True)
    else:
        st.write("No favourites saved yet.")
except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
    st.warning(f"Could not read {favourites_file}: {error}")
