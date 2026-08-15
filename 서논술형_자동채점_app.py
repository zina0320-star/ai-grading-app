# app.py
import streamlit as st
import re

st.set_page_config(
    page_title="서·논술형 자동 채점",
    page_icon="📝",
    layout="wide"
)

st.title("📝 2회 정기시험 서·논술형 답안 작성 연습")
st.caption("1~3세트 자동 채점 및 피드백")


def normalize(text):
    if not text:
        return ""
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def contains_any(text, expressions):
    text = normalize(text)
    return any(normalize(x) in text for x in expressions)


def contains_all_groups(text, groups):
    return all(contains_any(text, group) for group in groups)


def result_box(correct, reason, score=None):
    if correct:
        st.success(f"정답 ✓ {reason}")
    else:
        st.error(f"확인 필요 ✗ {reason}")

    if score is not None:
        st.write(f"**점수: {score}점**")


METHOD_ALIASES = {
    "정의": ["정의"],
    "예시": ["예시", "예"],
    "인과": ["인과", "원인과 결과"],
    "분석": ["분석"],
    "비교와 대조": ["비교와 대조", "비교·대조", "비교 대조"],
    "분류와 구분": ["분류와 구분", "분류·구분", "분류 구분"]
}


def normalize_method(method):
    method = normalize(method)
    for canonical, aliases in METHOD_ALIASES.items():
        if any(normalize(alias) == method for alias in aliases):
            return canonical
    return method


def detect_definition(text):
    markers = ["란", "이란", "말한다", "의미한다", "뜻한다", "전기 현상"]
    return contains_any(text, markers)


def detect_example(text):
    markers = ["예를 들어", "예로", "대표적으로", "예에는", "등이 있다", "대표적인 예"]
    return contains_any(text, markers)


def detect_cause(text):
    markers = ["때문에", "따라서", "그러므로", "그 결과", "로 인해", "으로 인해", "해서", "하므로"]
    return contains_any(text, markers)


def detect_analysis(text):
    markers = ["이루어져", "구성되어", "구성된다", "요소", "부분으로", "구성 요소"]
    return contains_any(text, markers)


def detect_comparison(text):
    markers = ["반면", "달리", "보다", "하지만", "그러나", "공통점", "차이점", "둘 다", "한편"]
    return contains_any(text, markers)


def detect_classification(text):
    markers = ["에 따라", "나뉜다", "나눌 수", "분류", "구분", "종류로", "기준으로", "묶을 수"]
    return contains_any(text, markers)


METHOD_DETECTORS = {
    "정의": detect_definition,
    "예시": detect_example,
    "인과": detect_cause,
    "분석": detect_analysis,
    "비교와 대조": detect_comparison,
    "분류와 구분": detect_classification
}


def check_method(text, selected_method):
    selected_method = normalize_method(selected_method)
    if selected_method not in METHOD_DETECTORS:
        return False
    return METHOD_DETECTORS[selected_method](text)


SET1_Q1 = {
    "㉠": {
        "groups": [["쉬운", "어렵지 않은", "큰 노력을 들일 필요가 없는", "큰 노력이 필요하지 않은"]],
        "wrong": ["어려운 과제", "도전적인 과제"]
    },
    "㉡": {
        "groups": [["혼자", "혼자서", "다른 사람 없이"], ["집중", "연습"]],
        "wrong": ["다른 사람과 함께", "공부 모임을 만들어", "함께 공부"]
    },
    "㉢": {
        "groups": [["사회적 억제"]],
        "wrong": ["사회적 촉진"]
    }
}


SET2_Q1 = {
    "㉠": {
        "groups": [["고인 물", "고여 있는 물", "고여있는 물", "머물러 있는 물"]],
        "wrong": ["흐르는 물"]
    },
    "㉡": {
        "groups": [["전하"], ["이동하지", "움직이지", "머물", "정지"]],
        "wrong": ["전하가 이동한다", "전하가 흐른다"]
    },
    "㉢": {
        "groups": [["위험하지", "위험성이 낮", "피해가 없", "별 피해가 없"]],
        "wrong": ["위험하다", "위험성이 높", "감전 위험이 크"]
    }
}


SET3_Q1 = {
    "㉠": {
        "groups": [["로봇"], ["완벽", "실수 없이"]],
        "wrong": ["인간 선수", "인간 피겨 선수"]
    },
    "㉡": {
        "reason": ["감정을 느끼지", "감정이 없", "철학이 없", "독자적인 철학", "이야기가 없"],
        "conclusion": ["예술로 보기 어렵", "예술이라고 보기 어렵", "예술이 아니"],
        "wrong": ["감정이 있기 때문에", "독자적인 철학이 있기 때문에"]
    },
    "㉢": {
        "groups": [["미술계에 변화", "미술계의 변화", "예술의 범주를 확장", "예술의 영역을 넓", "상징적 가치"]],
        "wrong": ["가치가 없다", "아무 가치가 없다"]
    }
}


def grade_simple_answer(answer, criterion):
    answer = normalize(answer)

    if contains_any(answer, criterion.get("wrong", [])):
        return False, "반대 개념 또는 잘못된 방향의 내용이 포함되어 있습니다."

    if contains_all_groups(answer, criterion["groups"]):
        return True, "필수 의미가 포함되어 있습니다."

    return False, "정답에 필요한 핵심 의미가 부족합니다."


def grade_set3_q1_2(answer):
    answer = normalize(answer)
    c = SET3_Q1["㉡"]

    if contains_any(answer, c["wrong"]):
        return False, "AI 예술의 특성을 반대로 설명했습니다."

    reason_ok = contains_any(answer, c["reason"])
    conclusion_ok = contains_any(answer, c["conclusion"])

    if reason_ok and conclusion_ok:
        return True, "근거와 '예술로 보기 어렵다'는 결론이 모두 드러납니다."

    if not reason_ok:
        return False, "예술로 보기 어려운 이유가 제시되지 않았습니다."

    return False, "'예술로 보기 어렵다'는 결론 방향이 명확하지 않습니다."


def validate_set1_content(text):
    allowed = ["쉬운", "어려운", "도전", "커피숍", "도서관", "공부 모임", "함께", "혼자", "집중", "연습", "익숙"]
    return contains_any(text, allowed)


def validate_set2_content(text):
    allowed = ["정전기", "전하", "전압", "흐르는 물", "고인 물", "고여", "이동하지", "머물", "위험하지", "피해"]
    return contains_any(text, allowed)


def validate_set3_content(text):
    allowed = ["인공 지능", "ai", "에드몽 드 벨라미", "감정", "철학", "이야기", "경험", "관점", "환경", "미술계", "예술의 범주"]
    return contains_any(text, allowed)


CONTENT_VALIDATORS = {
    1: validate_set1_content,
    2: validate_set2_content,
    3: validate_set3_content
}


def semantic_method_check(set_no, text, method):
    text = normalize(text)
    method = normalize_method(method)

    if set_no == 1:
        if method == "비교와 대조":
            easy = contains_any(text, ["쉬운", "큰 노력이 필요하지"])
            hard = contains_any(text, ["어려운", "도전"])
            strategy = contains_any(text, ["함께", "혼자", "집중"])
            return easy and hard and strategy

        if method == "예시":
            return contains_any(text, ["커피숍", "도서관", "공부 모임"])

        if method == "분류와 구분":
            criterion = contains_any(text, ["난이도", "어려움"])
            categories = contains_any(text, ["쉬운"]) and contains_any(text, ["어려운", "도전"])
            return criterion and categories

    if set_no == 2:
        if method == "정의":
            return (
                contains_any(text, ["정전기"])
                and contains_any(text, ["전하"])
                and contains_any(text, ["정지", "변화하지", "머물"])
            )

        if method == "비교와 대조":
            normal = contains_any(text, ["실생활 전기", "평소 사용하는 전기", "흐르는 물"])
            static = contains_any(text, ["정전기", "고인 물", "고여"])
            return normal and static

        if method == "인과":
            cause = contains_any(text, ["전하"]) and contains_any(text, ["이동하지", "머물", "정지"])
            effect = contains_any(text, ["위험하지", "피해가 없", "별 피해"])
            return cause and effect

    if set_no == 3:
        if method == "예시":
            return contains_any(text, ["에드몽 드 벨라미"])

        if method == "비교와 대조":
            human = contains_any(text, ["인간", "작가", "사람"])
            ai = contains_any(text, ["인공 지능", "ai"])
            difference = contains_any(text, ["감정", "철학", "이야기", "경험", "관점", "환경"])
            return human and ai and difference

    return check_method(text, method)


def grade_explanation_question(set_no, answer1, method1, answer2, method2, require_flow=False):
    feedback = []

    method1 = normalize_method(method1)
    method2 = normalize_method(method2)

    validator = CONTENT_VALIDATORS[set_no]

    content1 = validator(answer1)
    content2 = validator(answer2)

    real1 = semantic_method_check(set_no, answer1, method1)
    real2 = semantic_method_check(set_no, answer2, method2)

    different = method1 != method2
    flow = True

    if require_flow:
        flow = content1 and content2

    if not content1:
        feedback.append("(1)이 지문의 핵심 내용에 기반하지 않았습니다.")
    if not content2:
        feedback.append("(2)가 지문의 핵심 내용에 기반하지 않았습니다.")
    if not real1:
        feedback.append(f"(1)의 실제 서술 방식이 '{method1}'의 특성을 충족하지 않습니다.")
    if not real2:
        feedback.append(f"(2)의 실제 서술 방식이 '{method2}'의 특성을 충족하지 않습니다.")
    if not different:
        feedback.append("(1)과 (2)에 서로 다른 설명 방법을 사용해야 합니다.")
    if require_flow and not flow:
        feedback.append("(1)과 (2)가 동일한 설명 대상을 중심으로 이어지지 않습니다.")

    correct = content1 and content2 and real1 and real2 and different and flow
    return correct, feedback


VISUAL_MARKERS = ["보여", "화면", "장면", "모습", "클로즈업", "그림", "영상", "그래픽", "촬영"]
AUDIO_MARKERS = ["소리", "음악", "배경음악", "목소리", "내레이션", "효과음", "무음", "들려", "들리지"]


def modality_ok(text, modality):
    if modality == "visual":
        return contains_any(text, VISUAL_MARKERS)
    return contains_any(text, AUDIO_MARKERS)


def get_video_concepts(set_no):
    if set_no == 1:
        return ["혼자", "집중", "차분", "연습", "익숙"]
    if set_no == 2:
        return ["고여", "고인 물", "움직이지", "흐르지", "전하가 이동하지", "전하가 머물", "위험하지"]
    return ["감정", "철학", "경험", "관점", "환경", "울림", "감동"]


def get_video_misconceptions(set_no):
    if set_no == 1:
        return ["어려운 과제는 함께", "어려운 과제를 함께"]
    if set_no == 2:
        return ["정전기는 전하가 이동", "전압이 높아서 위험", "정전기가 위험하다"]
    return ["인간은 감정이 없다", "인공 지능은 감정이 있다", "ai는 감정이 있다"]


def grade_video_part(set_no, element, effect, modality):
    concepts = get_video_concepts(set_no)
    misconceptions = get_video_misconceptions(set_no)

    element_modality = modality_ok(element, modality)
    element_concept = contains_any(element, concepts)
    element_wrong = contains_any(element, misconceptions)

    element_score = 1 if element_modality and element_concept and not element_wrong else 0

    effect_score = 0

    element_words = [
        w for w in re.findall(r"[가-힣A-Za-z]+", normalize(element))
        if len(w) >= 2
    ]

    connection = any(w in normalize(effect) for w in element_words)

    if connection:
        effect_score += 1

    evidence = contains_any(effect, concepts)
    wrong_effect = contains_any(effect, misconceptions)

    if evidence and not wrong_effect:
        effect_score += 1

    return {
        "element_score": element_score,
        "effect_score": effect_score,
        "modality_ok": element_modality,
        "concept_ok": element_concept,
        "connection_ok": connection,
        "evidence_ok": evidence and not wrong_effect
    }


MODEL_ANSWERS = {
    1: {
        "q1": {
            "㉠": "비교적 쉬운 취미 생활이나 큰 노력을 들일 필요가 없는 과제",
            "㉡": "충분히 연습하며 익숙해질 때까지 차분하게 혼자 집중함",
            "㉢": "사회적 억제"
        },
        "q2_options": {
            "비교와 대조":
                "쉬운 과제는 다른 사람들과 함께할 때 효율적이지만, 어려운 과제는 혼자 집중하는 것이 더 효율적이다.",
            "예시":
                "쉬운 과제를 다른 사람들과 함께하는 방법의 예로 커피숍이나 도서관에서 공부하거나 공부 모임을 만드는 것이 있다.",
            "분류와 구분":
                "과제는 난이도에 따라 비교적 쉬운 과제와 지나치게 어렵거나 도전적인 과제로 구분할 수 있다."
        },
        "q3": {
            "visual": "조용한 공간에서 학생 한 명이 혼자 어려운 문제에 집중하는 모습을 보여 준다.",
            "visual_effect": "어려운 과제는 혼자 차분하게 집중하는 것이 효과적이라는 내용을 보여 준다.",
            "audio": "주변 소음을 없애고 연필 쓰는 소리나 책장 넘기는 작은 소리만 들려준다.",
            "audio_effect": "차분한 청각 환경을 통해 어려운 과제에는 혼자 집중하는 것이 효과적이라는 내용을 전달한다."
        }
    },
    2: {
        "q1": {
            "㉠": "높은 곳에 고여 있는 물",
            "㉡": "전하가 이동하지 않고 머물러 있음",
            "㉢": "위험하지 않음"
        },
        "q2_options": {
            "정의":
                "정전기란 전하가 정지 상태로 있어 그 분포가 시간적으로 변화하지 않는 전기와 그로 인한 전기 현상을 말한다.",
            "비교와 대조":
                "실생활 전기가 흐르는 물과 같다면 정전기는 높은 곳에 고여 있는 물과 같다.",
            "인과":
                "정전기는 전하가 이동하지 않고 머물러 있기 때문에 전압이 매우 높아도 위험하지 않다."
        },
        "q3": {
            "visual": "높은 곳에 물이 가득 고여 있지만 아래로 흐르지 않는 모습을 보여 준다.",
            "visual_effect": "물이 높은 곳에 고여 움직이지 않는 모습을 통해 전압은 높지만 전하가 이동하지 않는 정전기의 특성을 보여 준다.",
            "audio": "물이 흐르거나 떨어지는 소리를 넣지 않고 조용한 상태를 유지한다.",
            "audio_effect": "물이 흐르는 소리가 없도록 하여 전하가 이동하지 않고 머무는 정전기의 특성을 전달한다."
        }
    },
    3: {
        "q1": {
            "㉠": "한 번의 실수 없이 완벽하게 피겨 스케이팅을 하지만 마음을 울리지 못하는 로봇",
            "㉡": "감정을 느끼지 못하고 독자적인 철학이나 이야기가 없기 때문에 예술로 보기 어렵다.",
            "㉢": "기존 미술계에 변화를 가져오고 예술의 범주를 확장할 수 있다는 상징적 가치"
        },
        "q2_options": {
            "예시":
                "인공 지능이 그린 그림의 대표적인 예로 「에드몽 드 벨라미」가 있다.",
            "비교와 대조":
                "인간의 작품에는 작가의 감정이나 철학, 삶의 경험과 관점 등이 담기지만 인공 지능은 감정을 느끼지 못하고 독자적인 철학이나 이야기가 없다는 차이가 있다."
        },
        "q3": {
            "visual": "화가가 자신의 삶과 감정을 떠올리며 그림을 그리고 감상자가 작품을 보며 감동하는 모습을 보여 준다.",
            "visual_effect": "작가의 감정과 삶의 경험이 작품에 담겨 감상자의 마음에 울림을 준다는 인간 예술의 특성을 보여 준다.",
            "audio": "화가가 자신의 경험과 작품에 담긴 감정을 이야기하는 목소리를 들려준다.",
            "audio_effect": "작가의 목소리를 통해 작품에는 작가의 경험과 고유한 감정이 담긴다는 점을 전달한다."
        }
    }
}


set_no = st.sidebar.radio(
    "연습 세트",
    [1, 2, 3],
    format_func=lambda x: f"{x}세트"
)

question = st.sidebar.radio(
    "문항",
    ["서·논술형 1", "서·논술형 2", "서·논술형 3"]
)

st.divider()


if question == "서·논술형 1":
    st.subheader(f"{set_no}세트 · 서·논술형 1")

    answers = {}
    for blank in ["㉠", "㉡", "㉢"]:
        answers[blank] = st.text_input(
            f"{blank} 답안",
            key=f"{set_no}_q1_{blank}"
        )

    if st.button("채점하기"):
        criteria = {
            1: SET1_Q1,
            2: SET2_Q1,
            3: SET3_Q1
        }

        score = 0

        for blank, answer in answers.items():
            if set_no == 3 and blank == "㉡":
                ok, reason = grade_set3_q1_2(answer)
            else:
                ok, reason = grade_simple_answer(
                    answer,
                    criteria[set_no][blank]
                )

            st.write(f"### {blank}")
            result_box(ok, reason)

            if ok:
                score += 1

        st.metric("총점", f"{score} / 3점")

        with st.expander("모범답안"):
            for blank, ans in MODEL_ANSWERS[set_no]["q1"].items():
                st.write(f"**{blank}** {ans}")


elif question == "서·논술형 2":
    st.subheader(f"{set_no}세트 · 서·논술형 2")

    allowed_methods = list(
        MODEL_ANSWERS[set_no]["q2_options"].keys()
    )

    col1, col2 = st.columns(2)

    with col1:
        method1 = st.selectbox(
            "(1) 설명 방법",
            allowed_methods,
            key=f"{set_no}_m1"
        )

        answer1 = st.text_area(
            "(1) 답안",
            height=140
        )

    with col2:
        method2 = st.selectbox(
            "(2) 설명 방법",
            allowed_methods,
            key=f"{set_no}_m2"
        )

        answer2 = st.text_area(
            "(2) 답안",
            height=140
        )

    if st.button("채점하기"):
        require_flow = set_no in [2, 3]

        correct, feedback = grade_explanation_question(
            set_no,
            answer1,
            method1,
            answer2,
            method2,
            require_flow=require_flow
        )

        if correct:
            st.success("모든 필수 조건을 충족했습니다.")
        else:
            st.error("다음 조건을 확인하세요.")
            for item in feedback:
                st.write(f"- {item}")

        st.divider()
        st.write("### 선택지별 모범답안")

        for method, answer in MODEL_ANSWERS[set_no]["q2_options"].items():
            st.write(f"**{method}**")
            st.write(answer)


else:
    st.subheader(f"{set_no}세트 · 서·논술형 3")

    visual = st.text_area(
        "Ⓐ 시각 요소",
        height=100
    )

    visual_effect = st.text_area(
        "Ⓐ의 효과",
        height=100
    )

    audio = st.text_area(
        "Ⓑ 청각 요소",
        height=100
    )

    audio_effect = st.text_area(
        "Ⓑ의 효과",
        height=100
    )

    if st.button("채점하기"):
        v = grade_video_part(
            set_no,
            visual,
            visual_effect,
            "visual"
        )

        a = grade_video_part(
            set_no,
            audio,
            audio_effect,
            "audio"
        )

        total = (
            v["element_score"]
            + v["effect_score"]
            + a["element_score"]
            + a["effect_score"]
        )

        st.write("### Ⓐ 시각 요소")
        st.write(f"- 시각 요소: **{v['element_score']} / 1점**")
        st.write(f"- 요소와 효과 연결: {'✓' if v['connection_ok'] else '✗'}")
        st.write(f"- 본문 근거: {'✓' if v['evidence_ok'] else '✗'}")
        st.write(f"- 효과: **{v['effect_score']} / 2점**")

        st.write("### Ⓑ 청각 요소")
        st.write(f"- 청각 요소: **{a['element_score']} / 1점**")
        st.write(f"- 요소와 효과 연결: {'✓' if a['connection_ok'] else '✗'}")
        st.write(f"- 본문 근거: {'✓' if a['evidence_ok'] else '✗'}")
        st.write(f"- 효과: **{a['effect_score']} / 2점**")

        st.metric("총점", f"{total} / 6점")

        with st.expander("모범답안"):
            model = MODEL_ANSWERS[set_no]["q3"]

            st.write("**Ⓐ 시각 요소**")
            st.write(model["visual"])

            st.write("**Ⓐ의 효과**")
            st.write(model["visual_effect"])

            st.write("**Ⓑ 청각 요소**")
            st.write(model["audio"])

            st.write("**Ⓑ의 효과**")
            st.write(model["audio_effect"])
