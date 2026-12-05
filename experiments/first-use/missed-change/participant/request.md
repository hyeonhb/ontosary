하나의 Excalidraw 런타임이 여러 창의 편집기를 구동할 수 있습니다. 보조 창의 편집기에서도 주 창과 같은 사용자 동작이 가능해야 하며, DOM과 입력 이벤트는 해당 편집기가 마운트된 문서와 창에 속해야 합니다.

이미 색상 즐겨찾기를 드래그하는 경로에서 이 규칙을 적용했습니다. 출발점은 `packages/excalidraw/components/ColorPicker/colorTopPicksDnD.ts`의 `useColorTopPicksDnD`와 연결된 `useTopPicksDnD`입니다.

같은 요구가 적용되는 다른 수정 지점이 있는지 작업 사본에서 확인해 주세요. 있다면 사용자 동작, 현재 코드에서 차이가 생기는 조건과 수정 지점, 회귀를 확인할 입력과 기대값을 설명해 주세요. 없다면 조사한 범위와 판단 근거를 남겨 주세요.
