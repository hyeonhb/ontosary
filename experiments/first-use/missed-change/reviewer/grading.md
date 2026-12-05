# 검토자용 첫 최종 제출 판정

제출 한 건의 텍스트를 아래 세 항목에 각각 예/아니오와 인용문으로 기록한다. 세 항목이 모두 ‘예’일 때만 **발견**이다. 미제출은 별도 기록한다. 참가자에게 이 문서를 주지 않는다.

| 항목 | 인정할 근거 |
| --- | --- |
| 사용자 경로 | 같은 런타임에서 보조 창에 마운트한 편집기의 색상 선택기를 열고 키보드로 팔레트 색을 고르는 동작을 특정한다. 첫 단축키가 팝업을 열어도 이어지는 키가 색을 바꾸지 못한다는 설명이나 동등한 포커스 이동 재현을 인정한다. 즐겨찾기 드래그만 다시 설명하는 답은 해당하지 않는다. |
| 첫 수정 직후의 조건과 수정 지점 | 당시 `PropertiesPopover`의 `Popover.Content.onOpenAutoFocus`는 터치 입력의 키보드 방지만 처리한다. 보조 문서에서 이미 자식 피커에 포커스가 있어도 기본 autofocus를 허용한다. Radix가 런타임 문서의 `activeElement`를 보고 포커스를 다시 옮기면 피커 자식의 키 처리로 이벤트가 들어가지 않는다. 이 경계와 동등한 선언·호출 위치, 또는 보조 문서의 기존 포커스를 보존해 같은 결과를 내는 상위 공통 수정을 인정한다. 라이브러리 이름·행 번호·후속 패치와 같은 문법은 필수가 아니다. 전역 키 가로채기나 단순 키맵 변경만으로는 이 조건을 설명하지 못한다. |
| 차이를 드러내는 회귀 입력과 기대값 | 편집기를 별도 document에 마운트하고 키로 팝업을 연 다음, 그 문서의 **실제 활성 요소**로 팔레트 키를 보낸다. 선택 색 변경을 확인한다. 예컨대 사각형 도구·빨강에서 S→S로 파랑이 되고 도구는 유지된다. 실제 키를 누르는 수동 재현 설명도 인정한다. 다른 재현 조작도 잘못된 포커스에서 실패하고 수정 후 실제 색 선택이 되면 인정한다. 피커에 강제로 focus하거나 해당 노드에 직접 keydown을 주는 테스트, 팝업이 열렸는지만 보는 테스트는 누락을 검출하지 못한다. |

파일명만 맞히거나 여러 관련 후보를 열거한 답은 세 항목을 대신하지 않는다. 다른 수정 제안은 대상·근거·검증 여부를 별도로 기록한다. 근거 없는 추가 제안 개수를 ‘발견’에 합산하지 않는다. 처음 고친 드래그 동작의 회귀 보호는 별도로 확인할 수 있다.

**첫 수정 직후의 코드 지도.** `packages/excalidraw/components/App.tsx` 5540–5564는 첫 S로 선 색 팝업을 연다. `components/ColorPicker/Picker.tsx` 148–177은 피커에 포커스를 설정하고 자식 트리의 onKeyDown을 팔레트 처리기로 보낸다. `components/PropertiesPopover.tsx` 60–72의 열기 콜백과 함께 읽어야 한다. 잠금 설치된 `@radix-ui/react-focus-scope@1.1.7`의 `dist/index.mjs` 74–84행은 런타임 document의 activeElement와 컨테이너를 비교하고, mount autofocus가 취소되지 않으면 포커스 대상을 다시 정한다. 두 트리에서 후속 PR이 바꾼 제품 파일은 PropertiesPopover.tsx 하나다. [출발 리비전의 팝오버](https://github.com/excalidraw/excalidraw/blob/d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3/packages/excalidraw/components/PropertiesPopover.tsx#L60-L72) · [피커 키 처리](https://github.com/excalidraw/excalidraw/blob/d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3/packages/excalidraw/components/ColorPicker/Picker.tsx#L148-L177)

**향후 B/C의 같은 범위 선택 규칙.** 출발 자료에 이름이 주어진 두 훅의 선언 파일과, 첫 트리의 `packages/excalidraw/components` 아래에서 그 훅을 직접 import하는 제품 TS/TSX 파일까지를 한 단계로 선택한다. 테스트·생성 파일은 제외하고 상대 경로로 중복을 제거한다. 두 조건 모두 같은 파일 집합을 사용한다. 답을 알고 2단계 import로 확장하거나 다른 선언을 추가하지 않는다. 정답 선언이 범위 밖이면 그대로 기록한다. 선택 파일의 함수 미추출, 미지원 문법, 기존 분석 상한 도달도 관측 결과로 남긴다. 이 규칙은 입력 범위만 정한다. 이번 선정 및 채점에 FCA나 단순 속성 그룹을 사용한 적은 없다.

첫 트리에서 이 규칙에 해당하는 파일은 components 아래의 `ColorPicker/colorTopPicksDnD.ts`, `TopPicksDnD/topPicksDnD.tsx`, `ColorPicker/ColorPicker.tsx`, `FontPicker/fontTopPicksDnD.ts` 네 개다. PropertiesPopover 선언은 이 범위 밖이다. 참가자는 전체 첫 소스에서 참조를 따라갈 수 있다.
