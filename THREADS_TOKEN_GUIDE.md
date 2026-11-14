# Threads API 토큰 발급 가이드

> `soh.osi` 계정으로 Threads API를 사용하기 위한 설정 방법입니다.

---

## 1. Meta 앱 만들기

**https://developers.facebook.com/apps/creation/** 에 접속합니다.

1. **"Create App"** 버튼 클릭
2. **"Access the Threads API"** use case 선택
3. 앱 이름 입력 (예: `sohosi-auto`)
4. 계정 정보 입력 후 앱 생성 완료

> ⚠️ 앱이 생성되면 **Threads App ID**와 **Threads App Secret**이 생성됩니다.
> 왼쪽 메뉴 > **Settings > Basic**에서 확인 가능합니다.

---

## 2. OAuth 설정 (Redirect URI 추가)

왼쪽 메뉴 > **Settings** > **Basic** > **Threads API Settings**

1. **Client OAuth Settings**에 로컬 테스트용 Redirect URI를 추가합니다.
   ```
   https://localhost:8080/auth/
   ```
2. **Deauthorize Callback URL**도 같은 주소로 설정
3. **Save** 버튼 클릭

---

## 3. Threads 테스터 등록

1. 왼쪽 메뉴 > **App Roles** > **Roles**
2. **Add People** 버튼 클릭
3. **Threads Tester** 선택
4. `soh.osi` 계정(또는 본인의 Threads 계정) 입력 후 초대 전송
5. Threads 앱 또는 웹에서 **Settings > Account > Website permissions**에서 초대 수락

---

## 4. 액세스 토큰 발급

### 4-1. Authorization Window 열기

아래 URL을 브라우저에서 열어주세요.
(THREADS_APP_ID는 1단계에서 확인한 값으로 바꿔주세요)

```
https://threads.com/oauth/authorize
  ?client_id=여기에_THREADS_APP_ID_입력
  &redirect_uri=https://localhost:8080/auth/
  &scope=threads_basic,threads_content_publish
  &response_type=code
```

### 4-2. 로그인 및 승인

- Threads 계정으로 로그인합니다.
- 권한 요청을 승인합니다.

### 4-3. 인증 코드 확인

- 브라우저 주소창에 `https://localhost:8080/auth/?code=AQBx-XXXXX...` 형태의 URL이 나타납니다.
- `code=` 뒤에 있는 값을 복사하세요 (예: `AQBx-hBsH3...` 부분).

### 4-4. 코드를 토큰으로 교환 (API 요청)

터미널에서 아래 명령어를 실행합니다.
(값은 직접 입력해주세요)

```bash
curl -X POST \
  https://graph.threads.com/oauth/access_token \
  -F client_id=내_THREADS_APP_ID \
  -F client_secret=내_THREADS_APP_SECRET \
  -F grant_type=authorization_code \
  -F redirect_uri=https://localhost:8080/auth/ \
  -F code=내가_복사한_인증코드
```

### 4-5. 응답 확인

성공 시 아래와 같은 JSON 응답이 옵니다.

```json
{
  "access_token": "THQVJ...",
  "token_type": "bearer",
  "user_id": 17841405793187218
}
```

- `access_token` 값 → `.env` 파일의 `THREADS_ACCESS_TOKEN`에 입력
- `user_id` 값 → `.env` 파일의 `THREADS_USER_ID`에 입력

---

## 5. .env 파일에 저장

`.env` 파일에 아래 내용을 추가합니다.

```ini
# --- Threads ---
THREADS_ACCESS_TOKEN=발급받은_액세스_토큰
THREADS_USER_ID=응답에서_받은_user_id
```

---

## 6. 연결 테스트

```bash
python -c "from sns_auto.threads import check_connection; print(check_connection())"
```

성공 시:
```
{'connected': True, 'username': 'soh.osi', 'name': '...'}
```

---

## ⚠️ 중요 사항

| 항목 | 내용 |
|------|------|
| **토큰 유효기간** | 단기: 1시간 / 장기: 60일 |
| **장기 토큰 갱신** | 만료 전 `GET /refresh_access_token` 호출로 갱신 가능 |
| **권한 만료** | 공개 프로필은 90일마다 갱신 필요 |
| **토큰 보안** | 절대 Git에 커밋하지 마세요! (.env에 저장) |

> 장기 토큰(Long-lived token)으로 전환하려면 저에게 말씀해주세요.
> 토큰 발급 과정을 프로그램으로 자동화할 수도 있습니다.