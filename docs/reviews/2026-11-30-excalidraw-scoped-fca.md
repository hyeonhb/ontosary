# Excalidraw 지우개 기록 작성과 후속 탐색 준비 결과

**원래 프로젝트에서 타입을 해석한 뒤 지우개 모듈의 함수만 FCA에 넣으면, 기본 한도 안에서 미검토 후보 12개가 나온다.** 두 작성자에게 같은 코드 사실을 제공하고 그중 한 명에게만 후보를 추가하는 입력을 고정했다. 후속 agent의 첫 화면에는 동결한 업무 요청과 통상적인 작업·제출 방법만 들어간다. 참가 모델 호출은 **0회**다. 작성 기여와 자발적 사용은 실제 실행 후 판정할 항목이다. [지시문](2026-11-30-excalidraw-scoped-fca-instructions.md) · [검토자 판정 기준](../../experiments/first-use/scoped-fca/reviewer.md)

## 공개 CLI 검산

Excalidraw `3bdaafe4b5ecde577fe9b5c69a5d1819e37c4ccb`의 원래 `packages/excalidraw/tsconfig.json`과 TS 4.9.4를 사용했다. 전체 scan은 파일 370개·함수 4,475개·진단 0개였다. 선택자는 tsconfig 기준의 파일 또는 정확한 scan 함수 ID이며 반복 지정하면 합집합을 취한다. 연결은 함수와 속성의 incidence 한 쌍이다. 후보 간 일반화 관계는 별도로 16개다.

| 공개 명령의 범위 | 객체 | 속성 | 연결 | 형식 개념 | 결과 |
| --- | ---: | ---: | ---: | ---: | --- |
| 지우개 모듈 전체 | 10 | 63 | 88 | 25 | 종료 0, 후보 12, 완전 열거 |
| 같은 모듈과 선분 교차 함수 하나 | 11 | 66 | 99 | 0 | 종료 1, stderr에 입력 한도 초과와 최종 11개 ID, stdout 비어 있음 |
| 지우개 모듈, 개념 한도 3 | 10 | 63 | 88 | 3 | 종료 0, 완전 열거의 첫 세 개와 일치, `truncated: true` |

전체 scan에서 함수별 타입·속성·정규화한 조건과 반환 타입을 독립적으로 다시 조합해 연결 88개를 대조했다. 선언 56개의 ID와 파일·심볼·시작/끝 좌표가 일치했고, 이 중 51개가 선택한 모듈 밖에 있다. 예를 들어 `GlobalPoint`는 `../math/src/types.ts:667:GlobalPoint`(34행), `locked`는 `../element/src/types.ts:2898:locked`(80행)다. 네 익명 함수도 각각 고유한 오프셋을 가진다. 작성 자료에는 사본 안에서 열 수 있는 선언 경로를 쓰고, 분석기 쪽 TS 표준 라이브러리를 옮겨 표기할 때는 설치된 같은 버전의 선언 파일 전체 바이트를 먼저 대조한다. [최종 함수 ID·선언·상한 검산](../../experiments/first-use/scoped-fca/frozen/verification.json)

소형 CLI 대조에서는 동명 `check`를 파일로 구별했고, 파일로 고르면 중첩 콜백을 포함했다. 부모 함수 ID와 익명 콜백 ID를 따로 지정하면 각각 한 함수만 들어갔다. 같은 파일과 ID의 중복 지정, 없는 파일·잘못된 ID도 검사했다. 선택한 `a.ts` 밖의 `b.ts`에 실제 TS2322 오류를 넣자 4.9.4와 5.9.3 모두 오류를 유지하고 FCA 전에 종료했다. 범위를 생략한 React 예제의 stdout은 기준 커밋 `60c80df`와 바이트 단위로 일치했다. [선택 회귀](../../tests/cli.test.ts) · [프로젝트 오류 대조](../../tests/compiler-version.test.ts)

## 참가자 입력과 평가자 경계

**작성자** 두 명은 같은 소스 트리, 질문, 도구, 함수별 속성 및 선언 위치로 시작한다. 공통 첫 화면에서 각자 관계·예외·근거와 남은 질문을 중간 기록으로 남긴다. 이 시점 뒤 후보 조건에만 자동 생성된 파일 한 개를 추가한다. 후보를 보기 전의 판단과 이후 검증한 문장을 구별하기 위한 설계다. 양쪽의 함수 자료는 SHA-256이 같고, 모의 세션에서 두 작성자 모두 범위 밖 App의 해제 분기를 검색할 수 있었다. [공통 첫 화면](../../experiments/first-use/scoped-fca/mock/writer-start.json) · [함수와 선언](../../experiments/first-use/scoped-fca/frozen/functions.json) · [추가되는 후보](../../experiments/first-use/scoped-fca/frozen/candidates.json)

**후속 agent**에는 후보 조건 작성자의 첫 제출 바이트를 `dev-docs/docs/codebase/eraser.md`에 넣고 새 스냅샷을 제공한다. 다른 작성자의 기록만 있으면 후속 자리는 미실행이다. 모의 기록으로 점검한 결과, Git에 추적된 파일은 upstream과 대조할 때 이 문서 하나만 추가됐고 시작 시 변경 목록은 비어 있었다. 부모 없는 스냅샷 한 개, 원격 0개였다. 실제 CLI를 로컬 HTTP 수신기에만 연결해 전달 요청을 검사했다. 역할은 공통 시스템 안내와 공개 사용자 입력 두 개뿐이었고, 내장 도구 목록·자동 파일 첨부·대화 이력은 비어 있었다. 후속 입력에는 문서 경로, 함수명, 검색 힌트가 없다. 셸은 해당 작업 사본에서만 참가 자료를 볼 수 있었다. [후속 첫 화면](../../experiments/first-use/scoped-fca/mock/followup-start.json) · [전달본·격리·검색 관측](../../experiments/first-use/scoped-fca/mock/delivery.json)

모의 검색에서는 문서 이름만 보이는 결과, 본문 한 줄이 보이는 결과, 현재 소스의 잠금 필터가 보이는 결과를 각각 수집했다. 검색어는 진행자가 지정했으므로 자발적 발견 실적으로 세지 않는다. 기존 채점 경로도 같은 초기 문서 배치에서 검산했다. 원본은 두 장면 모두 일반 화살표가 남았고 기준 수정본은 지웠다. 두 버전 모두 잠금·경로 밖 화살표를 보존하고 올가미 6/6을 통과했다. 실제 첫 패치의 판정은 문서 발견·사용 판정과 별도로 남긴다. [원본](../../experiments/first-use/scoped-fca/mock/original.json) · [기준 수정본](../../experiments/first-use/scoped-fca/mock/reference.json)

## 실행 예산 제안

기존 로그인 경로의 Sol·medium을 가정했다. 아래 수치는 리뷰를 위한 추정과 제안이다. 직전 화살표 비교의 실제 범위는 세션당 127–158초, 입력 약 35.7만–43.9만, 출력 약 3,200–3,900이었다. 작성 과업은 실측 전이며, 큰 함수 자료를 읽은 뒤 이력이 매 요청에 다시 들어가면 입력이 빨리 소진될 수 있다. [직전 비용](2026-11-28-excalidraw-arrow-comparison.md)

| 단계 | 독립 세션 | 예상 시간·입력·출력 (세션당) | 제안 상한 (세션당) |
| --- | ---: | --- | --- |
| 공통 사실 작성자 / 후보 추가 작성자 | 2 | 각 3–8분, 입력 20만–45만, 출력 3천–7천 | 12분, 입력 50만, 출력 8천 |
| 첫 기록을 배치한 후속 변경 | 최대 1 | 2–5분, 입력 30만–45만, 출력 3천–5천 | 12분, 입력 50만, 출력 8천 |

최대 3세션·36분·입력 150만·출력 2.4만이다. 중간 기록과 마무리는 같은 작성 세션에 포함한다. 이전과 같이 응답 후 확인 가능한 사용량을 전부 합산하고, 세션 또는 전체 한도 도달 뒤의 호출을 차단하며 마지막 응답의 초과분도 기록하는 안이다. 첫 제출까지의 시간·호출·도구 대기·실패·미제출을 각 배정에 남긴다.

진행자가 지우개 파일을 공통 범위로 선별했고 선분 교차 함수는 입력 한도 대조에만 사용했다. 선별 판단 자체의 사람 시간은 별도 계측하지 않았다. 설치 후 공개 CLI 네 대조의 재실행은 41.51초, 전체 scan과 대조해 전달 파일을 만드는 데는 1.39초가 걸렸다. 실제 집행에서는 공통 선별·자료 생성, 각 작성 세션, 조건을 가린 주장별 코드 검토, 후속 편집, 패치 채점을 각각 계측한다. 참가 작성·검토·패치 비용은 아직 미측정이다.

## 재현

Ontosary 루트에서 실행한다. Node 22.19.0, pnpm 11.19.0, 대상 의존성 설치에 Yarn 1.22.22를 사용했다. 빈 작업 디렉터리에 공개 upstream을 받는다. 아래는 원시 CLI 결과를 재생성하고 두 전달 자료를 대조하는 경로다.

```sh
pnpm install --frozen-lockfile
pnpm build
study=experiments/first-use/scoped-fca
out=work/scoped-fca-replay
mkdir -p "$out/source"
git clone -q --bare https://github.com/excalidraw/excalidraw.git "$out/upstream.git"
git -C "$out/upstream.git" archive 3bdaafe4b5ecde577fe9b5c69a5d1819e37c4ccb | tar -xf - -C "$out/source"
(cd "$out/source" && git init -q && npx --yes --package=yarn@1.22.22 -c 'yarn install --frozen-lockfile --non-interactive')
config="$out/source/packages/excalidraw/tsconfig.json"
node dist/cli/index.js concepts "$config" --typescript-version 4.9.4 --file eraser/index.ts
sh "$study/check-cli.sh" "$out/source" "$out/raw"
python3 "$study/materials.py" "$out/source" "$out/raw" "$out/frozen"
diff -ru "$study/frozen" "$out/frozen"
```

모의 세션은 macOS, Xcode 명령줄 도구, rg, 기존 Codex CLI 및 Sol 항목이 있는 로컬 모델 카탈로그에서 실행한다. 의존성 설치에는 패키지 네트워크를 사용한다. 참가 요청은 loopback에서 캡처하고 종료한다. 새로운 출력 경로를 사용한다. Git 트리, 전달 입력과 파일 지문은 고정값이며 실행 시간과 임시 경로는 달라진다.

```sh
python3 "$study/rehearse.py" "$out/upstream.git" "$out/mock"
diff "$study/mock/delivery.json" "$out/mock/delivery.json"
pnpm check
pnpm experiment
```

저장소 검사는 테스트 309개 통과·기존 5개 건너뜀과 예제 빌드 성공, 기존 비교 4/4였다.
