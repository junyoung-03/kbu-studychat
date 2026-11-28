# 교내 스터디 채팅

Python 3.10 이상과 Tkinter가 설치된 환경에서 프로젝트 폴더를 열고 실행합니다.

```bash
python -m server.main
```

다른 터미널 두 개에서 각각 실행합니다.

```bash
python -m client.main
```

기본 서버 주소는 `127.0.0.1:5000`입니다. 서버와 클라이언트 모두 `--host`, `--port`를 설정할 수 있습니다.

## 시연 순서

1. 두 창에서 각각 `kim`, `lee`로 접속합니다.
2. `kim`이 `SQLD`를 만든 뒤 목록에서 선택해 입장합니다.
3. `lee`가 목록을 새로고침하고 `SQLD`에 입장합니다.
4. 두 창에서 메시지를 주고받습니다.
5. `lee`가 나가기 버튼으로 대기실에 돌아가 목록을 다시 확인합니다.

## 코드 읽는 순서

| 파일 | 역할 |
|---|---|
| `common/protocol.py` | UTF-8 메시지를 줄 단위로 조립·분리하고 명령 인수를 해석합니다. |
| `server/main.py` | TCP 연결을 받아 연결별 수신 스레드를 시작합니다. |
| `server/connection.py` | 받은 줄을 명령 처리에 넘기고 전용 송신 스레드에서 큐를 비웁니다. |
| `server/commands.py` | 명령을 검증하고 응답과 전달 대상을 결정합니다. |
| `server/state.py` | 잠금으로 ID·방·참여자 상태를 보호합니다. |
| `client/main.py` | 요청과 서버 응답을 연결하고 화면을 전환합니다. |
| `client/connection.py` | 네트워크 스레드와 화면 이벤트 큐를 관리합니다. |
| `client/ui.py` | 접속·대기실·채팅방 화면을 표시합니다. |

수업의 스레드 기반 TCP 예제처럼 `accept()`, `recv()`, `sendall()`을 사용합니다.
`JOIN`과 `LEAVE`는 참여자 집합과 현재 방을 한 잠금 안에서 갱신합니다.
`BR`은 같은 방에 있는 다른 참여자의 송신 큐에 메시지를 넣습니다.
접속 ID로 사용자를 구분하며, 서버는 접속 정보와 채팅방 상태를 메모리에 저장합니다.

```bash
python -m unittest discover -s tests -v
```
