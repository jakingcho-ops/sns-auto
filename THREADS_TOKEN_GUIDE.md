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

## 2. OAuth 설정 (Redirect URI 등록)

앱 대시보드의 **Threads use case 설정**에서 **Client OAuth Settings / Valid OAuth Redirect URIs**를 찾습니다.

1. 이 프로젝트는 Cloudflare Quick Tunnel로 임시 HTTPS 주소를 만들고 `/auth/callback` 콜백을 로컬로 전달합니다. `cloudflared`를 설치한 뒤 도우미를 실행하면 임시 주소가 출력됩니다.
2. 출력된 주소는 해당 실행 동안만 유효합니다. Meta 문서는 localhost를 명시적으로 허용하지 않으므로, 대시보드의 **Valid OAuth Redirect URI** 입력란에 임시 HTTPS 주소를 등록하고 저장되는지 먼저 확인합니다.
3. Meta가 주소를 거부하면 중단하세요. 인증을 진행하지 말고, 고정된 HTTPS 도메인/콜백 호스팅을 준비해야 합니다.
4. 주소가 저장되었다고 확인한 경우에만 도우미가 그 주소를 `.env`의 `THREADS_REDIRECT_URI`에 넣고 OAuth를 시작합니다. Tunnel은 인증이 끝날 때까지 켜져 있어야 합니다.
5. Authorization URL과 토큰 교환 요청의 `redirect_uri`는 등록된 주소와 **문자 단위로 정확히 같아야 합니다**.

> Deauthorize callback 및 Data Deletion Requests URL은 OAuth redirect URI와 다른 설정입니다. 앱 대시보드에서 각각 요구하는 URL을 사용하고 같은 Redirect URI로 임의 지정하지 마세요.

---

## 3. Threads 테스터 등록

1. 앱 대시보드의 **App roles > Roles**에서 **Add People**을 누릅니다.
2. 역할로 **Threads Tester**를 선택해 `soh.osi`에 연결된 Threads 계정을 초대합니다.
3. 그 Threads 계정으로 Threads 앱 또는 웹에 로그인합니다.
4. **Settings > Account > Website permissions**에서 초대를 수락합니다.
5. 권한 승인은 초대 수락 후 진행합니다. 개발/테스터 상태에서는 앱의 역할이 없는 계정에 필요한 권한을 주려면 App Review 및 앱 게시가 필요할 수 있습니다.

---

## 4. 액세스 토큰 발급

### 4-1. Authorization Window 열기

아래 URL을 브라우저에서 여세요. `THREADS_APP_ID`는 Threads App ID이며, `REDIRECT_URI`는 대시보드에 등록한 URI와 정확히 같아야 합니다. 주소를 직접 조합하기 어렵다면 값을 URL 인코딩해 주세요.

```
https://threads.com/oauth/authorize
  ?client_id=THREADS_APP_ID
  &redirect_uri=등록된_REDIRECT_URI
  &scope=threads_basic,threads_content_publish
  &response_type=code
  &state=임의의_안전한_문자열
```

### 4-2. 로그인 및 승인

- Threads 계정으로 로그인합니다.
- 권한 요청을 승인합니다.

### 4-3. 인증 코드 확인

- 승인 후 Meta가 등록한 Redirect URI로 이동하며, 주소에 `code=...`가 포함됩니다.
- `code=` 뒤의 인증 코드는 **1시간 동안 유효하고 한 번만 사용할 수 있습니다**. `#_`가 붙어 있으면 코드에 포함하지 않습니다.
- `state` 값을 요청 때 사용한 값과 비교하세요. 일치하지 않으면 중단합니다.
- 인증 코드도 일회성 비밀정보처럼 취급합니다. 채팅이나 공유 가능한 문서에 붙여넣지 마세요.

### 4-4. 코드를 토큰으로 교환 (API 요청)

인증 코드는 채팅이나 명령 기록에 복사하지 마세요. 로컬 도우미는 127.0.0.1 콜백 서버에서 코드와 state를 받아 메모리에서 교환하고, 값은 출력하지 않습니다. Meta의 공식 교환 요청은 `POST https://graph.threads.com/oauth/access_token`이며 등록 URI와 동일한 `redirect_uri`가 필요합니다.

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
- Threads App Secret은 `.env`의 `THREADS_APP_SECRET`에만 입력하며, 채팅/터미널 기록/Git에 남기지 않습니다.

## 4-6. 장기 토큰으로 교환

Meta 공식 문서에 따르면 단기 토큰은 1시간, 장기 토큰은 60일 유효합니다. 도우미는 단기 토큰을 즉시 장기 토큰으로 교환하고 최종 값만 `.env`에 씁니다. App Secret은 `.env`에만 저장하며 외부에 출력하지 않습니다. 장기 토큰은 만료 전에 `GET /refresh_access_token`으로 갱신할 수 있으며, 공개 프로필의 권한 승인도 90일 주기로 갱신될 수 있습니다.

---

## 5. .env 파일에 저장

`.env` 파일에 아래 내용을 추가합니다.

```ini
# --- Threads ---
THREADS_ACCESS_TOKEN=발급받은_장기_액세스_토큰
THREADS_USER_ID=응답에서_받은_user_id
THREADS_APP_SECRET=Threads_App_Secret
THREADS_APP_ID=Threads_App_ID
THREADS_REDIRECT_URI=Meta_대시보드에_등록한_정확한_URI
```

---

## 6. 연결 테스트

공식 Cloudflare 배포본으로 `cloudflared`를 설치하고 프로젝트 폴더에서 도우미를 실행합니다. 임시 HTTPS 주소를 Meta 대시보드에 등록하고, 저장이 확인된 뒤에만 도우미에 `저장됨`을 입력합니다. Meta가 거부하면 도우미를 중단하고 고정 HTTPS 콜백을 준비하세요. OAuth 승인 코드는 로컬 콜백 서버가 받아 터미널에 표시하지 않습니다. App Secret은 숨겨진 입력으로 받습니다. `.env`는 Git에서 제외되어 있어야 합니다.

1. [Cloudflare 공식 Windows 다운로드 안내](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)의 GitHub Releases 링크에서 Windows 64-bit MSI 또는 실행 파일을 설치합니다.
2. 새 PowerShell을 열어 `cloudflared --version`으로 설치를 확인합니다.
3. 프로젝트 폴더에서 도우미를 실행합니다.

```powershell
python -m sns_auto.threads_auth
```

그 다음 연결 테스트를 실행하세요.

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

> 토큰 교환 때 실제 값은 채팅에 보내지 마세요. App Secret과 토큰은 `.env`에만 입력합니다.