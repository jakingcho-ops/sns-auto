# Discord 캐릭터풍 봇 시작하기

이 봇은 Discord 공식 봇 계정과 공식 API만 사용합니다. 지정 채널의 초안은 기본적으로 비공개 미리보기이며, 서버 관리자 본인이 `/approve`를 실행해야 지정 채널에 전송됩니다. 자동 DM, 자동 환영, 서버 메시지 읽기는 하지 않습니다.

## 1. Discord Developer Portal 설정

1. [Discord Developer Portal](https://discord.com/developers/applications)에서 만든 앱을 엽니다.
2. **Bot** 메뉴에서 봇 계정을 생성하고 토큰을 발급/초기화합니다. 토큰은 비밀번호이므로 채팅이나 스크린샷에 넣지 말고 `.env`에만 직접 저장하세요.
3. **OAuth2 → URL Generator**에서 `bot`과 `applications.commands` scope를 선택합니다.
4. 처음에는 최소 권한만 선택합니다. 봇이 초안 미리보기를 ephemeral interaction으로 표시하고 지정 채널에 승인 메시지를 보내려면 그 채널에서 **View Channel**과 **Send Messages** 권한을 주세요. Administrator 권한은 주지 마세요.
5. 생성된 초대 URL을 열어 봇을 본인 서버에 추가합니다.
6. Developer Mode를 켠 뒤 지정 채널을 우클릭하고 **Copy Channel ID**를 선택합니다.

이 봇은 서버 메시지를 읽지 않고 슬래시 명령만 사용하므로 Message Content Intent와 Server Members Intent를 활성화하지 않습니다. `/approve`는 서버의 `Manage Server` 권한을 가진 사람만 사용할 수 있습니다.

## 2. `.env` 입력

프로젝트 루트의 `.env`를 메모장으로 열어 아래 항목을 직접 채웁니다. 토큰 값을 누구에게도 보내지 마세요.

```ini
DISCORD_BOT_TOKEN=여기에_봇_토큰
DISCORD_CHANNEL_ID=여기에_숫자_채널_ID
```

`.env`는 Git에서 제외됩니다. `.env.example`에는 빈 변수명만 보관합니다.

## 3. 설치 및 실행

프로젝트 폴더에서 PowerShell을 열고 실행합니다.

```powershell
python -m pip install -r requirements.txt
python -m sns_auto.discord_bot
```

실행 중인 터미널은 봇을 켜둡니다. 끄려면 `Ctrl+C`를 누릅니다. 이 프로젝트는 토큰을 로그로 출력하지 않습니다.

## 4. Discord에서 사용

지정 채널에서 `/draft`를 선택하고 문구를 입력합니다. 봇은 본인에게만 보이는(ephemeral) 미리보기와 초안 ID를 보여줍니다. 문구를 확인한 뒤 같은 채널에서 `/approve`를 실행하고 해당 초안 ID를 입력하면 서버 관리자 승인 후 게시됩니다. 초안을 버리려면 `/cancel_draft`에 초안 ID를 입력합니다.

- 초안은 봇이 실행 중인 동안 메모리에만 보관합니다. 봇을 재시작하면 대기 초안은 사라집니다.
- 봇은 입력한 문구를 자동으로 생성하지 않습니다. 원작 캐릭터의 공식 대사나 설정을 복사하지 말고, 권리자 허가가 없다면 비공식 팬메이드임을 분명히 하고 독창적인 캐릭터풍 문구를 사용하세요.
- API가 전송 결과를 확정하지 못하면 자동 재시도하지 않습니다. 채널에서 게시 여부를 직접 확인하세요.
