# services/clova_ocr.py
import requests
import uuid
import time
import os
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# 환경변수에서 API URL, SECRET KEY 가져오기
CLOVA_API_URL = os.getenv("CLOVA_API_URL")
SECRET_KEY = os.getenv("CLOVA_SECRET_KEY")


def call_clova_ocr(image_bytes: bytes):
    """클로바 OCR API 호출"""

    if not CLOVA_API_URL or not SECRET_KEY:
        raise ValueError("환경변수(CLOVA_API_URL, CLOVA_SECRET_KEY)가 설정되지 않았습니다.")

    request_json = {
        'version': 'V2',
        'requestId': str(uuid.uuid4()),
        'timestamp': int(time.time() * 1000),
        'images': [
            {'format': 'jpg', 'name': 'receipt'}
        ]
    }

    files = {
        'file': ('receipt.jpg', image_bytes, 'image/jpeg')
    }

    headers = {
        "X-OCR-SECRET": SECRET_KEY
    }

    response = requests.post(
        CLOVA_API_URL,
        headers=headers,
        data={'message': str(request_json)},
        files=files
    )

    return response.json()


def clova_json_to_text(result_json):
    """클로바 OCR JSON → 텍스트로 변환"""

    lines = []

    if "images" not in result_json:
        return ""

    fields = result_json["images"][0].get("fields", [])

    for field in fields:
        text = field.get("inferText", "")
        if text:
            lines.append(text)

    return "\n".join(lines)
