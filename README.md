# mob_sec

MobSF 연동 1차 구현: 앱 파일 업로드 → 스캔 실행 → JSON 리포트 다운로드.

## 설치
```bash
python -m pip install -r requirements.txt
```

## 사용 방법
```bash
python -m app.mobsf_client \
  --app /path/to/app.apk \
  --output reports/app_report.json \
  --base-url http://127.0.0.1:8000 \
  --api-key <MOBSF_API_KEY>
```

환경변수도 사용 가능합니다.
```bash
export MOBSF_BASE_URL=http://127.0.0.1:8000
export MOBSF_API_KEY=your_api_key
python -m app.mobsf_client --app /path/to/app.apk --output reports/app_report.json
```
