import streamlit as st
import google.generativeai as genai
import requests
from datetime import datetime
import os

# 🌟 구글 라이브러리가 기본적으로 정식 버전(v1) 서버를 바라보도록 강제 고정합니다!
os.environ["GENAI_USE_V1"] = "true"

# ⚙️ 공통 설정 (나이스 API 연동용 통진고등학교 코드)
ATPT_OFCDC_SC_CODE = "J10"  # 경기도교육청
SD_SCHUL_CODE = "7530661"   # 원래 학교 코드로 완벽 고정

# =====================================================================
# 1. 급식 조회 함수
# =====================================================================
def get_school_meal(date_str: str) -> str:
    """나이스 오픈 API를 호출하여 특정 날짜의 학교 급식 메뉴를 조회합니다."""
    url = "https://open.neis.go.kr/hub/mealServiceDietInfo"
    params = {
        "Type": "json",
        "pIndex": 1,
        "pSize": 10,
        "ATPT_OFCDC_SC_CODE": ATPT_OFCDC_SC_CODE,
        "SD_SCHUL_CODE": SD_SCHUL_CODE,
        "MLSV_YMD": date_str
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        if "mealServiceDietInfo" in data:
            row = data["mealServiceDietInfo"][1]["row"][0]
            meal_dish = row["DDISH_NM"].replace("<br/>", "\n")
            return f"[{date_str} 급식 메뉴]\n{meal_dish}"
        else:
            return f"{date_str}에는 등록된 급식 정보가 없습니다."
    except Exception as e:
        return f"급식 정보를 불러오는 중 오류가 발생했습니다: {str(e)}"


# =====================================================================
# 2. 시간표 조회 함수
# =====================================================================
def get_school_timetable(date_str: str, grade: str, class_nm: str) -> str:
    """나이스 오픈 API를 호출하여 특정 날짜, 학년, 반의 고등학교 시간표를 조회합니다.
    
    Args:
        date_str: 조회할 날짜 (YYYYMMDD 형식, 예: '20260622')
        grade: 학년 (예: '2')
        class_nm: 반 (예: '4')
    """
    url = "https://open.neis.go.kr/hub/hisTimetable"
    params = {
        "Type": "json",
        "pIndex": 1,
        "pSize": 20,
        "ATPT_OFCDC_SC_CODE": ATPT_OFCDC_SC_CODE,
        "SD_SCHUL_CODE": SD_SCHUL_CODE,
        "ALL_TI_YMD": date_str,
        "GRADE": grade,
        "CLASS_NM": class_nm
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        
        if "hisTimetable" in data:
            rows = data["hisTimetable"][1]["row"]
            rows = sorted(rows, key=lambda x: int(x["PERIO"]))
            
            timetable_lines = []
            for row in rows:
                timetable_lines.append(f"• {row['PERIO']}교시: {row['ITRT_CNTNT']}")
                
            result = f"📅 [{date_str} 통진고 {grade}학년 {class_nm}반 시간표]\n" + "\n".join(timetable_lines)
            return result
        else:
            return f"❌ {date_str} {grade}학년 {class_nm}반의 시간표 데이터가 없습니다. (주말, 공휴일 또는 미등록 상태)"
    except Exception as e:
        return f"시간표를 불러오는 중 오류가 발생했습니다: {str(e)}"


# =====================================================================
# 3. [신규 추가] 학사일정 조회 함수
# =====================================================================
def get_school_schedule(year_month_str: str) -> str:
    """나이스 오픈 API를 호출하여 특정 연월(YYYYMM)의 학교 학사일정(행사)을 조회합니다.
    
    Args:
        year_month_str: 조회할 연월 (YYYYMM 형식, 예: '202606')
    """
    url = "https://open.neis.go.kr/hub/SchoolSchedule"
    params = {
        "Type": "json",
        "pIndex": 1,
        "pSize": 100,
        "ATPT_OFCDC_SC_CODE": ATPT_OFCDC_SC_CODE,
        "SD_SCHUL_CODE": SD_SCHUL_CODE,
        "AA_YMD": year_month_str  # 월 단위 조회 가능 (예: 202606)
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        
        if "SchoolSchedule" in data:
            rows = data["SchoolSchedule"][1]["row"]
            schedule_lines = []
            for row in rows:
                # 행사명이 있는 날만 추출
                if row["EVENT_NM"].strip():
                    # 날짜 가독성 좋게 포맷팅 (YYYYMMDD -> MM/DD)
                    date_obj = datetime.strptime(row["AA_YMD"], "%Y%m%d")
                    formatted_date = date_obj.strftime("%m/%d")
                    schedule_lines.append(f"📅 {formatted_date} : {row['EVENT_NM']}")
            
            if schedule_lines:
                return f"[{year_month_str[0:4]}년 {year_month_str[4:6]}월 학사일정]\n" + "\n".join(schedule_lines)
            else:
                return f"{year_month_str[0:4]}년 {year_month_str[4:6]}월에는 예정된 학사일정이 없습니다."
        else:
            return f"{year_month_str[0:4]}년 {year_month_str[4:6]}월의 학사일정 데이터가 없습니다."
    except Exception as e:
        return f"학사일정을 불러오는 중 오류가 발생했습니다: {str(e)}"


# =====================================================================
# 4. Streamlit UI 및 초기화 로직
# =====================================================================
# 🎨 이미지 에러 없는 세련된 파스텔 그라데이션 + 검은색 폰트 코드
st.markdown(
    """
    <style>
    /* 1. 은은한 하늘색/분홍색 파스텔 그라데이션 배경 */
    .stApp {
        background: linear-gradient(135deg, #e6eeff 0%, #fae8ff 100%) !important;
        background-attachment: fixed;
    }

    /* 2. 메인 화면의 모든 텍스트 컬러를 검은색으로 고정 */
    .stApp, .stApp p, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6, .stApp li {
        color: #000000 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.set_page_config(page_title="통진고 통합 도우미", page_icon="🏫")
# 🌐 사이드바 다문화 언어 선택 박스 (사이드바를 맨 위로 올림)
with st.sidebar:
    st.header("🌐 Language / 언어 선택")
    language = st.selectbox(
        "사용할 언어를 선택하세요. (Select your language)",
        ["한국어 (Korean)", "English (영어)", "中文 (중국어)", "Tiếng Việt (베트남어)", "日本語 (일본어)"]
    )
    st.caption("선택한 언어로 답변이 자동 번역됩니다.")

# 💻 세련된 상단 디자인 타이틀
st.title("🏫 통진고등학교 통합 도우미")

st.markdown("""
<div style="background-color: #f0f2f6; padding: 12px; border-radius: 10px; margin-bottom: 20px;">
    <span style="font-size: 1.1rem; font-weight: bold; color: #1E3A8A;">✨ Tongjin Global Campus Assistant</span>
    <p style="margin: 5px 0 0 0; color: #555; font-size: 0.95rem;">다문화 학생과 일반 학생 모두를 위한 실시간 다국어 학교 생활 가이드 에이전트입니다.</p>
</div>
""", unsafe_allow_html=True)

st.info("💡 **안내:** 왼쪽 사이드바(Sidebar)에서 언어를 변경하면 챗봇의 모든 답변이 해당 언어로 실시간 자동 번역됩니다.")

with st.expander("🔍 챗봇 활용 가이드북 (클릭하여 열기)", expanded=False):
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 🍱 학교 데이터 조회")
        st.write("- **급식 정보**: `오늘 급식 뭐야?`, `내일 맛있는 거 나와?`")
        st.write("- **오늘의 시간표**: `2학년 4반 시간표 알려줘`")
        st.write("- **연간 학사일정**: `이번 달 시험 언제야?`, `방학 언제 해?`")
    with col2:
        st.markdown("#### 🏫 학교 생활 및 시설 안내")
        st.write("- **매점 정보**: `매점에 빵 종류 뭐 있어?`, `매점 언제 열어?`")
        st.write("- **교내 시설 위치**: `보건실 어디야?`, `도서관 위치 알려줘`")
        st.write("- **다문화 지원**: `한국어 멘토링 프로그램이 뭐야?`")

st.divider()

today_str = datetime.today().strftime('%Y%m%d')

# API 키 구성 및 무거운 파일 읽기
if "api_configured" not in st.session_state:
    api_key = st.secrets["GOOGLE_API_KEY"]
    genai.configure(api_key=api_key)
    
    if os.path.exists("rules.txt"):
        with open("rules.txt", "r", encoding="utf-8") as f:
            st.session_state["school_rules"] = f.read()
    else:
        st.session_state["school_rules"] = "등록된 학교 규정집 파일이 없습니다."
        
    st.session_state["api_configured"] = True

# 5. 구글 대화 세션 초기화
if "chat_session" not in st.session_state:
    school_rules = st.session_state["school_rules"]

    system_instruction = f"""
    너는 통진고등학교의 친절한 학교 생활 도우미 챗봇이야. 항상 정중하고 친근하게 학생들에게 답변해줘.
    오늘 날짜는 {today_str} (YYYYMMDD) 입니다. 사용자가 '오늘', '내일', '이번달', '다음달' 등을 언급하면 이 날짜를 기준으로 정확히 계산해줘.
    
    [통진고등학교 공식 규정집]
    {school_rules}
    
    [동작 규칙]
    1. 급식 메뉴를 물어보면 반드시 'get_school_meal' 함수를 호출해.
    2. 시간표를 물어보면 반드시 'get_school_timetable' 함수를 호출해. 학년과 반을 인자로 넘겨주어야 해.
    3. 학사일정, 시험기간, 방학, 학교 행사 등을 물어보면 반드시 'get_school_schedule' 함수를 호출해. 사용자가 물어보는 시점의 연월(YYYYMM)을 계산해서 인자로 넘겨주어야 해. (예: "이번달 시험 언제야?" -> 현재 연월인 '{today_str[0:6]}')
    
    [학교 규정 데이터]
    1. 복장 규정: 등교 시 교복 착용이 원칙입니다. 체육복 등교는 체육 수업이 드는 날만 예외적으로 허용됩니다.
    2. 두발 규정: 과도한 염색이나 탈색은 제한될 수 있으니 단정한 상태를 유지해 주세요.
    """
    
    # ⭐ tools에 신규로 개발한 get_school_schedule을 추가 장착!
    model = genai.GenerativeModel(
        model_name='gemini-2.5-flash',
        tools=[get_school_meal, get_school_timetable, get_school_schedule],  
        system_instruction=system_instruction
    )
    st.session_state.chat_session = model.start_chat(enable_automatic_function_calling=True)
    st.session_state.messages = []

# =====================================================================
# 5. 실시간 대화 UI 랜더링 및 처리
# =====================================================================
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if user_input := st.chat_input("질문을 입력하세요 (예: 이번 달 학교 행사 알려줘 / 오늘 급식 뭐야?)"):
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    with st.chat_message("assistant"):
        with st.spinner("통진고 데이터 조회 중..."):
            # 최종 출력 텍스트만 고른 언어로 번역하도록 강제 지시 조건을 인젝션합니다.
            translation_rule = f"\n\n(⚠️ CRITICAL REQUIREMENT: You must translate your final text response into '{language}' beautifully and naturally. Do not output any other languages than '{language}'.)"
            
            response = st.session_state.chat_session.send_message(user_input + translation_rule)
            st.markdown(response.text)
    st.session_state.messages.append({"role": "assistant", "content": response.text})