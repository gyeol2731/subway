from datetime import date, timedelta

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import requests
import streamlit as st

# -------------------------------------------
# 인증키 불러오기 (.env 파일의 seoulkey)
# -------------------------------------------

인증키 =  st.secrets["seoulkey"]

plt.rcParams['font.family'] = 'NanumGothic'
plt.rcParams['axes.unicode_minus'] = False

st.set_page_config(page_title="서울지하철 승하차 분석", page_icon="🚇", layout="wide")


# -------------------------------------------
# 데이터 가져오기 (같은 날짜는 다시 요청하지 않도록 캐시)
# -------------------------------------------
@st.cache_data
def load_data(use_ymd):
    url = f"http://openapi.seoul.go.kr:8088/{인증키}/json/CardSubwayStatsNew/1/1000/{use_ymd}"
    response = requests.get(url)
    data = response.json()

    if "CardSubwayStatsNew" not in data or "row" not in data["CardSubwayStatsNew"] or len(data["CardSubwayStatsNew"]["row"]) == 0:
        return None

    df = pd.DataFrame(data["CardSubwayStatsNew"]["row"])
    df["GTON_TNOPE"] = pd.to_numeric(df["GTON_TNOPE"], errors="coerce")
    df["GTOFF_TNOPE"] = pd.to_numeric(df["GTOFF_TNOPE"], errors="coerce")
    return df


# -------------------------------------------
# 왼쪽 사이드바 : 날짜 선택 (달력)
# -------------------------------------------
st.sidebar.header("📅 날짜 선택")
selected_date = st.sidebar.date_input(
    "사용일자",
    value=date.today() - timedelta(days=4),   # API는 보통 3~4일 전 데이터까지 제공
    max_value=date.today(),
)
use_ymd = selected_date.strftime("%Y%m%d")
formatted_date = f"{use_ymd[:4]}년 {use_ymd[4:6]}월 {use_ymd[6:8]}일"
st.sidebar.caption("※ 서울시 API는 약 3~4일 전 데이터까지 조회할 수 있습니다.")


# -------------------------------------------
# 다크 모드 선택
# -------------------------------------------
st.sidebar.divider()
st.sidebar.header("🎨 화면 설정")
dark_mode = st.sidebar.toggle("🌙 다크 모드")

# 그래프에 쓸 색상 (모드에 따라 바뀜)
if dark_mode:
    bg_color = "#0e1117"      # 배경
    fg_color = "#fafafa"      # 글자
    grid_color = "#444444"    # 격자선
    bar_color = "#1f77b4"     # 막대
    on_color = "orange"       # 승차 선
    off_color = "#4da3ff"     # 하차 선 (어두운 배경에서 잘 보이도록 밝은 파랑)

    # 화면 전체를 어둡게 바꾸는 CSS
    st.markdown("""
    <style>
    .stApp, [data-testid="stHeader"] { background-color: #0e1117; }
    [data-testid="stSidebar"] { background-color: #262730; }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp p, .stApp li, .stApp label, .stApp span,
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
        color: #fafafa !important;
    }
    [data-testid="stExpander"] details {
        background-color: #1a1c24;
        border-color: #444444;
    }
    [data-baseweb="input"], [data-baseweb="input"] input {
        background-color: #1a1c24 !important;
        color: #fafafa !important;
    }
    </style>
    """, unsafe_allow_html=True)
else:
    bg_color = "white"
    fg_color = "black"
    grid_color = "#cccccc"
    bar_color = "skyblue"
    on_color = "darkorange"
    off_color = "blue"


# -------------------------------------------
# 오른쪽 메인 : 프로젝트 제목 + 설명서(expander)
# -------------------------------------------
st.title("🚇 서울지하철 승하차 분석 대시보드")

with st.expander("📘 프로젝트 설명서 보기 (클릭해 보세요)"):
    st.markdown("""
**프로젝트 목적**
서울 열린데이터광장의 *지하철 호선별 역별 승하차 인원 정보* API를 이용해,
선택한 날짜에 어느 역이 가장 붐볐는지 한눈에 확인합니다.

**사용 방법**
1. 왼쪽 사이드바의 달력에서 날짜를 선택합니다.
2. 해당 날짜의 데이터를 API로 불러와 자동으로 분석합니다.

**분석 내용**
- 데이터 기본 정보 : 수집된 역/노선 수, 결측치, 중복 행
- 총승객수(승차 + 하차) 최대 · 최소 · 평균
- 역명 기준 총승객수 상위 3개 역
- 역명(호선명) 기준 상위 10개 항목 그래프 (막대: 총승객수 / 선: 승차·하차)

**사용 기술** : Python, Streamlit, Pandas, Matplotlib, Requests

---
📄 설치 방법, 실행 방법, 배포 방법 등 자세한 내용은 **README.md** 파일을 참고하세요.
""")

st.divider()


# -------------------------------------------
# 내용
# -------------------------------------------
if 인증키 is None:
    st.error(".env 파일에 seoulkey가 없습니다. 인증키를 확인해주세요.")
    st.stop()

with st.spinner("데이터를 불러오는 중입니다..."):
    df = load_data(use_ymd)

if df is None:
    st.warning(f"{formatted_date} 데이터가 없습니다. 다른 날짜를 선택해주세요.")
    st.stop()

df["총승객수"] = df["GTON_TNOPE"] + df["GTOFF_TNOPE"]

# [데이터 기본 정보]
st.subheader(f"📊 [{formatted_date}] 데이터 기본 정보")
c1, c2, c3 = st.columns(3)
c1.metric("총 수집된 역/노선 수", f"{len(df):,} 개")
c2.metric("결측치", f"{df.isnull().sum().sum():,} 개")
c3.metric("중복 행", f"{df.duplicated().sum():,} 개")

# [총승객수 통계 요약]
st.subheader("👥 총승객수 통계 요약")
c1, c2, c3 = st.columns(3)
c1.metric("최대 총승객수", f"{df['총승객수'].max():,.0f} 명")
c2.metric("최소 총승객수", f"{df['총승객수'].min():,.0f} 명")
c3.metric("평균 총승객수", f"{df['총승객수'].mean():,.0f} 명")

# [역명별 총승객수 상위 3개 역]
st.subheader("🏆 역명별 총승객수 상위 3개 역")
top3 = df.groupby("SBWY_STNS_NM")["총승객수"].sum().sort_values(ascending=False).head(3)
medals = ["🥇", "🥈", "🥉"]
cols = st.columns(3)
for rank, (station, total) in enumerate(top3.items()):
    cols[rank].metric(f"{medals[rank]} {rank + 1}위", station, f"{total:,.0f}명", delta_color="off")

# [역명(호선명) 기준 상위 10개 그래프]
st.subheader("📈 역명(호선명) 기준 승하차 인원 상위 10개 항목")
df["역명(호선명)"] = df["SBWY_STNS_NM"] + "(" + df["SBWY_ROUT_LN_NM"] + ")"
grouped = df.groupby("역명(호선명)", as_index=False)[["GTON_TNOPE", "GTOFF_TNOPE", "총승객수"]].sum()
top10 = grouped.sort_values(by="총승객수", ascending=False).head(10)

fig, ax1 = plt.subplots(figsize=(14, 7))
fig.patch.set_facecolor(bg_color)
ax1.set_facecolor(bg_color)

x = np.arange(len(top10))
ax1.bar(x, top10["총승객수"], width=0.8, color=bar_color, label="총승객수")
ax1.set_ylabel("총승객수", color=fg_color)
ax1.yaxis.grid(True, color=grid_color)

ax2 = ax1.twinx()
ax2.plot(x, top10["GTON_TNOPE"], marker="o", color=on_color, label="승차총승객수")
ax2.plot(x, top10["GTOFF_TNOPE"], marker="s", color=off_color, label="하차총승객수")
ax2.set_ylabel("승하차 승객수", color=fg_color)
ax2.set_yticks(np.arange(0, 140001, 20000))
ax2.set_ylim(0, 140000)

ax1.set_xticks(x)
ax1.set_xticklabels(top10["역명(호선명)"], rotation=45, ha="right")

# 눈금 글자와 테두리 색을 모드에 맞추기
for ax in (ax1, ax2):
    ax.tick_params(colors=fg_color)
    for spine in ax.spines.values():
        spine.set_color(fg_color)

handles1, labels1 = ax1.get_legend_handles_labels()
handles2, labels2 = ax2.get_legend_handles_labels()
legend = ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper right",
                    facecolor=bg_color, edgecolor=grid_color)
for text in legend.get_texts():
    text.set_color(fg_color)

plt.title(f"[{formatted_date}] 지하철 역명(호선명) 기준 승하차 인원 상위 10개 항목", color=fg_color)
plt.tight_layout()
st.pyplot(fig)

# 상위 10개 표
with st.expander("📋 상위 10개 데이터 표 보기"):
    show = top10.rename(columns={"GTON_TNOPE": "승차총승객수", "GTOFF_TNOPE": "하차총승객수"})
    st.dataframe(show.reset_index(drop=True), use_container_width=True)