
import streamlit as st
import requests
import pandas as pd

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote


# =========================================
# 1. 페이지 설정
# =========================================
st.set_page_config(
    page_title="중곡동 날씨",
    page_icon="☁️",
    layout="wide"
)

# =========================================
# 2. 파스텔 하늘색 디자인
# =========================================
st.markdown("""
<style>
    .stApp {
        background-color: #F2FAFF;
    }

    h1, h2, h3 {
        color: #315B7D;
    }

    .weather-card {
        background: linear-gradient(
            135deg,
            #DDF2FF,
            #F5FBFF
        );
        padding: 25px;
        border-radius: 22px;
        border: 1px solid #C9E8FA;
        margin-bottom: 15px;
    }

    .weather-temp {
        font-size: 58px;
        font-weight: bold;
        color: #244E70;
    }

    .weather-small {
        color: #557B99;
        font-size: 17px;
    }

    .forecast-card {
        background-color: #E3F3FF;
        border-radius: 18px;
        padding: 18px;
        border: 1px solid #C9E8FA;
        text-align: center;
        min-height: 190px;
    }

    .forecast-time {
        font-size: 18px;
        font-weight: bold;
        color: #315B7D;
    }

    .forecast-temp {
        font-size: 28px;
        font-weight: bold;
        color: #244E70;
    }

    .umbrella-card {
        background-color: #D8F0FF;
        border-radius: 18px;
        padding: 20px;
        color: #244E70;
        border: 1px solid #B9E2FA;
    }
</style>
""", unsafe_allow_html=True)


# =========================================
# 3. 기본 정보
# =========================================
st.title("☁️ 중곡동 오늘의 날씨")
st.caption("기상청 API로 확인하는 우리 동네 날씨")

LOCATION = "서울특별시 광진구 중곡동"

# 중곡동 주변 기상청 격자 좌표
# nx, ny는 위도·경도가 아닌 기상청 격자 좌표
NX = 62
NY = 127

KST = ZoneInfo("Asia/Seoul")

now = datetime.now(KST)
today = now.date()


# =========================================
# 4. API 키 가져오기
# =========================================
try:
    # Streamlit Cloud의 Settings > Secrets에 저장한 키
    # kma_api = "발급받은 일반 인증키"
    service_key = st.secrets["kma_api"]

    # URL 인코딩된 키를 한 번 디코딩
    service_key = unquote(str(service_key).strip())

except Exception:
    st.error(
        "API 키를 찾을 수 없어. "
        "Streamlit Cloud의 Secrets에 "
        "kma_api가 등록되어 있는지 확인해 줘."
    )
    st.stop()


# =========================================
# 5. 기상청 API 주소
# =========================================
API_BASE = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

CURRENT_URL = (
    API_BASE + "/getUltraSrtNcst"
)

FORECAST_URL = (
    API_BASE + "/getVilageFcst"
)


# =========================================
# 6. API 요청 함수
# =========================================
def request_kma(url, params):
    """
    기상청 API에 요청하고 JSON 응답을 반환한다.
    """

    params["serviceKey"] = service_key
    params["dataType"] = "JSON"
    params["numOfRows"] = 1000
    params["pageNo"] = 1
    params["nx"] = NX
    params["ny"] = NY

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    header = data.get("response", {}).get(
        "header", {}
    )

    result_code = header.get("resultCode")

    if result_code != "00":
        result_msg = header.get(
            "resultMsg",
            "기상청 API 오류"
        )

        raise ValueError(
            f"기상청 응답 오류: {result_code} / {result_msg}"
        )

    body = data.get("response", {}).get(
        "body", {}
    )

    items = body.get(
        "items", {}
    ).get(
        "item", []
    )

    return items


# =========================================
# 7. 현재 기온 API
# =========================================
def get_current_temperature():
    """
    초단기실황에서 현재 기온(T1H)을 가져온다.
    """

    current_time = datetime.now(KST)

    # 초단기실황은 정시 기준
    # 매시 10분 이후에 해당 정시 자료를 요청
    if current_time.minute < 10:
        current_time -= timedelta(hours=1)

    base_date = current_time.strftime("%Y%m%d")
    base_time = current_time.strftime("%H00")

    params = {
        "base_date": base_date,
        "base_time": base_time
    }

    items = request_kma(
        CURRENT_URL,
        params
    )

    for item in items:
        if item.get("category") == "T1H":
            return float(item["obsrValue"])

    return None


# =========================================
# 8. 단기예보 API
# =========================================
def get_latest_forecast_base_time():
    """
    단기예보 발표시각 중 가장 최근 발표시각을 찾는다.

    발표시각:
    02, 05, 08, 11, 14, 17, 20, 23시
    """

    current_time = datetime.now(KST)

    # 발표 후 자료가 제공될 때까지 약간의 여유를 둔다.
    available_time = current_time - timedelta(
        minutes=10
    )

    forecast_hours = [
        2, 5, 8, 11, 14, 17, 20, 23
    ]

    for hour in reversed(forecast_hours):
        if available_time.hour >= hour:
            base_date = available_time.strftime(
                "%Y%m%d"
            )

            base_time = f"{hour:02d}00"

            return base_date, base_time

    # 새벽 2시 이전이면 전날 23시 자료
    previous_day = available_time - timedelta(
        days=1
    )

    return (
        previous_day.strftime("%Y%m%d"),
        "2300"
    )


@st.cache_data(ttl=1800)
def get_forecast(base_date, base_time):
    """
    단기예보에서 3일간의 예보를 가져온다.
    """

    params = {
        "base_date": base_date,
        "base_time": base_time
    }

    items = request_kma(
        FORECAST_URL,
        params
    )

    return pd.DataFrame(items)


# =========================================
# 9. 날씨 코드 설명
# =========================================
def get_weather_text(sky, pty):
    """
    하늘상태와 강수형태를 한글로 변환한다.
    """

    sky = str(sky)
    pty = str(pty)

    # 강수형태가 우선
    precipitation = {
        "1": "비",
        "2": "비/눈",
        "3": "눈",
        "4": "소나기",
        "5": "빗방울",
        "6": "빗방울/눈날림",
        "7": "눈날림"
    }

    if pty in precipitation:
        return precipitation[pty]

    sky_text = {
        "1": "맑음",
        "3": "구름 많음",
        "4": "흐림"
    }

    return sky_text.get(
        sky,
        "날씨 정보 확인 중"
    )


def get_weather_emoji(weather):
    """
    날씨에 어울리는 이모지를 반환한다.
    """

    if "비" in weather or "소나기" in weather:
        return "🌧️"

    if "눈" in weather:
        return "❄️"

    if weather == "맑음":
        return "☀️"

    if weather == "구름 많음":
        return "⛅"

    if weather == "흐림":
        return "☁️"

    return "🌤️"


# =========================================
# 10. 예보 데이터 정리
# =========================================
def prepare_forecast(df):
    """
    기상청 예보 데이터를 날짜와 시간별로 정리한다.
    """

    if df.empty:
        return {}

    df = df.copy()

    # 날짜와 시간을 문자열로 통일
    df["fcstDate"] = df["fcstDate"].astype(str)
    df["fcstTime"] = df["fcstTime"].astype(str)
    df["category"] = df["category"].astype(str)

    # 날짜/시간별 예보를 딕셔너리로 정리
    forecast_dict = {}

    for _, row in df.iterrows():

        date_key = row["fcstDate"]
        time_key = row["fcstTime"]
        category = row["category"]
        value = row["fcstValue"]

        key = (
            date_key,
            time_key
        )

        if key not in forecast_dict:
            forecast_dict[key] = {}

        forecast_dict[key][category] = value

    return forecast_dict


def get_forecast_value(
    forecast_dict,
    date_key,
    time_key,
    category,
    default=None
):
    """
    특정 날짜, 시간, 예보 항목의 값을 가져온다.
    """

    data = forecast_dict.get(
        (date_key, time_key),
        {}
    )

    return data.get(
        category,
        default
    )


# =========================================
# 11. 오늘 최고/최저 기온
# =========================================
def get_today_high_low(df):
    """
    오늘의 TMX(최고기온), TMN(최저기온)을 찾는다.
    """

    today_key = today.strftime("%Y%m%d")

    today_data = df[
        df["fcstDate"].astype(str) == today_key
    ]

    high_values = today_data[
        today_data["category"] == "TMX"
    ]["fcstValue"]

    low_values = today_data[
        today_data["category"] == "TMN"
    ]["fcstValue"]

    high = None
    low = None

    if not high_values.empty:
        try:
            high = float(high_values.iloc[0])
        except ValueError:
            pass

    if not low_values.empty:
        try:
            low = float(low_values.iloc[0])
        except ValueError:
            pass

    return high, low


# =========================================
# 12. 날씨 데이터 불러오기
# =========================================
try:
    with st.spinner("중곡동 날씨를 불러오는 중..."):

        current_temp = get_current_temperature()

        base_date, base_time = (
            get_latest_forecast_base_time()
        )

        forecast_df = get_forecast(
            base_date,
            base_time
        )

except Exception as e:
    st.error(
        "날씨 데이터를 불러오지 못했어."
    )

    st.info(
        "API 키가 올바른지, "
        "기상청 API 활용 신청이 승인되었는지 확인해 줘."
    )

    st.code(str(e))
    st.stop()


# =========================================
# 13. 예보 데이터 정리
# =========================================
forecast_dict = prepare_forecast(
    forecast_df
)

today_high, today_low = get_today_high_low(
    forecast_df
)


# =========================================
# 14. 오늘 날씨 크게 표시
# =========================================
st.markdown(
    f"""
    <div class="weather-card">
        <div class="weather-small">
            📍 {LOCATION}
        </div>
        <div class="weather-temp">
            {"현재 " + str(round(current_temp, 1)) + "°C"
             if current_temp is not None
             else "현재 기온 확인 중"}
        </div>
        <div class="weather-small">
            오늘 최고 기온:
            {"+" + str(round(today_high, 1)) + "°C"
             if today_high is not None
             else "확인 중"}
            &nbsp;&nbsp; | &nbsp;&nbsp;
            오늘 최저 기온:
            {str(round(today_low, 1)) + "°C"
             if today_low is not None
             else "확인 중"}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# =========================================
# 15. 아침·정오·저녁 3일 예보
# =========================================
st.subheader("📅 앞으로 3일간의 날씨")

forecast_times = {
    "아침": "0800",
    "정오": "1200",
    "저녁": "1800"
}

forecast_dates = [
    today + timedelta(days=i)
    for i in range(3)
]

umbrella_needed = False
today_pop_values = []

for day_index, forecast_date in enumerate(
    forecast_dates
):

    date_key = forecast_date.strftime(
        "%Y%m%d"
    )

    day_label = forecast_date.strftime(
        "%m월 %d일"
    )

    if day_index == 0:
        day_label += " (오늘)"

    elif day_index == 1:
        day_label += " (내일)"

    else:
        day_label += " (모레)"

    st.markdown(
        f"### {day_label}"
    )

    cols = st.columns(3)

    for col, (time_label, time_key) in zip(
        cols,
        forecast_times.items()
    ):

        temp = get_forecast_value(
            forecast_dict,
            date_key,
            time_key,
            "TMP"
        )

        sky = get_forecast_value(
            forecast_dict,
            date_key,
            time_key,
            "SKY",
            "1"
        )

        pty = get_forecast_value(
            forecast_dict,
            date_key,
            time_key,
            "PTY",
            "0"
        )

        pop = get_forecast_value(
            forecast_dict,
            date_key,
            time_key,
            "POP",
            "0"
        )

        weather = get_weather_text(
            sky,
            pty
        )

        emoji = get_weather_emoji(
            weather
        )

        try:
            temp_text = (
                f"{float(temp):.1f}°C"
            )
        except (ValueError, TypeError):
            temp_text = "정보 없음"

        try:
            pop_value = float(pop)
        except (ValueError, TypeError):
            pop_value = 0

        # 오늘 강수확률 기록
        if day_index == 0:
            today_pop_values.append(
                pop_value
            )

            # 강수확률 40% 이상이면 우산 추천
            if pop_value >= 40:
                umbrella_needed = True

        # 강수형태가 비/눈이면 우산 필요
        if str(pty) != "0":
            if day_index == 0:
                umbrella_needed = True

        with col:
            st.markdown(
                f"""
                <div class="forecast-card">
                    <div class="forecast-time">
                        {time_label}
                    </div>
                    <div style="font-size:42px;">
                        {emoji}
                    </div>
                    <div class="forecast-temp">
                        {temp_text}
                    </div>
                    <div style="color:#557B99;">
                        {weather}
                    </div>
                    <div style="color:#557B99;">
                        강수확률 {pop_value:.0f}%
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")


# =========================================
# 16. 오늘 우산 챙길지 안내
# =========================================
st.subheader("☂️ 오늘 우산 챙길까?")

if umbrella_needed:

    st.markdown(
        """
        <div class="umbrella-card">
            <h3>🌧️ 우산 챙기기를 추천해!</h3>
            오늘 비 또는 눈이 올 가능성이 있어.
            외출할 때 작은 우산을 챙겨 보자!
        </div>
        """,
        unsafe_allow_html=True
    )

elif today_pop_values and max(today_pop_values) >= 20:

    st.markdown(
        """
        <div class="umbrella-card">
            <h3>🌦️ 우산을 챙기면 좋아!</h3>
            오늘 강수 가능성이 조금 있어.
            날씨를 한 번 더 확인해 보자.
        </div>
        """,
        unsafe_allow_html=True
    )

else:

    st.markdown(
        """
        <div class="umbrella-card">
            <h3>☀️ 우산은 꼭 필요하지 않을 것 같아!</h3>
            오늘 예보에서는 강수 가능성이 낮아.
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================
# 17. 데이터 출처
# =========================================
st.divider()

st.caption(
    "🌤️ 데이터 출처: 기상청 단기예보 조회서비스"
)

st.caption(
    "예보는 발표 시각 및 기상 상황에 따라 "
    "변경될 수 있어."
)

st.caption(
    "기상청 API의 읍·면·동 격자 예보를 사용하며, "
    "현재 기온은 초단기실황 자료를 이용해."
)

