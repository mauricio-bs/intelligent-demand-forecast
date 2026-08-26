import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import date, timedelta

st.set_page_config(
    page_title="Demand Forecasting Dashboard",
    page_icon="📊",
    layout="wide",
)

API_BASE_URL = "http://localhost:8000"


@st.cache_data(ttl=60)
def fetch_products():
    try:
        response = requests.get(f"{API_BASE_URL}/products", timeout=5)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return []


@st.cache_data(ttl=60)
def fetch_forecast(product_id: str, horizon: int = 30):
    try:
        response = requests.post(
            f"{API_BASE_URL}/forecasts",
            json={"product_id": product_id, "horizon": horizon},
            timeout=10,
        )
        if response.status_code == 201:
            return response.json()
    except Exception:
        pass
    return None


@st.cache_data(ttl=60)
def fetch_stockout_risk(product_id: str, horizon: int = 30):
    try:
        response = requests.get(
            f"{API_BASE_URL}/inventory/{product_id}/risk",
            params={"horizon": horizon},
            timeout=10,
        )
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


@st.cache_data(ttl=60)
def fetch_recommendation(product_id: str):
    try:
        response = requests.get(
            f"{API_BASE_URL}/recommendations/{product_id}",
            timeout=10,
        )
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


@st.cache_data(ttl=60)
def fetch_explanation(product_id: str):
    try:
        response = requests.get(
            f"{API_BASE_URL}/explanations/{product_id}",
            timeout=10,
        )
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


def main():
    st.title("📊 Intelligent Demand Forecasting")
    st.markdown("Predictive Intelligence for e-commerce demand planning")

    products = fetch_products()

    if not products:
        st.warning("No products found. Add products via API or check connection.")
        st.info("API Base URL: " + API_BASE_URL)
        return

    col1, col2 = st.columns([1, 3])

    with col1:
        st.subheader("Product Selection")
        product_options = {f"{p['id']} - {p['name']}": p["id"] for p in products}
        selected_product_label = st.selectbox(
            "Select Product",
            options=list(product_options.keys()),
            index=0,
        )
        selected_product_id = product_options[selected_product_label]

        product = next(p for p in products if p["id"] == selected_product_id)

        st.metric("Current Stock", product["current_stock"])
        st.metric("Unit Price", f"${product['unit_price']:.2f}")
        st.metric("Category", product["category"])
        st.metric("Region", product["region"])

        horizon = st.slider("Forecast Horizon (days)", 7, 90, 30, step=7)

    with col2:
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            ["📈 Forecast", "⚠️ Stockout Risk", "📦 Reorder", "🤖 AI Explanation", "📋 History"]
        )

        with tab1:
            st.subheader(f"Demand Forecast - {horizon} Days")
            forecast = fetch_forecast(selected_product_id, horizon)

            if forecast and forecast.get("points"):
                df = pd.DataFrame(forecast["points"])
                df["date"] = pd.to_datetime(df["date"])

                fig = go.Figure()

                fig.add_trace(go.Scatter(
                    x=df["date"],
                    y=df["predicted_demand"],
                    mode="lines+markers",
                    name="Predicted Demand",
                    line=dict(color="#1f77b4", width=2),
                ))

                if "lower_bound" in df.columns and df["lower_bound"].notna().any():
                    fig.add_trace(go.Scatter(
                        x=df["date"],
                        y=df["upper_bound"],
                        mode="lines",
                        name="Upper Bound",
                        line=dict(width=0),
                        showlegend=False,
                    ))
                    fig.add_trace(go.Scatter(
                        x=df["date"],
                        y=df["lower_bound"],
                        mode="lines",
                        name="Confidence Interval",
                        fill="tonexty",
                        fillcolor="rgba(31, 119, 180, 0.2)",
                        line=dict(width=0),
                    ))

                fig.update_layout(
                    xaxis_title="Date",
                    yaxis_title="Demand (units)",
                    hovermode="x unified",
                    height=400,
                )

                st.plotly_chart(fig, use_container_width=True)

                total_demand = df["predicted_demand"].sum()
                st.metric("Total Expected Demand", f"{total_demand:.0f} units")
            else:
                st.info("No forecast data available. Generate a forecast first.")

        with tab2:
            st.subheader("Stockout Risk Analysis")
            risk = fetch_stockout_risk(selected_product_id, horizon)

            if risk:
                risk_level = risk.get("risk_level", "unknown")
                risk_color = {
                    "low": "🟢",
                    "medium": "🟡",
                    "high": "🟠",
                    "critical": "🔴",
                }.get(risk_level, "⚪")

                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Stockout Probability", f"{risk.get('stockout_probability', 0)*100:.1f}%")
                with col_b:
                    st.metric("Risk Level", f"{risk_color} {risk_level.title()}")
                with col_c:
                    stockout_date = risk.get("estimated_stockout_date")
                    st.metric("Est. Stockout Date", stockout_date or "N/A")

                if risk.get("projected_stock_levels"):
                    proj_df = pd.DataFrame(risk["projected_stock_levels"])
                    proj_df["date"] = pd.to_datetime(proj_df["date"])

                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=proj_df["date"],
                        y=proj_df["projected_stock"],
                        mode="lines+markers",
                        name="Projected Stock",
                        line=dict(color="#ff7f0e" if risk_level in ["high", "critical"] else "#2ca02c", width=2),
                    ))
                    fig.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="Stockout")
                    fig.update_layout(
                        xaxis_title="Date",
                        yaxis_title="Stock Level",
                        height=350,
                    )
                    st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No stockout risk data available.")

        with tab3:
            st.subheader("Reorder Recommendation")
            rec = fetch_recommendation(selected_product_id)

            if rec:
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Recommended Quantity", f"{rec.get('recommended_quantity', 0)} units")
                with col_b:
                    st.metric("Coverage After Reorder", f"{rec.get('coverage_days', 0):.1f} days")
                with col_c:
                    urgency = rec.get("urgency", "unknown")
                    urgency_color = {
                        "low": "🟢",
                        "medium": "🟡",
                        "high": "🟠",
                        "critical": "🔴",
                    }.get(urgency, "⚪")
                    st.metric("Urgency", f"{urgency_color} {urgency.title()}")

                st.info(rec.get("reasoning", "No reasoning provided."))
            else:
                st.info("No reorder recommendation available.")

        with tab4:
            st.subheader("AI Explanation")
            explanation = fetch_explanation(selected_product_id)

            if explanation:
                st.markdown(explanation.get("explanation_text", "No explanation available."))

                if explanation.get("top_features"):
                    st.subheader("Top Contributing Factors")
                    feat_df = pd.DataFrame([
                        {"Feature": f["feature"], "Importance": f["importance"]}
                        for f in explanation.get("top_features", [])
                    ])
                    st.dataframe(feat_df, use_container_width=True)
            else:
                st.info("No AI explanation available. Generate one via API.")

        with tab5:
            st.subheader("Forecast History")
            st.info("Forecast history will be displayed here.")


if __name__ == "__main__":
    main()