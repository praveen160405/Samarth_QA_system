import pandas as pd
import streamlit as st
import re

# ==============================
# CONFIGURATION
# ==============================
RAINFALL_CSV = "data/sub-divisional-monthly-rainfall-1901-2017.csv"
CROP_CSV = "data/district-wise-season-wise-crop-production-statistics-1997_to_2015.csv"

# ==============================
# STATE → SUBDIVISION MAPPING
# ==============================
STATE_SUBDIVISION_MAP = {
    "andhra pradesh": ["COASTAL ANDHRA PRADESH", "RAYALASEEMA"],
    "telangana": ["TELANGANA"],
    "tamil nadu": ["TAMIL NADU"],
    "kerala": ["KERALA"],
    "karnataka": ["COASTAL KARNATAKA", "NORTH INTERIOR KARNATAKA", "SOUTH INTERIOR KARNATAKA"],
    "maharashtra": ["KONKAN & GOA", "MADHYA MAHARASHTRA", "MARATHWADA", "VIDARBHA"],
    "gujarat": ["GUJARAT REGION", "SAURASHTRA & KUTCH"],
    "rajasthan": ["EAST RAJASTHAN", "WEST RAJASTHAN"],
    "madhya pradesh": ["EAST MADHYA PRADESH", "WEST MADHYA PRADESH"],
    "uttar pradesh": ["EAST UTTAR PRADESH", "WEST UTTAR PRADESH"],
    "bihar": ["BIHAR"],
    "jharkhand": ["JHARKHAND"],
    "odisha": ["ODISHA"],
    "chhattisgarh": ["CHHATTISGARH"],
    "west bengal": ["GANGETIC WEST BENGAL", "SUB-HIMALAYAN WEST BENGAL & SIKKIM"],
    "punjab": ["PUNJAB"],
    "haryana": ["HARYANA DELHI & CHANDIGARH"],
    "delhi": ["HARYANA DELHI & CHANDIGARH"],
    "goa": ["KONKAN & GOA"],
    "assam": ["ASSAM & MEGHALAYA"],
    "meghalaya": ["ASSAM & MEGHALAYA"],
    "nagaland": ["NAGA MANI MIZO TRIPURA"],
    "manipur": ["NAGA MANI MIZO TRIPURA"],
    "mizoram": ["NAGA MANI MIZO TRIPURA"],
    "tripura": ["NAGA MANI MIZO TRIPURA"],
    "sikkim": ["SUB-HIMALAYAN WEST BENGAL & SIKKIM"],
}

# ==============================
# LOAD DATA
# ==============================
@st.cache_data
def load_rainfall(csv_path):
    try:
        df = pd.read_csv(csv_path)
        df.columns = [c.strip().upper() for c in df.columns]
        if 'SUBDIVISION' not in df.columns or 'YEAR' not in df.columns:
            st.error("❌ 'SUBDIVISION' or 'YEAR' column not found in rainfall CSV.")
            return None
        df['YEAR'] = df['YEAR'].astype(str).str[:4].astype(int)
        return df
    except Exception as e:
        st.error(f"❌ Error loading rainfall CSV: {e}")
        return None


@st.cache_data
def load_crop(csv_path):
    try:
        df = pd.read_csv(csv_path)
        df.columns = [c.strip() for c in df.columns]
        return df
    except Exception as e:
        st.error(f"❌ Error loading crop CSV: {e}")
        return None


# ==============================
# ANALYZE RAINFALL
# ==============================
def analyze_rainfall(df, subdivisions, years=5):
    df_sub = df[df['SUBDIVISION'].str.upper().isin([s.upper() for s in subdivisions])]
    if df_sub.empty:
        available = sorted(df['SUBDIVISION'].unique().tolist())
        st.error("❌ Could not find requested subdivisions/states in rainfall data.")
        st.warning(f"Available subdivisions include: {', '.join(available[:10])} ...")
        return None

    latest_years = sorted(df_sub['YEAR'].unique(), reverse=True)[:years]
    df_sub = df_sub[df_sub['YEAR'].isin(latest_years)]

    month_cols = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC']
    for col in month_cols:
        if col not in df_sub.columns:
            st.warning(f"⚠️ Column '{col}' not found in rainfall CSV.")
            df_sub[col] = 0

    df_sub[month_cols] = df_sub[month_cols].apply(pd.to_numeric, errors='coerce')
    df_sub['ANNUAL_AVG'] = df_sub[month_cols].mean(axis=1)

    result = df_sub.groupby('SUBDIVISION')['ANNUAL_AVG'].mean().to_dict()
    return result


# ==============================
# STREAMLIT INTERFACE
# ==============================
st.title("🌾 Project Samarth: Agricultural & Climate Q&A System")
st.write("Ask questions about India's agricultural data and climate trends using CSV datasets (CSV fallback).")

st.write("⏳ Loading rainfall CSV...")
rain_df = load_rainfall(RAINFALL_CSV)
st.write("⏳ Loading crop CSV...")
crop_df = load_crop(CROP_CSV)

if rain_df is not None:
    st.success("✅ Rainfall CSV loaded successfully!")
else:
    st.error("❌ Could not load rainfall CSV.")

if crop_df is not None:
    st.success("✅ Crop CSV loaded successfully!")
else:
    st.error("❌ Could not load crop CSV.")

# ==============================
# USER QUERY
# ==============================
user_query = st.text_input(
    "Ask your question",
    placeholder="Example: Compare average rainfall in Tamil Nadu and Kerala for last 5 years"
)

if st.button("Ask"):
    if not user_query.strip():
        st.warning("Please enter a question.")
    else:
        # Extract states
        states_found = re.findall(r"in\s+([A-Za-z\s]+)\s+and\s+([A-Za-z\s]+)", user_query, re.IGNORECASE)
        if states_found:
            states = [s.strip() for s in states_found[0]]
        else:
            states_single = re.findall(r"rainfall\s+in\s+([A-Za-z\s]+)", user_query, re.IGNORECASE)
            states = [s.strip() for s in states_single] if states_single else []

        # Extract number of years
        num_years = re.findall(r"last\s+(\d+)", user_query)
        num_years = int(num_years[0]) if num_years else 5

        if states and rain_df is not None:
            # Map states → IMD subdivisions
            mapped_subdivisions = []
            for state in states:
                key = state.lower().strip()
                if key in STATE_SUBDIVISION_MAP:
                    mapped_subdivisions.extend(STATE_SUBDIVISION_MAP[key])
                else:
                    mapped_subdivisions.append(state.upper())

            st.info(f"Analyzing rainfall for: {', '.join(mapped_subdivisions)} (last {num_years} years)")

            result = analyze_rainfall(rain_df, mapped_subdivisions, years=num_years)
            if result:
                st.subheader("🌧️ Average Rainfall Comparison")
                st.json(result)
            else:
                st.error("❌ Could not analyze rainfall for the requested states. Check subdivision mapping.")
        else:
            st.error("❌ No valid subdivisions/states found in your query.")
