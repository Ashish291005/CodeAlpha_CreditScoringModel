import streamlit as st
import pandas as pd
import joblib
import json
from pathlib import Path
import plotly.graph_objects as go
import plotly.express as px

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CreditLens · AI Risk Assessment",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Human-readable label maps ───────────────────────────────────────────────
STATUS_LABELS = {
    "No checking account": "A14",
    "< 0 DM (overdrawn)": "A11",
    "0 – 200 DM": "A12",
    ">= 200 DM": "A13",
}

CREDIT_HISTORY_LABELS = {
    "No credits / all paid back": "A30",
    "All credits paid back (this bank)": "A31",
    "Existing credits paid back": "A32",
    "Delay in past payments": "A33",
    "Critical account": "A34",
}

PURPOSE_LABELS = {
    "Car (new)": "A40",
    "Car (used)": "A41",
    "Furniture / equipment": "A42",
    "Radio / television": "A43",
    "Domestic appliances": "A44",
    "Repairs": "A45",
    "Education": "A46",
    "Retraining": "A48",
    "Business": "A49",
    "Other": "A410",
}

SAVINGS_LABELS = {
    "Unknown / none": "A65",
    "< 100 DM": "A61",
    "100 – 500 DM": "A62",
    "500 – 1 000 DM": "A63",
    ">= 1 000 DM": "A64",
}

EMPLOYMENT_LABELS = {
    "Unemployed": "A71",
    "< 1 year": "A72",
    "1 – 4 years": "A73",
    "4 – 7 years": "A74",
    ">= 7 years": "A75",
}

PERSONAL_STATUS_LABELS = {
    "Male – divorced / separated": "A91",
    "Female – divorced / married": "A92",
    "Male – single": "A93",
    "Male – married / widowed": "A94",
    "Female – single": "A95",
}

DEBTORS_LABELS = {
    "None": "A101",
    "Co-applicant": "A102",
    "Guarantor": "A103",
}

PROPERTY_LABELS = {
    "Real estate": "A121",
    "Savings / life insurance": "A122",
    "Car or other": "A123",
    "Unknown / none": "A124",
}

INSTALLMENT_PLAN_LABELS = {
    "Bank": "A141",
    "Stores": "A142",
    "None": "A143",
}

HOUSING_LABELS = {
    "Rent": "A151",
    "Own": "A152",
    "For free": "A153",
}

JOB_LABELS = {
    "Unemployed / unskilled (non-resident)": "A171",
    "Unskilled (resident)": "A172",
    "Skilled / official": "A173",
    "Management / self-employed": "A174",
}

TELEPHONE_LABELS = {
    "None": "A191",
    "Yes (registered)": "A192",
}

FOREIGN_WORKER_LABELS = {
    "Yes": "A201",
    "No": "A202",
}


# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Global ─────────────────────────── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1300px;
}

.main {
    background: linear-gradient(160deg, #0a0f1e 0%, #0d1326 40%, #0f172a 100%);
}

/* ── Sidebar ────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a, #1e293b);
    border-right: 1px solid rgba(99, 102, 241, 0.15);
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #94a3b8;
    font-size: 0.85rem;
}

/* ── Metric cards ───────────────────── */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(30,41,59,0.8), rgba(15,23,42,0.9));
    backdrop-filter: blur(12px);
    border: 1px solid rgba(99, 102, 241, 0.2);
    padding: 18px 20px;
    border-radius: 16px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.25), inset 0 1px 0 rgba(255,255,255,0.05);
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 32px rgba(99, 102, 241, 0.15), inset 0 1px 0 rgba(255,255,255,0.05);
}
[data-testid="stMetric"] label {
    color: #94a3b8 !important;
    font-weight: 500;
    text-transform: uppercase;
    font-size: 0.7rem !important;
    letter-spacing: 0.08em;
}
[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #e2e8f0 !important;
    font-weight: 700;
}

/* ── Alerts ─────────────────────────── */
div[data-testid="stAlert"] {
    border-radius: 16px;
    border: none;
    backdrop-filter: blur(8px);
}

/* ── Buttons ────────────────────────── */
[data-testid="stSidebar"] button[kind="secondary"],
[data-testid="stSidebar"] .stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.6rem 1.5rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.03em;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.3) !important;
    width: 100% !important;
}
[data-testid="stSidebar"] button[kind="secondary"]:hover,
[data-testid="stSidebar"] .stButton > button:hover {
    background: linear-gradient(135deg, #818cf8, #a78bfa) !important;
    box-shadow: 0 6px 24px rgba(99, 102, 241, 0.45) !important;
    transform: translateY(-1px);
}

/* ── Headings ───────────────────────── */
h1 {
    background: linear-gradient(135deg, #818cf8, #6366f1, #a78bfa);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800 !important;
    letter-spacing: -0.02em;
}
h2, h3 { color: #e2e8f0; }
h4 { color: #94a3b8; }

/* ── Selectbox / slider ─────────────── */
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stSlider label,
[data-testid="stSidebar"] .stNumberInput label {
    color: #cbd5e1 !important;
    font-weight: 500;
    font-size: 0.82rem;
}

/* ── Dividers ───────────────────────── */
hr {
    border-color: rgba(99, 102, 241, 0.12) !important;
}

/* ── Hero banner ────────────────────── */
.hero-banner {
    background: linear-gradient(135deg, rgba(99,102,241,0.12), rgba(139,92,246,0.08));
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 20px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    position: relative;
    overflow: hidden;
}
.hero-banner::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -30%;
    width: 60%;
    height: 200%;
    background: radial-gradient(ellipse, rgba(99,102,241,0.08), transparent 70%);
    pointer-events: none;
}
.hero-banner h1 {
    margin: 0 0 0.3rem 0;
    font-size: 2rem;
}
.hero-subtitle {
    color: #94a3b8;
    font-size: 1rem;
    margin: 0;
    font-weight: 400;
}

/* ── Result cards ───────────────────── */
.result-card {
    background: linear-gradient(135deg, rgba(30,41,59,0.7), rgba(15,23,42,0.85));
    backdrop-filter: blur(12px);
    border: 1px solid rgba(99,102,241,0.15);
    border-radius: 20px;
    padding: 1.8rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.result-card-success {
    border-color: rgba(34,197,94,0.3);
    box-shadow: 0 8px 32px rgba(34,197,94,0.08);
}
.result-card-danger {
    border-color: rgba(239,68,68,0.3);
    box-shadow: 0 8px 32px rgba(239,68,68,0.08);
}

.risk-label {
    font-size: 1.4rem;
    font-weight: 700;
    margin: 0;
}
.risk-good { color: #4ade80; }
.risk-bad { color: #f87171; }

.confidence-text {
    color: #94a3b8;
    font-size: 0.9rem;
    margin: 0.3rem 0 0 0;
}

/* ── Footer ─────────────────────────── */
.app-footer {
    text-align: center;
    color: #475569;
    font-size: 0.78rem;
    padding: 1.5rem 0 0.5rem 0;
    border-top: 1px solid rgba(99,102,241,0.08);
    margin-top: 2rem;
}

/* ── Sidebar section headers ────────── */
.sidebar-section {
    color: #6366f1;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin: 1.2rem 0 0.5rem 0;
    padding-bottom: 0.3rem;
    border-bottom: 1px solid rgba(99,102,241,0.15);
}
</style>
""", unsafe_allow_html=True)


# ── Load Model ───────────────────────────────────────────────────────────────
@st.cache_resource
def load_model():
    return joblib.load("models/credit_scoring_model.pkl")

model = load_model()


# ── Load Model Comparison Data ───────────────────────────────────────────────
@st.cache_data
def load_comparison():
    path = Path("models/model_comparison.json")
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None

comparison_data = load_comparison()


# ── Hero Banner ──────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-banner">
    <h1>🛡️ CreditLens</h1>
    <p class="hero-subtitle">
        AI-powered credit risk assessment · Evaluate applicant creditworthiness with machine learning
    </p>
</div>
""", unsafe_allow_html=True)


# ── Model Performance Metrics ────────────────────────────────────────────────
m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric("🤖 Model", "Random Forest")
with m2:
    st.metric("🎯 Accuracy", "72%")
with m3:
    st.metric("📈 ROC-AUC", "0.79")
with m4:
    st.metric("⚡ Risk Recall", "67%")


# ── Sidebar — Navigation ─────────────────────────────────────────────────────
st.sidebar.markdown("# 🛡️ CreditLens")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    ["🔍 Risk Assessment", "📊 Model Comparison"],
    label_visibility="collapsed",
)

st.sidebar.markdown("---")

# ── Sidebar content depends on selected page ────────────────────────────────
predict_clicked = False  # default

if page == "🔍 Risk Assessment":
    st.sidebar.caption("Fill in applicant details and click **Assess Risk** below.")

    # ·· Financial Profile ····················································
    st.sidebar.markdown('<p class="sidebar-section">💰 Financial Profile</p>', unsafe_allow_html=True)

    status_label = st.sidebar.selectbox("Checking Account Status", list(STATUS_LABELS.keys()))
    status = STATUS_LABELS[status_label]

    credit_amount = st.sidebar.number_input("Credit Amount (DM)", min_value=250, value=5000, step=250)

    duration = st.sidebar.slider("Loan Duration (months)", 4, 72, 24)

    credit_history_label = st.sidebar.selectbox("Credit History", list(CREDIT_HISTORY_LABELS.keys()), index=2)
    credit_history = CREDIT_HISTORY_LABELS[credit_history_label]

    purpose_label = st.sidebar.selectbox("Loan Purpose", list(PURPOSE_LABELS.keys()))
    purpose = PURPOSE_LABELS[purpose_label]

    savings_label = st.sidebar.selectbox("Savings Account", list(SAVINGS_LABELS.keys()))
    savings = SAVINGS_LABELS[savings_label]

    installment_rate = st.sidebar.slider("Installment Rate (% of income)", 1, 4, 2)

    existing_credits = st.sidebar.slider("Number of Existing Credits", 1, 4, 1)

    other_installment_label = st.sidebar.selectbox("Other Installment Plans", list(INSTALLMENT_PLAN_LABELS.keys()), index=2)
    other_installment = INSTALLMENT_PLAN_LABELS[other_installment_label]

    # ·· Personal Details ·····················································
    st.sidebar.markdown('<p class="sidebar-section">👤 Personal Details</p>', unsafe_allow_html=True)

    age = st.sidebar.slider("Age", 18, 75, 35)

    personal_status_label = st.sidebar.selectbox("Personal Status", list(PERSONAL_STATUS_LABELS.keys()), index=2)
    personal_status = PERSONAL_STATUS_LABELS[personal_status_label]

    foreign_worker_label = st.sidebar.selectbox("Foreign Worker", list(FOREIGN_WORKER_LABELS.keys()))
    foreign_worker = FOREIGN_WORKER_LABELS[foreign_worker_label]

    telephone_label = st.sidebar.selectbox("Telephone", list(TELEPHONE_LABELS.keys()))
    telephone = TELEPHONE_LABELS[telephone_label]

    people_liable = st.sidebar.slider("Dependents", 1, 2, 1)

    # ·· Employment & Housing ·················································
    st.sidebar.markdown('<p class="sidebar-section">🏠 Employment & Housing</p>', unsafe_allow_html=True)

    employment_label = st.sidebar.selectbox("Employment Duration", list(EMPLOYMENT_LABELS.keys()), index=2)
    employment = EMPLOYMENT_LABELS[employment_label]

    job_label = st.sidebar.selectbox("Job Type", list(JOB_LABELS.keys()), index=2)
    job = JOB_LABELS[job_label]

    housing_label = st.sidebar.selectbox("Housing", list(HOUSING_LABELS.keys()), index=1)
    housing = HOUSING_LABELS[housing_label]

    residence = st.sidebar.slider("Years at Current Residence", 1, 4, 2)

    property_label = st.sidebar.selectbox("Property", list(PROPERTY_LABELS.keys()))
    property_type = PROPERTY_LABELS[property_label]

    other_debtors_label = st.sidebar.selectbox("Other Debtors / Guarantors", list(DEBTORS_LABELS.keys()))
    other_debtors = DEBTORS_LABELS[other_debtors_label]

    # ·· Predict Button ························································
    st.sidebar.markdown("---")
    predict_clicked = st.sidebar.button("🔍  Assess Credit Risk", use_container_width=True)

else:
    st.sidebar.caption("Compare all models trained on the German Credit dataset.")
    st.sidebar.markdown('<p class="sidebar-section">ℹ️ About</p>', unsafe_allow_html=True)
    st.sidebar.info(
        "7 classifiers were trained with identical preprocessing "
        "(StandardScaler + OneHotEncoder) and evaluated on a held-out "
        "20% test set (stratified, random_state=42)."
    )


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: RISK ASSESSMENT
# ══════════════════════════════════════════════════════════════════════════════
if page == "🔍 Risk Assessment":

    if predict_clicked:
        input_data = pd.DataFrame([{
            "Status": status,
            "Duration": duration,
            "Credit_History": credit_history,
            "Purpose": purpose,
            "Credit_Amount": credit_amount,
            "Savings": savings,
            "Employment_Duration": employment,
            "Installment_Rate": installment_rate,
            "Personal_Status_Sex": personal_status,
            "Other_Debtors": other_debtors,
            "Residence_Since": residence,
            "Property": property_type,
            "Age": age,
            "Other_Installment_Plans": other_installment,
            "Housing": housing,
            "Existing_Credits": existing_credits,
            "Job": job,
            "People_Liable": people_liable,
            "Telephone": telephone,
            "Foreign_Worker": foreign_worker,
        }])

        prediction = model.predict(input_data)[0]
        probability = model.predict_proba(input_data)[0]
        prob_good = probability[1]
        prob_bad = probability[0]

        st.markdown("---")
        st.markdown("### 📊 Assessment Results")

        # ·· Result banner ·····················································
        res_col, gauge_col = st.columns([1, 1], gap="large")

        with res_col:
            if prediction == 1:
                st.markdown(f"""
                <div class="result-card result-card-success">
                    <p class="risk-label risk-good">✅ Low Credit Risk</p>
                    <p class="confidence-text">Approval probability: <strong>{prob_good:.1%}</strong></p>
                    <p class="confidence-text" style="margin-top:0.8rem; color:#64748b; font-size:0.82rem;">
                        The applicant's profile indicates a strong likelihood of repayment.
                        Key positive signals include credit history, employment stability and asset ownership.
                    </p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="result-card result-card-danger">
                    <p class="risk-label risk-bad">⚠️ High Credit Risk</p>
                    <p class="confidence-text">Default probability: <strong>{prob_bad:.1%}</strong></p>
                    <p class="confidence-text" style="margin-top:0.8rem; color:#64748b; font-size:0.82rem;">
                        The applicant's profile suggests elevated default risk.
                        Consider requiring collateral, a co-signer, or adjusting the loan terms.
                    </p>
                </div>
                """, unsafe_allow_html=True)

        with gauge_col:
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=prob_good * 100,
                number={"suffix": "%", "font": {"size": 42, "color": "#e2e8f0"}},
                title={"text": "Approval Score", "font": {"size": 16, "color": "#94a3b8"}},
                delta={"reference": 50, "increasing": {"color": "#4ade80"}, "decreasing": {"color": "#f87171"}},
                gauge={
                    "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#334155",
                             "tickfont": {"color": "#64748b"}},
                    "bar": {"color": "#6366f1", "thickness": 0.3},
                    "bgcolor": "rgba(0,0,0,0)",
                    "borderwidth": 0,
                    "steps": [
                        {"range": [0, 35], "color": "rgba(239,68,68,0.15)"},
                        {"range": [35, 65], "color": "rgba(251,191,36,0.12)"},
                        {"range": [65, 100], "color": "rgba(74,222,128,0.12)"},
                    ],
                    "threshold": {
                        "line": {"color": "#e2e8f0", "width": 3},
                        "thickness": 0.8,
                        "value": prob_good * 100,
                    },
                },
            ))
            fig_gauge.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font={"color": "#e2e8f0"},
                height=280,
                margin=dict(t=50, b=10, l=30, r=30),
            )
            st.plotly_chart(fig_gauge, use_container_width=True)

        # ·· Probability breakdown bar ·········································
        st.markdown("#### Risk Probability Breakdown")
        bar_col1, bar_col2 = st.columns([3, 1])

        with bar_col1:
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(
                y=["Credit Assessment"],
                x=[prob_good * 100],
                name="Low Risk",
                orientation="h",
                marker=dict(color="#4ade80", cornerradius=6),
                text=f"{prob_good:.1%}",
                textposition="inside",
                textfont=dict(color="white", size=13, family="Inter"),
            ))
            fig_bar.add_trace(go.Bar(
                y=["Credit Assessment"],
                x=[prob_bad * 100],
                name="High Risk",
                orientation="h",
                marker=dict(color="#f87171", cornerradius=6),
                text=f"{prob_bad:.1%}",
                textposition="inside",
                textfont=dict(color="white", size=13, family="Inter"),
            ))
            fig_bar.update_layout(
                barmode="stack",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e2e8f0", family="Inter"),
                height=100,
                margin=dict(t=10, b=10, l=0, r=0),
                xaxis=dict(showgrid=False, showticklabels=False, range=[0, 100]),
                yaxis=dict(showgrid=False, showticklabels=False),
                legend=dict(
                    orientation="h", yanchor="bottom", y=1.02,
                    xanchor="center", x=0.5,
                    font=dict(size=12),
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        with bar_col2:
            st.markdown(f"""
            <div class="result-card" style="padding:1rem; text-align:center;">
                <p style="color:#64748b; font-size:0.7rem; text-transform:uppercase; letter-spacing:0.1em; margin:0;">
                    Verdict
                </p>
                <p style="font-size:1.6rem; margin:0.2rem 0 0 0; font-weight:700;
                           color: {'#4ade80' if prediction == 1 else '#f87171'};">
                    {'APPROVE' if prediction == 1 else 'REVIEW'}
                </p>
            </div>
            """, unsafe_allow_html=True)

        # ·· Applicant summary table ···········································
        st.markdown("#### 📋 Applicant Summary")

        summary_data = {
            "Field": [
                "Account Status", "Credit Amount", "Duration", "Credit History",
                "Purpose", "Savings", "Employment", "Age",
                "Housing", "Job Type", "Property", "Foreign Worker",
            ],
            "Value": [
                status_label, f"{credit_amount:,} DM", f"{duration} months", credit_history_label,
                purpose_label, savings_label, employment_label, f"{age} years",
                housing_label, job_label, property_label, foreign_worker_label,
            ],
        }
        summary_df = pd.DataFrame(summary_data)

        left_table, right_table = st.columns(2)
        with left_table:
            st.dataframe(
                summary_df.iloc[:6],
                use_container_width=True,
                hide_index=True,
            )
        with right_table:
            st.dataframe(
                summary_df.iloc[6:],
                use_container_width=True,
                hide_index=True,
            )

    else:
        # ·· Empty state ·······················································
        st.markdown("---")
        st.markdown("""
        <div style="text-align:center; padding: 4rem 2rem;">
            <p style="font-size: 3.5rem; margin:0;">🛡️</p>
            <h3 style="color:#e2e8f0; margin:0.8rem 0 0.4rem 0;">Ready to Assess</h3>
            <p style="color:#64748b; max-width:420px; margin:0 auto; line-height:1.6;">
                Configure the applicant's details in the sidebar, then click
                <strong style="color:#818cf8;">Assess Credit Risk</strong> to generate an AI-powered evaluation.
            </p>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE: MODEL COMPARISON
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📊 Model Comparison":

    if comparison_data is None:
        st.warning(
            "No comparison data found. Run `python compare_models.py` first "
            "to train all models and generate `models/model_comparison.json`."
        )
    else:
        comp_df = pd.DataFrame(comparison_data)

        # ·· Section header ····················································
        st.markdown("---")
        st.markdown("### 📊 Model Comparison Dashboard")
        st.caption(
            "Side-by-side performance of 7 classifiers trained on the German Credit dataset "
            "(80/20 stratified split, random_state=42)."
        )

        # ·· Best model highlight ··············································
        best_idx = comp_df["roc_auc"].idxmax()
        best = comp_df.loc[best_idx]

        bm1, bm2, bm3, bm4, bm5 = st.columns(5)
        with bm1:
            st.metric("🏆 Best Model", best["model"])
        with bm2:
            st.metric("Accuracy", f"{best['accuracy']:.1%}")
        with bm3:
            st.metric("Precision", f"{best['precision']:.1%}")
        with bm4:
            st.metric("ROC-AUC", f"{best['roc_auc']:.4f}")
        with bm5:
            st.metric("F1 Score", f"{best['f1']:.1%}")

        st.markdown("---")

        # ·· Radar chart ·······················································
        radar_col, bar_col = st.columns([1, 1], gap="large")

        with radar_col:
            st.markdown("#### Radar — Multi-Metric Overview")
            metrics = ["accuracy", "precision", "recall", "f1", "roc_auc"]
            labels = ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]

            # Palette that looks great on dark backgrounds
            colors = [
                "#6366f1", "#22d3ee", "#f59e0b", "#ec4899",
                "#10b981", "#f87171", "#a78bfa",
            ]

            def hex_to_rgba(hex_color, alpha=0.08):
                h = hex_color.lstrip("#")
                r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
                return f"rgba({r},{g},{b},{alpha})"

            fig_radar = go.Figure()
            for i, row in comp_df.iterrows():
                values = [row[m] for m in metrics]
                values.append(values[0])  # close the polygon
                c = colors[i % len(colors)]
                fig_radar.add_trace(go.Scatterpolar(
                    r=values,
                    theta=labels + [labels[0]],
                    fill="toself",
                    fillcolor=hex_to_rgba(c, 0.08),
                    name=row["model"],
                    line=dict(color=c, width=2),
                    opacity=0.85,
                ))
            fig_radar.update_layout(
                polar=dict(
                    bgcolor="rgba(0,0,0,0)",
                    radialaxis=dict(
                        visible=True, range=[0, 1],
                        gridcolor="rgba(148,163,184,0.15)",
                        tickfont=dict(color="#64748b", size=10),
                    ),
                    angularaxis=dict(
                        gridcolor="rgba(148,163,184,0.15)",
                        tickfont=dict(color="#cbd5e1", size=12),
                    ),
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e2e8f0", family="Inter"),
                height=420,
                margin=dict(t=40, b=40, l=60, r=60),
                legend=dict(
                    orientation="h",
                    yanchor="top", y=-0.08,
                    xanchor="center", x=0.5,
                    font=dict(size=11),
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_radar, use_container_width=True)

        # ·· Grouped bar chart ·················································
        with bar_col:
            st.markdown("#### Bar — Metric Breakdown")

            melted = comp_df.melt(
                id_vars="model",
                value_vars=["accuracy", "precision", "recall", "f1", "roc_auc"],
                var_name="Metric",
                value_name="Score",
            )
            melted["Metric"] = melted["Metric"].map({
                "accuracy": "Accuracy",
                "precision": "Precision",
                "recall": "Recall",
                "f1": "F1",
                "roc_auc": "ROC-AUC",
            })

            fig_bars = px.bar(
                melted,
                x="model", y="Score", color="Metric",
                barmode="group",
                color_discrete_sequence=["#6366f1", "#22d3ee", "#f59e0b", "#ec4899", "#10b981"],
            )
            fig_bars.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#e2e8f0", family="Inter"),
                height=420,
                margin=dict(t=20, b=60, l=40, r=20),
                xaxis=dict(
                    title="",
                    tickangle=-30,
                    gridcolor="rgba(148,163,184,0.08)",
                ),
                yaxis=dict(
                    title="Score",
                    range=[0, 1],
                    gridcolor="rgba(148,163,184,0.1)",
                ),
                legend=dict(
                    orientation="h",
                    yanchor="top", y=-0.22,
                    xanchor="center", x=0.5,
                    font=dict(size=11),
                ),
            )
            st.plotly_chart(fig_bars, use_container_width=True)

        # ·· ROC-AUC ranking horizontal bar ····································
        st.markdown("#### 🏅 ROC-AUC Ranking")

        ranked = comp_df.sort_values("roc_auc", ascending=True)

        fig_rank = go.Figure()
        bar_colors = [
            "#6366f1" if m == best["model"] else "#334155"
            for m in ranked["model"]
        ]
        fig_rank.add_trace(go.Bar(
            x=ranked["roc_auc"],
            y=ranked["model"],
            orientation="h",
            marker=dict(color=bar_colors, cornerradius=8),
            text=[f"{v:.4f}" for v in ranked["roc_auc"]],
            textposition="outside",
            textfont=dict(color="#e2e8f0", size=13, family="Inter"),
        ))
        fig_rank.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e2e8f0", family="Inter"),
            height=300,
            margin=dict(t=10, b=10, l=10, r=60),
            xaxis=dict(
                range=[0, 1],
                showgrid=True,
                gridcolor="rgba(148,163,184,0.08)",
                title="",
            ),
            yaxis=dict(title="", tickfont=dict(size=13)),
            showlegend=False,
        )
        st.plotly_chart(fig_rank, use_container_width=True)

        # ·· Full results table ················································
        st.markdown("#### 📋 Detailed Results")

        display_df = comp_df.copy()
        display_df.columns = ["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]
        display_df = display_df.sort_values("ROC-AUC", ascending=False).reset_index(drop=True)
        display_df.index = display_df.index + 1  # 1-indexed rank
        display_df.index.name = "Rank"

        # Format percentages
        for col in ["Accuracy", "Precision", "Recall", "F1"]:
            display_df[col] = display_df[col].apply(lambda v: f"{v:.1%}")
        display_df["ROC-AUC"] = display_df["ROC-AUC"].apply(lambda v: f"{v:.4f}")

        st.dataframe(display_df, use_container_width=True)


# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-footer">
    CreditLens · Built with Streamlit & scikit-learn · For educational purposes only — not intended for real financial decisions.
</div>
""", unsafe_allow_html=True)