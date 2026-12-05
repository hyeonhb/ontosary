# Excalidraw 보조 창의 색상 선택 누락 선정 리뷰

**선정 통과.** 결과 PR의 `df23bad`에서 선정 근거, 재현 코드, 참가자 자료와 채점 기준을 검토했다. 검색 순서가 기록된 `948d0ae`가 자료 동결 `377b56f`보다 앞서고 동결 뒤 실험 파일 변경은 없었다. 공개 이력 세 쌍 중 첫 사례는 후속에서 조작 요건이 바뀌었고, 둘째는 두 화면에 같은 조회 상한이 있어 이미 성공하던 대조 경로를 세울 수 없었다. 세 번째 사례에서 탐색이 끝났다. 기록상 약 13분으로 합의한 두 시간 이내다. [선정 결과](2026-12-05-missed-change-selection.md) · [PR #156](https://github.com/hyeonhb/ontosary/pull/156)

## 실제로 빠졌던 동작인가

첫 수정이 병합되기 전 리뷰에는 한 런타임에 여러 편집기를 띄울 때 DOM과 입력 이벤트가 각 편집기의 문서에 속해야 한다는 설명이 있다. 당시 테스트에는 팔레트 키로 색을 선택하는 동작도 있었다. 후속 PR은 첫 수정을 직접 가리키고 보조 문서에서 피커의 포커스를 잃는 조건을 수정했다. [당시 리뷰](https://github.com/excalidraw/excalidraw/pull/11997#issuecomment-5477926382) · [당시 키 처리 테스트](https://github.com/excalidraw/excalidraw/blob/d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3/packages/excalidraw/tests/colorPickerHotkeys.test.ts#L68-L81) · [후속 수정](https://github.com/excalidraw/excalidraw/pull/12700)

고정된 세 소스 사본을 새로 만들고 잠긴 의존성을 설치해 재생기를 실행했다. 첫 수정의 부모에서는 즐겨찾기 드래그의 변경 콜백이 0회였다. 첫 수정 직후에는 드래그가 성공했고, 첫 S가 피커를 연 뒤 보조 문서의 실제 활성 요소로 두 번째 S를 보내면 색이 빨강으로 남았다. 후속 수정 직후에는 같은 입력으로 파랑이 선택됐고 드래그도 성공했다. 첫 리비전의 설치에서 팝오버 파일 하나만 교체한 대조도 두 동작을 통과했다. 결과 JSON은 보관본과 바이트 단위로 일치했다. 드래그는 제품 훅의 순서 변경 콜백, 키 입력은 JSDOM iframe의 React 편집기에서 사각형 도구의 현재 선 색을 관측했다. OS 팝아웃이나 선택된 텍스트의 실제 렌더링은 관측 범위 밖이다. [재현 코드](../../experiments/first-use/missed-change/reviewer/ownerDocument.test.tsx) · [검산한 행렬](../../experiments/first-use/missed-change/reviewer/matrix.json)

## 참가 자료와 다음 판단

패킷을 다시 생성했다. 최상위는 `request.md`와 `source/` 두 항목이며 요청 해시, 원본 1,318개 파일의 경로·모드·내용이 모두 동결본과 일치했다. 질문에는 최초 요구와 드래그 출발점이 있고 누락된 단축키와 후속 PR은 공개하지 않는다. 채점 기준은 첫 제출에서 사용자 경로, 실제 포커스가 달라지는 원인과 수정 지점, 그 차이를 드러내는 회귀 동작을 함께 요구한다. 피커에 직접 키를 보내는 시험은 잘못된 포커스를 우회한다. [참가 요청](../../experiments/first-use/missed-change/participant/request.md) · [채점 기준](../../experiments/first-use/missed-change/reviewer/grading.md)

동결한 두 훅과 직접 import하는 파일은 네 개다. 정답 선언 `PropertiesPopover`는 그 밖에 있다. 범위 안의 `ColorPicker.tsx`는 이 선언을 직접 import하고 렌더링한다. 기존 범위에서 그룹이 제공할 수 있는 도움은 조사자가 이런 연결을 찾아가도록 유도하는 것이다. **일반 조사 1회를 먼저 권한다.** 첫 제출이 세 기준을 충족하면 종료하고, 놓친 경우에만 기존 범위 그대로 B/C가 간접 단서를 줄 수 있는지 추가 일반 조사 A와 비교할지 판단한다. 이때 어느 파일을 이미 읽었는지와 이후 무엇이 새 판단을 낳았는지를 구분해야 한다.

수정 요청은 없다. 참가 호출과 A/B/C 비교는 0회였다. 검토한 head에서 `pnpm check`는 309개 통과·기존 5개 건너뜀, `pnpm experiment`는 기존 4/4였다.
