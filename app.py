import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from openai import OpenAI

load_dotenv(Path(__file__).parent / ".env")

app = Flask(__name__)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

PURPOSE_OPTIONS = [
    "기획·제안",
    "현황 분석",
    "성과 보고",
    "검토·의사결정",
    "연구·조사",
    "교육·안내",
    "직접 입력",
]

AUDIENCE_OPTIONS = [
    "경영진·임원",
    "부서·팀 내부",
    "고객·파트너",
    "전사 임직원",
    "대외·공개",
    "직접 입력",
]

STYLE_OPTIONS = [
    "공식·격식",
    "간결·요약",
    "상세·분석",
    "설득·제안",
    "데이터 중심",
    "직접 입력",
]


def build_prompt(title: str, purpose: str, audience: str, style: str, extra: str) -> str:
    return f"""당신은 전문 비즈니스 보고서 작성자입니다.
아래 조건에 맞는 한국어 보고서 초안을 작성하세요.

## 보고서 정보
- 제목: {title}
- 목적: {purpose}
- 대상 독자: {audience}
- 작성 스타일: {style}
{f"- 추가 요청사항: {extra}" if extra.strip() else ""}

## 작성 지침
1. 목적에 맞는 구조(서론, 본론, 결론 등)를 갖추세요.
2. 대상 독자의 수준과 관심사에 맞는 어조와 용어를 사용하세요.
3. 스타일 지침을 일관되게 반영하세요.
4. 실무에서 바로 활용할 수 있는 구체적인 내용을 포함하세요.
5. 마크다운 형식으로 작성하세요(제목, 소제목, 목록 활용).
6. [여기에 내용 보완] 같은 플레이스홀더는 최소화하고, 가능한 한 완성도 있는 초안을 작성하세요."""


@app.route("/")
def index():
    return render_template(
        "index.html",
        purpose_options=PURPOSE_OPTIONS,
        audience_options=AUDIENCE_OPTIONS,
        style_options=STYLE_OPTIONS,
    )


@app.route("/api/generate", methods=["POST"])
def generate():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    purpose = (data.get("purpose") or "").strip()
    audience = (data.get("audience") or "").strip()
    style = (data.get("style") or "").strip()
    extra = (data.get("extra") or "").strip()

    if not title:
        return jsonify({"error": "보고서 제목을 입력해 주세요."}), 400
    if not purpose:
        return jsonify({"error": "보고서 목적을 선택하거나 입력해 주세요."}), 400
    if not audience:
        return jsonify({"error": "보고서 대상을 선택하거나 입력해 주세요."}), 400
    if not style:
        return jsonify({"error": "작성 스타일을 선택하거나 입력해 주세요."}), 400

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return jsonify({"error": ".env 파일에 OPENAI_API_KEY가 설정되어 있지 않습니다."}), 500

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "당신은 기업·공공기관 보고서 작성 전문가입니다. 명확하고 구조화된 한국어 보고서 초안을 작성합니다.",
                },
                {"role": "user", "content": build_prompt(title, purpose, audience, style, extra)},
            ],
            temperature=0.7,
            max_tokens=4000,
        )
        draft = response.choices[0].message.content or ""
        return jsonify({"draft": draft})
    except Exception as e:
        return jsonify({"error": f"초안 생성 중 오류가 발생했습니다: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
