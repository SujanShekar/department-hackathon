"""PoshanAI Module 2 Dashboard — Solid-Color UI/UX with Two-Page Flow & 3D AI Fitness Avatar."""

from __future__ import annotations

import os

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

from poshanai.dashboard.avatar import (
    map_assessment_to_avatar_profile,
    render_3d_avatar,
    visual_bmi_band,
)

API_URL = os.getenv("POSHANAI_API_URL", "http://127.0.0.1:8000")

SCENARIO_LABELS = {
    "current": "Current condition",
    "better_diet": "Better diet",
    "more_exercise": "More exercise",
    "both": "Better diet + more exercise",
}

MEAL_OPTIONS = ["breakfast", "lunch", "dinner", "snack"]

st.set_page_config(
    page_title="PoshanAI | Nutrition Assessment & AI Fitness Avatar",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Clean solid-color clinical-tech styling (no gradients, no neon, no glassmorphism)
st.markdown(
    """
    <style>
    /* Hide default sidebar toggle & Streamlit footer clutter */
    [data-testid="collapsedControl"] { display: none; }
    footer { visibility: hidden; }
    #MainMenu { visibility: hidden; }

    .stApp {
        background-color: #F6F6F4;
        color: #111827;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1280px;
    }

    /* Header bar */
    .poshan-header {
        background-color: #FFFFFF;
        border: 1px solid #D9DCE0;
        border-radius: 10px;
        padding: 16px 22px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
    }
    .poshan-brand {
        font-size: 1.35rem;
        font-weight: 700;
        color: #1B4332;
        letter-spacing: -0.02em;
    }
    .poshan-sub {
        font-size: 0.85rem;
        color: #4B5563;
        margin-top: 2px;
    }
    .poshan-step-pill {
        background-color: #EDF2EF;
        color: #1B4332;
        border: 1px solid #C6D6CC;
        border-radius: 6px;
        padding: 5px 12px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    /* Solid notice banner */
    .notice-bar {
        background-color: #FEF9EC;
        border: 1px solid #EED69B;
        border-left: 4px solid #B45309;
        color: #78350F;
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 0.85rem;
        margin-bottom: 18px;
    }

    /* Section & KPI styling */
    .section-title {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #4B5563;
        margin-bottom: 10px;
    }
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #D9DCE0;
        border-radius: 10px;
        padding: 14px 16px;
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #6B7280;
    }
    .kpi-value {
        font-size: 1.45rem;
        font-weight: 700;
        color: #111827;
        margin: 4px 0 2px 0;
        font-variant-numeric: tabular-nums;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #1B4332;
        font-weight: 600;
    }

    .profile-badge-solid {
        display: inline-block;
        background-color: #1B4332;
        color: #FFFFFF;
        border-radius: 6px;
        padding: 6px 12px;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 10px 0 8px 0;
    }
    .explain-box {
        background-color: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 8px;
        padding: 12px 14px;
        font-size: 0.86rem;
        color: #374151;
        line-height: 1.45;
    }
    .cluster-box {
        background-color: #FFFFFF;
        border: 1px solid #D9DCE0;
        border-left: 4px solid #2B4C7E;
        border-radius: 8px;
        padding: 14px 16px;
        margin-top: 8px;
    }

    /* Primary button override to solid forest green */
    div.stButton > button[kind="primary"] {
        background-color: #1B4332;
        border: 1px solid #1B4332;
        color: #FFFFFF;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1.2rem;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #143326;
        border-color: #143326;
    }
    div.stButton > button[kind="secondary"] {
        background-color: #FFFFFF;
        border: 1px solid #D1D5DB;
        color: #111827;
        border-radius: 8px;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=300)
def fetch_foods(query: str = "") -> list[dict]:
    resp = requests.get(f"{API_URL}/foods", params={"q": query, "limit": 1100}, timeout=10)
    resp.raise_for_status()
    return resp.json()


def _find_default_food_index(food_names: list[str], keyword: str, fallback_idx: int) -> int:
    kw = keyword.lower()
    for i, name in enumerate(food_names):
        if kw in name.lower():
            return i
    return min(fallback_idx, max(0, len(food_names) - 1))


def _init_state(food_names: list[str]) -> None:
    if "page" not in st.session_state:
        st.session_state["page"] = "input"
    if "form_state" not in st.session_state:
        st.session_state["form_state"] = {
            "age": 28,
            "sex": "male",
            "height_cm": 170.0,
            "weight_kg": 72.0,
            "diet_preference": "vegetarian",
            "workout_type": "walking",
            "workout_minutes": 30,
            "workout_intensity": "moderate",
            "workout_days_per_week": 3,
            "steps": 6500,
            "sedentary_hours": 8.5,
        }
    if "next_food_row_id" not in st.session_state:
        st.session_state["next_food_row_id"] = 4
    if "food_rows" not in st.session_state:
        st.session_state["food_rows"] = [
            {
                "id": 1,
                "meal_type": "breakfast",
                "food_name": food_names[_find_default_food_index(food_names, "chai", 0)],
                "quantity_g": 200.0,
            },
            {
                "id": 2,
                "meal_type": "lunch",
                "food_name": food_names[_find_default_food_index(food_names, "dal", 10)],
                "quantity_g": 350.0,
            },
            {
                "id": 3,
                "meal_type": "dinner",
                "food_name": food_names[_find_default_food_index(food_names, "roti", 20)],
                "quantity_g": 250.0,
            },
        ]


try:
    foods = fetch_foods()
    food_names = [f["food_name"] for f in foods]
except Exception as exc:
    st.error(f"Could not connect to FastAPI backend at {API_URL}: {exc}")
    st.stop()

_init_state(food_names)

step_label = "Step 1 of 2 · Profile & Intake" if st.session_state["page"] == "input" else "Step 2 of 2 · Assessment & 3D Avatar"
st.markdown(
    f"""
    <div class="poshan-header">
      <div>
        <div class="poshan-brand">PoshanAI</div>
        <div class="poshan-sub">Individual Nutrition Assessment &amp; Trajectory Platform (India · Adults 18–45)</div>
      </div>
      <div class="poshan-step-pill">{step_label}</div>
    </div>
    <div class="notice-bar">
      <strong>Notice:</strong> Projections, lifestyle clusters, and 3D avatar profiles are
      <strong>estimates from synthetic data</strong> for educational decision support only — not medical advice.
    </div>
    """,
    unsafe_allow_html=True,
)


def render_input_page() -> None:
    fs = st.session_state["form_state"]
    col_left, col_right = st.columns([1.0, 1.25], gap="large")

    with col_left:
        with st.container(border=True):
            st.markdown('<div class="section-title">1. Personal Profile</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                age = st.number_input("Age (years)", min_value=18, max_value=45, value=int(fs["age"]), step=1)
                height_cm = st.number_input(
                    "Height (cm)", min_value=120.0, max_value=220.0, value=float(fs["height_cm"]), step=0.5
                )
            with c2:
                sex = st.selectbox("Sex", ["male", "female"], index=0 if fs["sex"] == "male" else 1)
                weight_kg = st.number_input(
                    "Current Weight (kg)", min_value=30.0, max_value=200.0, value=float(fs["weight_kg"]), step=0.5
                )
            diet_options = ["vegetarian", "non-vegetarian", "eggetarian", "vegan"]
            diet_preference = st.selectbox(
                "Dietary Preference", diet_options, index=diet_options.index(fs["diet_preference"])
            )

        st.write("")
        with st.container(border=True):
            st.markdown('<div class="section-title">2. Workout &amp; Daily Activity</div>', unsafe_allow_html=True)
            w_types = ["walking", "running", "cycling", "swimming", "gym", "weights", "yoga", "sports", "household"]
            w_intensities = ["light", "moderate", "vigorous"]

            a1, a2 = st.columns(2)
            with a1:
                workout_type = st.selectbox(
                    "Workout Type",
                    w_types,
                    index=w_types.index(fs["workout_type"]) if fs["workout_type"] in w_types else 0,
                )
                workout_intensity = st.selectbox(
                    "Intensity",
                    w_intensities,
                    index=w_intensities.index(fs["workout_intensity"]),
                )
                steps = st.number_input(
                    "Daily Steps", min_value=0, max_value=40000, value=int(fs["steps"]), step=500
                )
            with a2:
                workout_minutes = st.number_input(
                    "Minutes / Session", min_value=0, max_value=240, value=int(fs["workout_minutes"]), step=5
                )
                workout_days = st.slider(
                    "Workout Days / Week", min_value=0, max_value=7, value=int(fs["workout_days_per_week"])
                )
                sedentary_hours = st.number_input(
                    "Sedentary Hours / Day",
                    min_value=0.0,
                    max_value=20.0,
                    value=float(fs["sedentary_hours"]),
                    step=0.5,
                )

    with col_right:
        with st.container(border=True):
            h_col, btn_col = st.columns([3, 1])
            with h_col:
                st.markdown(
                    '<div class="section-title">3. Daily Food Log (Indian Nutrient Databank · 1,014 Foods)</div>',
                    unsafe_allow_html=True,
                )
            with btn_col:
                if st.button("+ Add Item", use_container_width=True):
                    rid = st.session_state["next_food_row_id"]
                    st.session_state["next_food_row_id"] += 1
                    st.session_state["food_rows"].append(
                        {"id": rid, "meal_type": "snack", "food_name": food_names[0], "quantity_g": 150.0}
                    )
                    st.rerun()

            updated_rows = []
            remove_idx = None
            for idx, row in enumerate(st.session_state["food_rows"]):
                rid = row.get("id", idx)
                r1, r2, r3, r4 = st.columns([1.1, 2.5, 1.1, 0.5])
                with r1:
                    meal_val = st.selectbox(
                        "Meal",
                        MEAL_OPTIONS,
                        index=MEAL_OPTIONS.index(row["meal_type"]) if row["meal_type"] in MEAL_OPTIONS else 1,
                        key=f"meal_{rid}",
                        label_visibility="collapsed" if idx > 0 else "visible",
                    )
                with r2:
                    f_idx = food_names.index(row["food_name"]) if row["food_name"] in food_names else 0
                    food_val = st.selectbox(
                        "Food Item (type to search)",
                        food_names,
                        index=f_idx,
                        key=f"food_{rid}",
                        label_visibility="collapsed" if idx > 0 else "visible",
                    )
                with r3:
                    qty_val = st.number_input(
                        "Grams",
                        min_value=10.0,
                        max_value=2500.0,
                        value=float(row["quantity_g"]),
                        step=25.0,
                        key=f"qty_{rid}",
                        label_visibility="collapsed" if idx > 0 else "visible",
                    )
                with r4:
                    if idx == 0:
                        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                    if len(st.session_state["food_rows"]) > 1:
                        if st.button("×", key=f"del_{rid}", help="Remove item"):
                            remove_idx = idx
                updated_rows.append({"id": rid, "meal_type": meal_val, "food_name": food_val, "quantity_g": qty_val})

            if remove_idx is not None:
                st.session_state["food_rows"].pop(remove_idx)
                st.rerun()

            st.session_state["food_rows"] = updated_rows

        st.write("")
        with st.container(border=True):
            st.markdown(
                "**Ready to assess?** Clicking **Run Assessment** sends your profile, daily activity, and logged "
                "Indian foods to the FastAPI assessment engine and opens your personalised report & 3D AI Fitness Avatar."
            )
            if st.button("Run Assessment & View 3D Profile →", type="primary", use_container_width=True):
                st.session_state["form_state"] = {
                    "age": age,
                    "sex": sex,
                    "height_cm": height_cm,
                    "weight_kg": weight_kg,
                    "diet_preference": diet_preference,
                    "workout_type": workout_type,
                    "workout_minutes": workout_minutes,
                    "workout_intensity": workout_intensity,
                    "workout_days_per_week": workout_days,
                    "steps": steps,
                    "sedentary_hours": sedentary_hours,
                }
                payload = {
                    **st.session_state["form_state"],
                    "food_logs": [
                        {
                            "meal_type": r["meal_type"],
                            "food_name": r["food_name"],
                            "quantity_g": r["quantity_g"],
                        }
                        for r in updated_rows
                    ],
                }
                with st.spinner("Running nutritional assessment & computing 4/8/12-week projections..."):
                    res = requests.post(f"{API_URL}/assess", json=payload, timeout=20)
                if res.status_code != 200:
                    st.error(f"API error: {res.text}")
                else:
                    st.session_state["assessment_data"] = res.json()
                    st.session_state["page"] = "results"
                    st.rerun()


def render_results_page() -> None:
    data = st.session_state.get("assessment_data")
    fs = st.session_state["form_state"]
    if not data:
        st.session_state["page"] = "input"
        st.rerun()
        return

    curr = data["current_assessment"]
    scenarios = data["what_if_scenarios"]
    curr_sc = scenarios["current"]

    # Top bar: back button + concise user summary
    nav_l, nav_r = st.columns([1.2, 3.8])
    with nav_l:
        if st.button("← Edit Inputs / New Assessment", type="secondary", use_container_width=True):
            st.session_state["page"] = "input"
            st.rerun()
    with nav_r:
        st.markdown(
            f"""
            <div style="background:#FFFFFF; border:1px solid #D9DCE0; border-radius:8px; padding:8px 14px; font-size:0.86rem; color:#374151;">
              <strong>Profile:</strong> {fs['age']} yrs · {fs['sex'].capitalize()} · {fs['height_cm']:.1f} cm ·
              {fs['weight_kg']:.1f} kg · {fs['diet_preference'].capitalize()} ·
              {fs['workout_type'].capitalize()} ({fs['workout_minutes']} min × {fs['workout_days_per_week']}d/wk) ·
              {fs['steps']:,} steps/day
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    left_col, right_col = st.columns([1.38, 1.0], gap="large")

    with left_col:
        # 4 Solid KPI Cards
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card">
                  <div class="kpi-label">BMI (Asian-Indian)</div>
                  <div class="kpi-value">{curr['bmi']}</div>
                  <div class="kpi-sub">{curr['bmi_category']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f"""
                <div class="kpi-card">
                  <div class="kpi-label">Est. Expenditure</div>
                  <div class="kpi-value">{curr['estimated_tdee_kcal']:.0f}</div>
                  <div class="kpi-sub">kcal/day · {curr['activity_tier']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            bal = curr_sc["energy_balance_kcal"]
            bal_sign = "+" if bal > 0 else ""
            st.markdown(
                f"""
                <div class="kpi-card">
                  <div class="kpi-label">Logged Intake</div>
                  <div class="kpi-value">{curr['daily_nutrients']['energy_kcal']:.0f}</div>
                  <div class="kpi-sub">{bal_sign}{bal:.0f} kcal balance</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            st.markdown(
                f"""
                <div class="kpi-card">
                  <div class="kpi-label">12-Week Trend</div>
                  <div class="kpi-value">{curr_sc['weight_class_12w'].upper()}</div>
                  <div class="kpi-sub">ML classifier (±1 kg)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.write("")
        tab_nutrients, tab_proj, tab_energy = st.tabs(
            ["Nutrient Gaps (ICMR-NIN)", "What-If Weight Projections", "Energy & Lifestyle Cluster"]
        )

        with tab_nutrients:
            with st.container(border=True):
                comp_df = pd.DataFrame(curr["icmr_nin_comparison"])
                bar_colors = [
                    "#B45309" if pct < 75.0 else ("#2B4C7E" if pct > 120.0 else "#1B4332")
                    for pct in comp_df["pct_of_rda"]
                ]
                bar_fig = go.Figure(
                    go.Bar(
                        x=comp_df["pct_of_rda"],
                        y=comp_df["nutrient"],
                        orientation="h",
                        marker_color=bar_colors,
                        text=[f"{p:.0f}%" for p in comp_df["pct_of_rda"]],
                        textposition="outside",
                    )
                )
                bar_fig.add_vline(x=100, line_dash="dash", line_color="#374151", annotation_text="100% RDA")
                bar_fig.update_layout(
                    height=290,
                    margin=dict(l=10, r=30, t=20, b=20),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                    xaxis_title="% of ICMR-NIN 2020/2024 Reference",
                    yaxis=dict(autorange="reversed"),
                )
                st.plotly_chart(bar_fig, use_container_width=True)
                st.dataframe(comp_df, use_container_width=True, hide_index=True)

        with tab_proj:
            with st.container(border=True):
                fig = go.Figure()
                horizons = [0, 4, 8, 12]
                colors = {
                    "current": "#1F2937",
                    "better_diet": "#1B4332",
                    "more_exercise": "#2B4C7E",
                    "both": "#B45309",
                }
                base_w = float(fs["weight_kg"])
                lows = [base_w] + [curr_sc["projections"][f"{w}w"]["weight_low_kg"] for w in (4, 8, 12)]
                highs = [base_w] + [curr_sc["projections"][f"{w}w"]["weight_high_kg"] for w in (4, 8, 12)]
                fig.add_trace(
                    go.Scatter(
                        x=horizons + horizons[::-1],
                        y=highs + lows[::-1],
                        fill="toself",
                        fillcolor="rgba(107, 114, 128, 0.16)",
                        line=dict(color="rgba(255,255,255,0)"),
                        name="Current 90% Range",
                    )
                )
                for sc_name, sc_data in scenarios.items():
                    mids = [base_w] + [sc_data["projections"][f"{w}w"]["weight_mid_kg"] for w in (4, 8, 12)]
                    fig.add_trace(
                        go.Scatter(
                            x=horizons,
                            y=mids,
                            mode="lines+markers",
                            name=SCENARIO_LABELS[sc_name],
                            line=dict(color=colors[sc_name], width=3),
                        )
                    )
                fig.update_layout(
                    height=310,
                    margin=dict(l=10, r=10, t=20, b=20),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                    xaxis_title="Weeks Ahead",
                    yaxis_title="Weight (kg)",
                    hovermode="x unified",
                )
                st.plotly_chart(fig, use_container_width=True)

                rows = []
                for sc_name, sc_data in scenarios.items():
                    p12 = sc_data["projections"]["12w"]
                    rows.append(
                        {
                            "Scenario": SCENARIO_LABELS[sc_name],
                            "Intake (kcal)": sc_data["estimated_intake_kcal"],
                            "TDEE (kcal)": sc_data["estimated_tdee_kcal"],
                            "12w Range (kg)": f"{p12['weight_low_kg']} – {p12['weight_high_kg']} (mid {p12['weight_mid_kg']})",
                            "12w Class": sc_data["weight_class_12w"],
                        }
                    )
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        with tab_energy:
            with st.container(border=True):
                e1, e2, e3 = st.columns(3)
                e1.metric("Basal Metabolic Rate (BMR)", f"{curr['bmr_kcal']:.0f} kcal")
                e2.metric("Workout Avg / Day", f"{curr['workout_kcal']:.0f} kcal")
                e3.metric("NEAT (Steps & Daily)", f"{curr['neat_steps_kcal']:.0f} kcal")
                st.markdown(
                    f"""
                    <div class="cluster-box">
                      <div class="kpi-label">Lifestyle Cluster #{curr_sc['cluster']['cluster_id']}</div>
                      <div style="margin-top:6px; color:#111827; font-size:0.92rem;">
                        {curr_sc['cluster']['description']}
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with right_col:
        with st.container(border=True):
            st.markdown('<div class="section-title">AI Fitness Avatar Companion</div>', unsafe_allow_html=True)

            selected_scenario = st.session_state.get("avatar_scenario_select", "current")
            selected_horizon = st.session_state.get("avatar_horizon_select", 12)
            preview_mode = st.session_state.get("avatar_preview_mode", "Current weight")

            if preview_mode == "Projected weight (illustrative)" and selected_scenario in scenarios:
                proj_preview = scenarios[selected_scenario]["projections"][f"{selected_horizon}w"]
                active_weight = float(proj_preview["weight_mid_kg"])
                active_bmi = float(proj_preview["bmi_mid"])
                active_bmi_cat = visual_bmi_band(active_bmi)
                active_tier = "moderate" if selected_scenario in ("more_exercise", "both") else curr["activity_tier"]
                active_days = max(5, fs["workout_days_per_week"]) if selected_scenario in ("more_exercise", "both") else fs["workout_days_per_week"]
            else:
                active_weight = float(fs["weight_kg"])
                active_bmi = float(curr["bmi"])
                active_bmi_cat = curr["bmi_category"]
                active_tier = curr["activity_tier"]
                active_days = fs["workout_days_per_week"]

            avatar_profile = map_assessment_to_avatar_profile(
                sex=fs["sex"],
                bmi=active_bmi,
                bmi_category=active_bmi_cat,
                activity_tier=active_tier,
                workout_minutes=fs["workout_minutes"],
                workout_days_per_week=active_days,
                workout_type=fs["workout_type"],
            )

            render_3d_avatar(
                avatar_profile,
                height_px=430,
                bmi=active_bmi,
                weight_kg=active_weight,
            )

            st.markdown(
                f'<div class="profile-badge-solid">Illustrative Visual Profile: {avatar_profile.category}</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
                <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin:8px 0 10px 0;">
                  <div style="background:#F9FAFB; border:1px solid #E5E7EB; border-radius:8px; padding:8px 10px;">
                    <div style="font-size:0.72rem; color:#6B7280; font-weight:600; text-transform:uppercase;">Height</div>
                    <div style="font-size:1.05rem; font-weight:700; color:#111827; font-variant-numeric:tabular-nums;">{fs['height_cm']:.1f} cm</div>
                  </div>
                  <div style="background:#F9FAFB; border:1px solid #E5E7EB; border-radius:8px; padding:8px 10px;">
                    <div style="font-size:0.72rem; color:#6B7280; font-weight:600; text-transform:uppercase;">Weight</div>
                    <div style="font-size:1.05rem; font-weight:700; color:#111827; font-variant-numeric:tabular-nums;">{active_weight:.1f} kg</div>
                  </div>
                  <div style="background:#F9FAFB; border:1px solid #E5E7EB; border-radius:8px; padding:8px 10px;">
                    <div style="font-size:0.72rem; color:#6B7280; font-weight:600; text-transform:uppercase;">BMI</div>
                    <div style="font-size:1.05rem; font-weight:700; color:#111827; font-variant-numeric:tabular-nums;">{active_bmi}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
                <div class="explain-box">
                  <strong>Profile Mapping Note:</strong> {avatar_profile.explanation}<br/>
                  <span style="color:#6B7280; font-size:0.8rem;">
                    Backend BMI category: <strong>{curr['bmi_category']}</strong> ·
                    Activity tier: <strong>{curr['activity_tier']}</strong>
                  </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("---")
            st.markdown('<div class="section-title">Future Projection Explorer</div>', unsafe_allow_html=True)
            st.radio(
                "Avatar Display Mode",
                options=["Current weight", "Projected weight (illustrative)"],
                horizontal=True,
                key="avatar_preview_mode",
            )
            selected_scenario = st.selectbox(
                "Select Scenario",
                options=list(SCENARIO_LABELS.keys()),
                format_func=lambda k: SCENARIO_LABELS[k],
                key="avatar_scenario_select",
            )
            selected_horizon = st.radio(
                "Projection Horizon",
                options=[4, 8, 12],
                format_func=lambda w: f"{w} weeks",
                horizontal=True,
                key="avatar_horizon_select",
            )
            sc_obj = scenarios[selected_scenario]
            proj = sc_obj["projections"][f"{selected_horizon}w"]

            pr1, pr2 = st.columns(2)
            pr1.metric(
                f"Predicted Weight ({selected_horizon}w)",
                f"{proj['weight_mid_kg']} kg",
                f"Range {proj['weight_low_kg']}–{proj['weight_high_kg']} kg",
            )
            pr2.metric(
                f"Projected BMI ({selected_horizon}w)",
                f"{proj['bmi_mid']} kg/m²",
                f"12w trend: {sc_obj['weight_class_12w']}",
            )
            st.caption(
                "Future projections are synthetic-data estimates; projected avatar previews are illustrative scaling on X/Z axes only."
            )


if st.session_state["page"] == "results":
    render_results_page()
else:
    render_input_page()
