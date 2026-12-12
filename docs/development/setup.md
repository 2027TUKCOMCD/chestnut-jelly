# 로컬 서버와 모바일 앱 연결 — 라이프로그 기반 스트레스 예측과 주간 회고

## 로컬 서버 실행

저장소 루트에서 실행한다. Mac과 기기를 같은 신뢰할 수 있는 Wi-Fi에 연결하고 예시 IP를 Mac의 LAN IP로 바꾼다. 건강 데이터·키·토큰은 Git에 올리지 않는다.

PostgreSQL 18.7 서버를 실행하고 앱을 실행할 계정으로 데이터베이스를 한 번씩 생성한다. 다음은 Homebrew로 새로 설치하는 예다.

```sh
brew install postgresql@18
export PATH="$(brew --prefix postgresql@18)/bin:$PATH"
brew services start postgresql@18
psql -XAt -d postgres -c "SHOW server_version"  # 18.7 확인
createdb lifelog
createdb lifelog_demo
```

일반 서버와 실기기 대조는 `lifelog`, 문서 모드와 합성 시연은 `lifelog_demo`를 사용한다. 접속 주소나 계정이 기본값과 다르면 `PGHOST`, `PGPORT`, `PGUSER`를 설정한다. 서버가 시작할 때 테이블과 인덱스를 생성한다. 기존 로컬 기록은 자동으로 가져오지 않는다.

가상환경을 만들고 의존성을 설치한다. 인증서는 처음 한 번만 생성한다. 연구 결과용 `.local/ml/`은 그대로 사용할 수 있다.

```sh
uv sync --locked
uv run --locked python backend/prepare_local.py --ip 192.168.0.10
```

`.local/token`은 기존 자료 소유자의 개인 토큰이므로 공유하지 않는다. 이 토큰은 서버 시작 시 읽으므로 교체 후 서버를 다시 시작한다. 참여자별 `.local/users/*.token` 파일은 요청마다 다시 읽는다.

```sh
uv run --locked python backend/run.py
```

저장소 루트에서는 `mise run dev`(운용 `lifelog` DB) 또는 `mise run demo`(데모·문서 모드 `lifelog_demo` DB)로도 실행할 수 있다. [환경별 차이와 실행 경로](../operations/README.md)

개발 인증서는 30일 유효하며 IP 변경 시 재발급한다. 준비 스크립트는 기존 `.local/`을 덮어쓰지 않는다. 필요하면 Mac 방화벽에서 LAN 접근을 허용한다.

## iPhone 앱 실행

Bundle ID가 바뀌면 별도 앱으로 설치되어 기존 초안과 회고를 자동으로 가져오지 않는다. 키체인 서비스 이름이 `Lifelog`로 변경되어 기존 사용자는 토큰을 다시 입력해야 한다.

1. 공개 인증서 `.local/Lifelog-CA.cer`만 iPhone에 전달해 프로파일을 설치한다. 설정 → 일반 → 정보 → 인증서 신뢰 설정에서 `Lifelog Local CA`를 켜고 Safari의 `https://MAC_IP:8443/health`에서 `{"status":"ok"}`를 확인한다. 검증 후 프로파일과 신뢰를 제거할 수 있다.
2. Xcode에서 `ios/Lifelog.xcodeproj`를 열고 Signing & Capabilities에 고유 Bundle ID와 HealthKit 지원 Team을 지정한다. iPhone의 개발자 모드와 컴퓨터 신뢰를 켠 뒤 해당 기기에서 Run한다.
3. 앱에 `https://MAC_IP:8443`과 본인의 토큰을 입력한다. 개인 토큰은 Keychain에 저장된다. 시뮬레이터에서도 `https://localhost:8443`처럼 HTTPS 주소를 사용한다. 이전 버전에서 HTTP 주소를 썼다면 업데이트 전에 미전송 초안을 확인한다. 주소가 바뀌면 [이전 연결의 초안](../architecture/overview.md#모바일-초안과-회고-보존)을 복원할 수 없다.

## Android 앱 실행

Android Studio에서 `android/`를 열고 `app`을 실행한다. 서버 요약·자가 기록은 API 28 이상, Health Connect 조회는 Android 14(API 34) 이상에서 지원한다. APK 빌드에는 JDK 21과 Android SDK 36.1이 필요하다.

```sh
(cd android && ./gradlew :app:assembleDebug)
```

디버그 앱을 로컬 서버에 연결하려면 기기 보안 설정에서 공개 개발 CA(`.local/Lifelog-CA.cer`)를 설치하고 서버 HTTPS 주소와 토큰을 입력한다. Android 토큰은 메모리에만 보관한다. 재시작 후 같은 주소와 토큰을 입력하면 네트워크 연결 없이도 [초안과 회고](../architecture/overview.md#모바일-초안과-회고-보존)를 복원할 수 있다. Health Connect에 기록을 제공하는 앱을 연결하고 세 항목의 읽기 권한을 허용한 뒤 최근 7일을 조회한다.
