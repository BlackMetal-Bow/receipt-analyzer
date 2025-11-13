# analyzer.py
import re
from transformers import pipeline

# AI NER 모델 불러오기 (한글 인식 가능한 모델 사용)
ner = pipeline("ner", model="klue/bert-base", grouped_entities=True)


def extract_basic_info(text: str):
    """
    규칙 기반 정보 추출
    (OCR 텍스트에서 날짜, 금액, 상호명 후보를 빠르게 찾음)
    """
    #날짜 패턴 인식
    # 날짜: 2025.11.12 / 25-11-12 / 2025/11/12 등
    date_pattern = r'\b\d{2,4}[.\-/]\d{1,2}[.\-/]\d{1,2}\b'
    date_match = re.search(date_pattern, text)
    date = date_match.group(0).replace('.', '-').replace('/', '-') if date_match else None #날짜가 존재하면 형식을 통일,. -> -

    # 금액: 3,700원 / 3700원 / ₩3,700 등 추출, 마지막 금액을 총합으로 간주
    price_pattern = r'(\d{1,3}(?:,\d{3})*|\d+)\s*(?:원|KRW|₩)'
    prices = re.findall(price_pattern, text)
    total_price = int(prices[-1].replace(',', '')) if prices else None  # 마지막 금액을 합계금액으로 간주 '합계'로 가정

    # 상호명 후보: "점","마트", "편의점", "카페" 등 포함한 줄 탐색
    lines = [line.strip() for line in text.strip().split('\n') if line.strip()]
    store_name = None
    for line in lines:
        if re.search(r'(점|마트|편의점|카페|식당|주식회사|병원)', line):
            store_name = line.strip()
            break

    # 상호명을 찾지 못했을 경우, 첫 줄을 상호명으로 자동 설정
    if not store_name and lines:
        store_name = lines[0]

    return {
        "date": date,
        "total_price": total_price,
        "store_name": store_name
    }

#   AI 기반 보정 함수
# - 규칙 기반으로 찾지 못한 정보(날짜/상호명)를 NER 모델이 자동 보완
def refine_with_ai(text: str, base_info: dict):
    """
    (NER 모델로 라벨링해서 date/store_name 누락 시 자동 보완)
    """
    # ai모델로 엔티티 인식 수행
    ai_entities = ner(text)
    # 규칙기반에서 추출된 값 가져오기
    ai_date = base_info["date"]
    ai_store = base_info["store_name"]

    #인식된 엔티티 반복
    for ent in ai_entities:
        label = ent["entity_group"].upper()
        word = ent["word"] # 인식된 실제 단어

        # 날짜 후보 (예: DATE, MISC에 날짜가 포함)
        # - 모델이 DATE로 분류했거나,
        #   혹은 DATE가 아닌 엔티티라도 날짜 형식 문자열이면 날짜로 사용
        if "DATE" in label and not ai_date:
            ai_date = word
        elif re.search(r'\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2}', word) and not ai_date:
            ai_date = word.replace('.', '-').replace('/', '-')

        # 상호명 후보를 찾음 (ORG, LOC, PER 등)
        if label in ["ORG", "LOC"] and not ai_store:
            ai_store = word

    return {
        "date": ai_date,
        "total_price": base_info["total_price"],
        "store_name": ai_store
    }

#전체분석함수
#규칙기반 + ai 보정단계를 순차적으로 실행
def analyze_receipt_text(text: str):
    """
    메인 함수: 영수증 OCR 텍스트 분석 (규칙 + AI 혼합)
    """
    # 규칙 기반 추출
    base_info = extract_basic_info(text)

    # AI 보정
    final_info = refine_with_ai(text, base_info)

    #최종결과 반환
    return final_info


# 테스트용 코드
if __name__ == "__main__":

    # 예시용 ocr 텍스트(실제론 클로바ocr 결과를 여기에 대입)
    ocr_text = """
    세븐일레븐 서울역점
    2025.11.10  14:32
    삼각김밥 1,200
    아메리카노 2,500
    합계 3,700원
    카드 결제 3,700원
    """

    #분석 함수 호출
    result = analyze_receipt_text(ocr_text)
    #결과 출력
    print("\n=== 분석 결과 ===")
    print(result)
