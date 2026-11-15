# Discord 캐릭터풍 봇 시작하기

이 봇은 Discord 공식 봇 계정과 공식 API만 사용합니다. 기본적으로 자동응답은 꺼져 있습니다. `DISCORD_AUTO_REPLY_ENABLED=true`로 직접 켠 경우에만 `.env`의 지정 채널 일반 메시지를 읽어 로컬 규칙 기반 답글을 자동 전송합니다. 외부 AI 서비스는 사용하지 않습니다. 다른 채널, DM, 봇/웹후크 메시지에는 반응하지 않습니다. `/draft`와 `/approve` 명령은 별도로 계속 사용할 수 있습니다.

## 1. Discord Developer Portal 설정

1. [Discord Developer Portal](https://discord.com/developers/applications)에서 만든 앱을 엽니다.
2. **Bot** 메뉴에서 봇 계정을 생성하고 토큰을 발급/초기화합니다. 토큰은 비밀번호이므로 채팅이나 스크린샷에 넣지 말고 `.env`에만 직접 저장하세요.
3. **OAuth2 → URL Generator**에서 `bot`과 `applications.commands` scope를 선택합니다.
4. 처음에는 최소 권한만 선택합니다. 봇이 초안 미리보기를 ephemeral interaction으로 표시하고 지정 채널에 승인 메시지를 보내려면 그 채널에서 **View Channel**과 **Send Messages** 권한을 주세요. Administrator 권한은 주지 마세요.
5. 생성된 초대 URL을 열어 봇을 본인 서버에 추가합니다.
6. Developer Mode를 켠 뒤 지정 채널을 우클릭하고 **Copy Channel ID**를 선택합니다.

자동응답을 사용하지 않는 경우 Message Content Intent는 필요 없습니다. 자동응답을 켜려면 Developer Portal의 **Bot → Privileged Gateway Intents → Message Content Intent**를 활성화하고, `.env`에서 `DISCORD_AUTO_REPLY_ENABLED=true`로 설정한 뒤 봇을 재시작해야 합니다. 일반 서버 메시지 내용 접근에는 이 privileged intent가 필요하며, Server Members Intent는 사용하지 않습니다. `/approve`는 서버의 `Manage Server` 권한을 가진 사람만 사용할 수 있습니다. Discord 정책에 따라 API에서 받은 메시지 콘텐츠는 모델 학습에 사용하지 않습니다.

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
- 로컬 자동응답은 몇 가지 키워드/문장부호에 맞춘 짧은 독창적 답변일 뿐, 생성형 AI나 대화형 지능이 아닙니다. 모든 일반 메시지에 문맥을 이해해 답하지 못합니다.
- 자동응답 간격은 사용자별 3초입니다. 봇이 답한 뒤 3초 안에 같은 사용자가 보낸 메시지는 대기하지 않고 건너뜁니다.
- 원작 대사를 복사하지 말고, 권리자 허가가 없다면 봇 프로필과 채널 안내에 비공식 팬메이드임을 분명히 하세요. 현재 하치와레에서 참고한 넓은 분위기와 자료의 한계는 `HACHIWARE_STYLE_GUIDE.md`를 보세요. `USAGI_STYLE_GUIDE.md`는 이전 우사기풍 참고 기록입니다.
- 봇을 켜기 전에 지정 채널에 자동응답 기능과 비공식 봇임을 안내하고, 응답을 원하지 않는 사용자의 메시지에는 더 답하지 않도록 운영하세요.
- 자동응답은 기본 꺼짐입니다. `.env`에서 `DISCORD_AUTO_REPLY_ENABLED=true`로 바꾸고 Developer Portal에서 Message Content Intent를 켠 뒤 봇을 재시작할 때만 활성화됩니다.
- API가 전송 결과를 확정하지 못하면 자동 재시도하지 않습니다. 채널에서 게시 여부를 직접 확인하세요.
