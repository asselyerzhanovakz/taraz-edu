import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from analytics import classify_action, district_times, run_scenarios, two_sfca
from data import load_data

st.set_page_config(page_title="EduAccess Taraz", layout="wide")

INK, MUTED, LINE, ACCENT, GREY = "#111111", "#6B6B6B", "#E8E8E8", "#1F5FBF", "#C9C9C9"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
html, body, .stApp, [class*="css"] {{ font-family:'Inter',sans-serif; color:{INK}; background:#fff; }}
.block-container {{ max-width:1200px; padding-top:2rem; }}
header[data-testid="stHeader"], footer {{ visibility:hidden; height:0; }}
h1 {{ font-size:26px; font-weight:600; letter-spacing:-.02em; margin:0; }}
h3 {{ font-size:15px; font-weight:600; margin:28px 0 8px; }}
section[data-testid="stSidebar"] {{ background:#FAFAFA; border-right:1px solid {LINE}; }}
.sub {{ color:{MUTED}; font-size:13px; margin:2px 0 22px; }}
.kpi {{ border-top:1px solid {INK}; padding-top:8px; }}
.kpi .l {{ color:{MUTED}; font-size:12px; }}
.kpi .v {{ font-size:30px; font-weight:600; letter-spacing:-.02em; }}
div[data-testid="stTabs"] [role="tablist"] {{ border-bottom:1px solid {LINE}; gap:24px; }}
div[data-testid="stTabs"] button {{ padding:8px 0; color:{MUTED}; font-size:14px; }}
div[data-testid="stTabs"] button[aria-selected="true"] {{ color:{INK}; font-weight:600; }}
div[data-testid="stCaptionContainer"] * {{ color:{MUTED} !important; }}
div[data-testid="stMetric"] {{ border-top:1px solid {LINE}; padding-top:8px; }}
</style>
""", unsafe_allow_html=True)

ZONE_COLORS = {"Central": GREY, "Peripheral": ACCENT}
FLAGS = {
    "Investigate school capacity / new provision": "Provision",
    "Investigate transport connection / school choice": "Transport",
    "Monitor; no automatic intervention": "Monitor",
}


def style(fig, h=460):
    fig.update_layout(template="simple_white", height=h, margin=dict(l=0, r=0, t=10, b=0),
                      font=dict(family="Inter", color=INK, size=12), legend_title_text="",
                      legend=dict(orientation="h", y=1.08, x=0))
    fig.update_xaxes(showgrid=True, gridcolor=LINE)
    return fig


@st.cache_data
def scenarios_cached(_d, _s, _a):
    return run_scenarios(_d, _s, _a)[0]


districts, schools, amenities = load_data()
districts["district"] = districts.district.str.replace("*", "", regex=False).str.strip()

with st.sidebar:
    st.markdown("**Model**")
    walk = st.slider("Walk threshold, km", 0.2, 2.0, 0.8, 0.1)
    speed = st.slider("Bus speed, km/h", 8, 35, 18)
    w_school = st.slider("School weight", 0.0, 1.0, 0.8, 0.05)
    st.caption(f"Amenity weight {1 - w_school:.2f}")

times = district_times(districts, schools, amenities, walk, speed)
times["district"] = times.district.str.replace("*", "", regex=False).str.strip()
times["composite_min"] = w_school * times.strong_school_min + (1 - w_school) * times.amenity_min
access, gini = two_sfca(districts, schools, walk, speed)
times["access_2sfca"] = access
times["zone"] = times.is_periphery.map({True: "Peripheral", False: "Central"})
times["flag"] = times.apply(classify_action, axis=1).map(FLAGS)


def wavg(df):
    return (df.composite_min * df.children).sum() / df.children.sum()


c_avg, p_avg = wavg(times[~times.is_periphery]), wavg(times[times.is_periphery])

st.markdown("<h1>EduAccess Taraz</h1>", unsafe_allow_html=True)
st.markdown('<div class="sub">School and amenity accessibility by study area. '
            'Prototype: seed data, straight-line travel estimates.</div>', unsafe_allow_html=True)

kpis = [("Study areas", f"{len(districts)}"), ("Schools", f"{len(schools)}"),
        ("Children", f"{districts.children.sum():,.0f}"),
        ("Access Gini", f"{gini:.2f}" if pd.notna(gini) else "n/a")]
for col, (l, v) in zip(st.columns(4), kpis):
    col.markdown(f'<div class="kpi"><div class="l">{l}</div><div class="v">{v}</div></div>',
                 unsafe_allow_html=True)
st.write("")

t_over, t_map, t_eq, t_scn, t_meth = st.tabs(["Overview", "Map", "Equity", "Scenarios", "Method"])

with t_over:
    left, right = st.columns([2, 1], gap="large")
    with left:
        st.markdown("### Composite access time, min")
        df = times.sort_values("composite_min", ascending=False)
        fig = px.bar(df, x="composite_min", y="district", orientation="h", color="zone",
                     color_discrete_map=ZONE_COLORS, labels={"composite_min": "", "district": ""})
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style(fig, 480), use_container_width=True)
    with right:
        st.markdown("### Center vs periphery")
        st.metric("Center", f"{c_avg:.1f} min")
        st.metric("Periphery", f"{p_avg:.1f} min")
        st.metric("Ratio", f"{p_avg / c_avg:.2f}x")
    st.markdown("### Areas")
    cols = ["district", "zone", "children", "strong_school_min", "any_school_min",
            "amenity_min", "composite_min"]
    if times.flag.nunique() > 1:
        cols.append("flag")
    st.dataframe(
        times.sort_values("composite_min", ascending=False)[cols], hide_index=True,
        use_container_width=True, height=35 * len(times) + 40,
        column_config={
            "district": "Area", "zone": "Zone",
            "children": st.column_config.NumberColumn("Children", format="localized"),
            "strong_school_min": st.column_config.NumberColumn("Strong school", format="%.1f"),
            "any_school_min": st.column_config.NumberColumn("Any school", format="%.1f"),
            "amenity_min": st.column_config.NumberColumn("Amenity", format="%.1f"),
            "composite_min": st.column_config.NumberColumn("Composite", format="%.1f"),
            "flag": "Flag"})
    st.caption("Minutes to nearest facility. Strong school = top or strong tier. "
               "Composite = school weight x strong school + amenity weight x amenity.")

with t_map:
    layer = st.radio("Layer", ["Areas", "Schools", "Amenities"], horizontal=True,
                     label_visibility="collapsed")
    if layer == "Areas":
        m = times.merge(districts[["district", "lat", "lon"]], on="district")
        m["r"] = 120 + m.composite_min * 10
        m["c"] = m.is_periphery.map(lambda p: [31, 95, 191, 200] if p else [150, 150, 150, 200])
        m["label"] = m.district
        m["info"] = m.composite_min.round(1).astype(str) + " min"
        tip = "{label}: {info}"
    elif layer == "Schools":
        m = schools.copy()
        m["r"] = 170
        m["c"] = m.tier.map({"top": [31, 95, 191, 230], "strong": [96, 140, 210, 230],
                             "regular": [170, 170, 170, 230]})
        m["label"], m["info"] = m.name, m.tier
        tip = "{label}: {info}"
    else:
        m = amenities.copy()
        m["r"], m["c"] = 190, [[17, 17, 17, 220]] * len(m)
        m["label"], m["info"] = m.name, m.type
        tip = "{label}: {info}"
    deck = pdk.Deck(
        layers=[pdk.Layer("ScatterplotLayer", data=m, get_position="[lon, lat]", get_radius="r",
                          get_fill_color="c", pickable=True)],
        initial_view_state=pdk.ViewState(latitude=42.895, longitude=71.365, zoom=11.5),
        tooltip={"text": tip},
        map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json")
    st.pydeck_chart(deck, use_container_width=True)
    st.caption("Points are representative locations, not boundaries.")

with t_eq:
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("### 2SFCA score by area")
        df = times.sort_values("access_2sfca", ascending=False)
        fig = px.bar(df, x="access_2sfca", y="district", orientation="h", color="zone",
                     color_discrete_map=ZONE_COLORS, labels={"access_2sfca": "", "district": ""})
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style(fig, 480), use_container_width=True)
    with b:
        st.markdown(f"### Lorenz curve, Gini {gini:.2f}")
        s = times.sort_values("access_2sfca")
        w, x = s.children.to_numpy(), s.access_2sfca.to_numpy()
        if (w * x).sum() > 0:
            xp = [0] + list(w.cumsum() / w.sum())
            yp = [0] + list((w * x).cumsum() / (w * x).sum())
            fig = go.Figure()
            fig.add_scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=GREY, dash="dash"),
                            name="Equality")
            fig.add_scatter(x=xp, y=yp, mode="lines", line=dict(color=ACCENT, width=2.5),
                            name="Access")
            fig.update_xaxes(title="Share of children")
            fig.update_yaxes(title="Share of access", showgrid=True, gridcolor=LINE)
            st.plotly_chart(style(fig, 480), use_container_width=True)
    st.caption("Low Gini means even access, not good access. Read it with the absolute scores.")

with t_scn:
    sc = scenarios_cached(districts, schools, amenities)
    st.markdown("### Sensitivity")
    st.dataframe(sc, hide_index=True, use_container_width=True, column_config={
        "code": "Code", "scenario": "Scenario",
        "center_weighted_min": st.column_config.NumberColumn("Center, min", format="%.1f"),
        "periphery_weighted_min": st.column_config.NumberColumn("Periphery, min", format="%.1f"),
        "periphery_center_ratio": st.column_config.NumberColumn("Ratio", format="%.2f"),
        "school_access_gini": st.column_config.NumberColumn("Gini", format="%.3f")})
    long = sc.melt(id_vars="code", value_vars=["center_weighted_min", "periphery_weighted_min"])
    long["Zone"] = long.variable.map({"center_weighted_min": "Central",
                                      "periphery_weighted_min": "Peripheral"})
    fig = px.bar(long, x="code", y="value", color="Zone", barmode="group",
                 color_discrete_map=ZONE_COLORS, labels={"value": "min", "code": ""})
    st.plotly_chart(style(fig, 340), use_container_width=True)
    st.caption("Parameter sensitivity only. Not the effect of building anything.")

with t_meth:
    st.markdown("### Model")
    st.latex(r"R_j = \frac{S_j}{\sum_k P_k W(t_{kj})} \qquad A_i = \sum_j R_j W(t_{ij})")
    st.markdown(
        "Gaussian two-step floating catchment area (2SFCA), 30 min catchment. "
        "Travel time = walk if under the threshold, otherwise access walk + wait + bus. "
        "Distance is straight-line x 1.28.")
    st.markdown("### Data status")
    st.dataframe(pd.DataFrame([
        ["Areas", "Seed points", "Unverified"],
        ["Schools", f"{len(schools)} seed points", "Incomplete"],
        ["Amenities", f"{len(amenities)} seed points", "Incomplete"],
        ["Children", "Population x assumed share", "Estimated"],
        ["School tiers", "Manual", "Unverified"],
        ["Road network", "Not modeled", "Missing"]],
        columns=["Dataset", "Source", "Status"]), hide_index=True, use_container_width=True)
    st.markdown("### Export")
    c1, c2 = st.columns(2)
    c1.download_button("Areas CSV", times.to_csv(index=False).encode("utf-8-sig"),
                       "areas.csv", "text/csv")
    c2.download_button("Scenarios CSV", sc.to_csv(index=False).encode("utf-8-sig"),
                       "scenarios.csv", "text/csv")
