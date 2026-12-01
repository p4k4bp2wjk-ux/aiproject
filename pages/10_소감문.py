
import streamlit as st
from openai import OpenAI
from openai import OpenAIError
from datetime import datetime

# =====================================
# 1. 페이지 설정
# =====================================

st.set_page_config(
    page_title="교육 소감문 작성 도우미",
    page_icon="📝",
    layout="centered"
)

# =====================================
# 2. 디자인
# =====================================

st.markdown("""
<style>
.stApp {
    background-color: #F0F8FF;
}

h1, h2, h3 {
    color: #4A90C2;
}

.stButton > button {
    background-color: #87CEEB;
    color: white;
    border-radius: 12px;
    border: none;
    font-weight: bold;
    padding: 10px;
}

.stButton > button:hover {
    background-color: #5DADE2;
    color: white;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    border-radius: 10px;
}

div[data-testid="stNumberInput"] input {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

# =====================================
# 3. 제목
# =====================================

st.title("📝 교육 소감문 작성 도우미")

st.write("""
교육에서 배운 내용과 느낀 점을 간단하게 입력해 보세요.
선택한 단어를 활용해 GPT가 자연스러운 소감문을 작성해 줍니다!
""")

st.divider()

# =====================================
# 4. 교육 정보 입력
# =====================================

st.subheader("📚 교육 정보")

education = st.text_input(
    "어떤 교육을 받았나요?",
    placeholder="예: 인공지능 윤리 교육"
)

target_length = st.number_input(
    "원하는 소감문 글자 수 (공백 포함)",
    min_value=100,
    max_value=3000,
    value=500,
    step=50
)

simple_feeling = st.text_area(
    "교육을 받고 느낀 점을 간단하게 적어 주세요.",
    placeholder="예: 인공지능을 사용할 때 개인정보를 보호해야 한다는 점이 기억에 남았다.",
    height=120
)

st.caption("간단한 소감은 한 문장만 입력해도 괜찮아요!")

# =====================================
# 5. 소감문에 사용할 단어 40개
# =====================================

word_categories = {
    "💗 감정과 느낌": {
        "벅차다": "감격이나 기쁨이 마음속에 가득 차다.",
        "뿌듯하다": "흐뭇하고 자랑스러운 느낌이 있다.",
        "감동적이다": "깊이 느껴져 마음이 움직이다.",
        "경이롭다": "놀랍고 신기하여 감탄할 만하다.",
        "여운": "어떤 일이 끝난 뒤에도 남아 있는 느낌이나 생각.",
        "신선하다": "새롭고 생기가 있다.",
        "뜻깊다": "의미나 가치가 깊다.",
        "아쉽다": "부족하거나 안타까운 마음이 있다.",
        "설레다": "마음이 가라앉지 않고 들떠서 두근거리다.",
        "감사하다": "고마운 마음이 있다."
    },

    "💡 배움과 깨달음": {
        "깨달음": "깊이 생각하여 이치나 도리를 알게 됨.",
        "성찰": "자기의 마음을 반성하고 살핌.",
        "통찰": "예리한 관찰력으로 사물을 꿰뚫어 봄.",
        "시야": "생각이나 판단이 미치는 범위.",
        "관점": "사물이나 현상을 관찰할 때의 태도나 방향.",
        "자각": "스스로 깨달아 앎.",
        "교훈": "앞으로의 행동이나 생활에 지침이 될 만한 가르침.",
        "이해": "남의 사정이나 말의 뜻을 잘 알아차림.",
        "공감": "남의 감정이나 의견에 자기 생각도 같다고 느낌.",
        "영감": "창조적이고 기발한 생각이나 자극."
    },

    "🔥 과정과 노력": {
        "도전": "어려운 일에 뛰어듦.",
        "열정": "어떤 일에 열렬한 애정을 가지고 열중하는 마음.",
        "몰입": "깊이 파고들거나 빠짐.",
        "인내": "괴로움이나 어려움을 참고 견딤.",
        "협력": "힘을 합하여 서로 도움.",
        "소통": "뜻이 서로 통하여 오해가 없음.",
        "극복": "어려움이나 고생을 꿋꿋이 이겨 냄.",
        "시행착오": "여러 번 실패를 거듭한 끝에 제대로 해냄.",
        "과정": "일이 되어 가는 경로.",
        "끈기": "쉽게 단념하지 않고 끈질기게 견디어 나가는 기운."
    },

    "🌱 성장과 다짐": {
        "성장": "내면적으로 발전하고 자라남.",
        "변화": "성질이나 상태가 바뀌어 달라짐.",
        "도약": "더 높은 단계로 발전함.",
        "밑거름": "어떤 일을 이루는 데 바탕이 되는 것.",
        "원동력": "어떤 일을 추진해 나가는 근원적인 힘.",
        "실천": "생각한 바를 실제로 행함.",
        "다짐": "마음을 굳게 정함.",
        "기대": "어떤 일이 이루어지기를 바라고 기다림.",
        "발판": "어떤 일을 하는 데 바탕이 되는 계기.",
        "지향": "어떤 목표를 향해 뜻을 둠."
    }
}

# =====================================
# 6. 단어 선택
# =====================================

st.divider()
st.subheader("🌟 소감문에 넣을 단어 선택")

st.write("""
아래 40개의 단어 중에서 소감문에 사용하고 싶은 단어를 선택해 주세요.

최소 5개, 최대 15개까지 선택할 수 있어요!
""")

# 선택된 단어 확인
selected_words = []

for category, words in word_categories.items():
    for word in words:
        key = f"word_{word}"

        if st.session_state.get(key, False):
            selected_words.append(word)

# 단어 선택 화면
for category, words in word_categories.items():

    with st.expander(category, expanded=True):

        for word, meaning in words.items():

            key = f"word_{word}"

            # 현재 선택된 단어 수 확인
            currently_selected = st.session_state.get(
                key, False
            )

            total_selected = sum(
                1
                for category_words in word_categories.values()
                for selected_word in category_words
                if st.session_state.get(
                    f"word_{selected_word}", False
                )
            )

            # 15개를 선택하면 추가 선택을 막음
            disabled = (
                not currently_selected
                and total_selected >= 15
            )

            st.checkbox(
                f"**{word}** — {meaning}",
                key=key,
                disabled=disabled
            )

# 선택 개수 다시 계산
selected_words = []

for category_words in word_categories.values():
    for word in category_words:
        if st.session_state.get(f"word_{word}", False):
            selected_words.append(word)

st.write(
    f"현재 선택한 단어: **{len(selected_words)}개 / 15개**"
)

if len(selected_words) < 5:
    st.info("단어를 최소 5개 선택해 주세요.")

if len(selected_words) >= 5:
    st.success("단어 선택이 완료되었어요!")

# =====================================
# 7. GPT 소감문 작성 함수
# =====================================

def create_essay(
    education,
    target_length,
    simple_feeling,
    selected_words
):

    client = OpenAI(
        api_key=st.secrets["gpt_api"]
    )

    selected_word_text = ", ".join(selected_words)

    prompt = f"""
너는 학생의 교육 소감문을 작성해 주는 도우미야.

아래 정보를 바탕으로 자연스럽고 진솔한 학생 소감문을 작성해 줘.

[교육 이름]
{education}

[학생이 간단히 작성한 소감]
{simple_feeling}

[반드시 사용해야 하는 단어]
{selected_word_text}

[요청 글자 수]
{target_length}자

작성 규칙:
1. 학생다운 자연스럽고 진솔한 말투로 작성해.
2. 교육에서 배운 점과 느낀 점이 잘 드러나게 해.
3. 학생이 입력한 소감을 중심으로 내용을 구성해.
4. 선택한 단어를 모두 빠짐없이 사용해.
5. 선택한 단어를 억지로 나열하지 말고 문장 속에 자연스럽게 넣어.
6. 교육 이름과 관련된 내용을 중심으로 작성해.
7. 소감문 본문만 작성해. 제목이나 설명은 넣지 마.
8. 문단은 자연스럽게 나누어도 돼.
9. 공백과 문장부호를 포함하여 정확히 {target_length}자로 작성해.
10. 글자 수를 맞추기 위해 의미 없는 문장을 반복하지 마.
"""

    response = client.responses.create(
        model="gpt-5.5",
        instructions="""
너는 교육 소감문 작성 전문가야.
학생이 입력한 경험과 생각을 바탕으로
진솔하고 자연스러운 소감문을 작성해.
학생이 말하지 않은 구체적인 경험을
사실처럼 새로 만들어 내지 마.
""",
        input=prompt,
        max_output_tokens=5000
    )

    return response.output_text.strip()


# =====================================
# 8. 소감문 생성 버튼
# =====================================

st.divider()

if st.button(
    "✨ 소감문 작성하기",
    use_container_width=True
):

    if not education.strip():
        st.warning("교육 이름을 입력해 주세요.")

    elif len(selected_words) < 5:
        st.warning("단어를 최소 5개 선택해 주세요.")

    elif len(selected_words) > 15:
        st.warning("단어는 최대 15개까지 선택할 수 있어요.")

    elif not simple_feeling.strip():
        st.warning("간단한 소감을 입력해 주세요.")

    else:

        try:

            with st.spinner(
                "GPT가 소감문을 작성하고 있어요... ✍️"
            ):

                essay = create_essay(
                    education=education,
                    target_length=int(target_length),
                    simple_feeling=simple_feeling,
                    selected_words=selected_words
                )

            # 선택 단어가 모두 포함되었는지 확인
            missing_words = [
                word
                for word in selected_words
                if word not in essay
            ]

            # 글자 수 확인
            actual_length = len(essay)

            if actual_length == int(target_length):

                if not missing_words:

                    st.session_state["final_essay"] = essay

                    st.success(
                        "소감문이 완성되었어요! 🎉"
                    )

                else:

                    st.warning(
                        "일부 선택 단어가 빠졌어요. "
                        "다시 작성해 주세요."
                    )

                    st.write(
                        "빠진 단어: "
                        + ", ".join(missing_words)
                    )

            else:

                st.warning(
                    f"GPT가 요청한 글자 수를 정확히 맞추지 못했어요. "
                    f"요청: {target_length}자 / "
                    f"실제: {actual_length}자"
                )

                st.session_state["final_essay"] = essay

        except KeyError:

            st.error(
                "Streamlit Secrets에 gpt_api가 "
                "설정되어 있는지 확인해 주세요."
            )

        except OpenAIError as e:

            st.error(
                "GPT API 요청 중 오류가 발생했어요."
            )

            st.caption(str(e))

        except Exception as e:

            st.error(
                "오류가 발생했어요. 입력 내용과 설정을 확인해 주세요."
            )

            st.caption(str(e))


# =====================================
# 9. 완성된 소감문 표시
# =====================================

if "final_essay" in st.session_state:

    st.divider()

    st.subheader("📄 완성된 소감문")

    final_essay = st.text_area(
        "소감문을 확인하고 필요한 부분을 수정해 보세요.",
        value=st.session_state["final_essay"],
        height=400,
        key="essay_editor"
    )

    # 편집한 내용 저장
    st.session_state["final_essay"] = final_essay

    # 글자 수 표시
    current_length = len(final_essay)

    st.write(
        f"현재 글자 수: **{current_length}자** "
        f"(공백 포함)"
    )

    if current_length == int(target_length):
        st.success("목표 글자 수와 일치해요!")

    else:
        st.info(
            f"목표 글자 수: {target_length}자 / "
            f"현재 글자 수: {current_length}자"
        )

    # 다운로드
    st.download_button(
        label="📥 소감문 다운로드",
        data=final_essay,
        file_name="교육_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )
