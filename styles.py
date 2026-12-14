import streamlit as st

def load_styles():
    st.markdown('''<style>
    @import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');
    .stApp{background:radial-gradient(ellipse at 50% 0%,#24101a 0%,#090a10 48%,#050609 100%);color:#f5f5f7}
    [data-testid="stSidebar"]{background:linear-gradient(180deg,#171019,#090a10);border-right:1px solid #702039}
    .vip-header{padding:18px 24px;margin:4px 0 22px;border:1px solid #d51d48;border-radius:18px;background:linear-gradient(110deg,#260a17,#10111a);box-shadow:0 0 22px #ff174455;display:flex;align-items:center;gap:22px}
    .vip-header h1{font-family:Rajdhani,sans-serif;font-size:clamp(25px,3vw,40px);margin:0;color:white;font-weight:700}.vip-header p{color:#d1cbd1;margin:3px 0 0}
    .panel{padding:16px;border:1px solid #76213a;border-radius:15px;background:linear-gradient(145deg,#1b121c,#0b0d14);box-shadow:0 0 13px #ff17441c;margin-bottom:12px}
    .route{padding:10px;text-align:center;border-radius:10px;background:linear-gradient(90deg,#075b31,#126b3d);border:1px solid #21a45d;color:white;font-weight:700}
    .seatbox{border:1px solid #702039;border-radius:12px;padding:12px;background:#101019;text-align:center;margin:4px 0}
    div.stButton>button{background:linear-gradient(100deg,#a80e32,#e31b46);color:white;border:1px solid #ff5277;border-radius:10px;font-weight:700}
    [data-testid="stMetric"]{background:#14151d;border:1px solid #4e1c2d;border-radius:12px;padding:12px}
    .small-muted{color:#a9a9b5;font-size:12px}
    </style>''', unsafe_allow_html=True)
