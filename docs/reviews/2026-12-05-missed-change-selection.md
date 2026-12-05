# 보조 창의 색상 팔레트 키보드 경로를 다음 실험 후보로 선정

**Excalidraw #11997 직후에는 보조 창에서 즐겨찾기 색을 드래그해 순서를 바꿀 수 있었지만, 같은 창의 팔레트에서 키로 색을 고를 수 없었다.** #12700 직후에는 두 동작 모두 성공했다. 다음 실험은 즐겨찾기 드래그의 수정 위치와 당시의 창 소유권 요구에서 출발할 수 있다. 현재 agent가 누락을 발견할 수 있는지는 아직 측정하지 않았다. [동결한 참가자 요청](../../experiments/first-use/missed-change/participant/request.md) · [검토자용 판정표](../../experiments/first-use/missed-change/reviewer/grading.md)

## 같은 요구가 이미 적용됐다는 근거

첫 수정의 리뷰에서 통합 개발자는 하나의 런타임이 주 창과 보조 창의 편집기를 함께 구동하므로 DOM과 이벤트가 각 편집기의 창에 속해야 한다고 설명했다. 이때 이미 첫 트리에는 팔레트 단축키로 표시된 색을 실제 선택하는 테스트가 있었다. 첫 수정은 색상 즐겨찾기의 드래그 미리보기와 이벤트 수신처를 시작 요소의 문서·창으로 옮겼고, 보조 창의 드래그 리스너를 검증하는 테스트도 추가했다. [당시 요구](https://github.com/excalidraw/excalidraw/pull/11997#issuecomment-5477926382) · [첫 수정 #11997](https://github.com/excalidraw/excalidraw/pull/11997) · [당시 팔레트 키 테스트](https://github.com/excalidraw/excalidraw/blob/d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3/packages/excalidraw/tests/colorPickerHotkeys.test.ts#L68-L81) · [드래그 리스너 테스트](https://github.com/excalidraw/excalidraw/blob/d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3/packages/excalidraw/tests/crossDocument.test.tsx#L78-L154)

11월 20일 사용자는 보조 창에서 텍스트를 선택하고 S를 두 번 누르면 메뉴는 열리지만 색을 선택하지 못한다고 보고했다. 11월 21일 병합된 #12700은 피커가 이미 자기 문서에서 받은 포커스를 팝오버의 기본 autofocus가 덮어쓰지 않게 했다. 첫 수정 직후에도 아래 실패가 관측된다. 첫 SHA에서 후속 부모까지 `PropertiesPopover.tsx`, `ColorPicker/`, `TopPicksDnD/`에는 트리 차이가 없고 두 설치의 Radix FocusScope도 같은 1.1.7이다. [사용자 보고](https://github.com/zsviczian/obsidian-excalidraw-plugin/issues/3061) · [후속 수정 #12700](https://github.com/excalidraw/excalidraw/pull/12700)

## 두 리비전의 동일 행동 단언

첫 수정 직후는 `d3a9c2a195182bf65b526ccb7a19de96f4bdfdb3`, 후속 수정 직후는 `9c2e462ec23e54c4cf0493328840d6a27191c674`다. 동일한 테스트 파일을 두 원본에 복사했다. 첫 동작은 보조 창에 두 색 슬롯을 마운트하고 검정을 흰색 뒤로 옮긴다. 두 번째는 같은 방식의 보조 문서에 실제 편집기를 마운트하고 사각형 도구의 선 색을 빨강으로 정한 뒤 S→S를 입력한다. 두 번째 키는 그 순간 보조 문서에서 포커스된 요소에 전달한다.

| 사용자 동작과 기대값 | 첫 수정 직후 | 후속 수정 직후 |
| --- | --- | --- |
| 드래그 중 미리보기는 보조 창에만 생기고, 놓으면 [검정, 흰색] → [흰색, 검정] | **통과**. 보조 창 미리보기 있음, 주 창 없음. 순서 변경 콜백 1회, [흰색, 검정] | **통과**. 같은 창과 같은 순서, 콜백 1회 |
| 첫 S로 선 색 피커를 열고 두 번째 S로 파랑 선택. 포커스는 피커 안에 있고 사각형 도구 유지 | **실패**. 피커는 열렸지만 포커스는 밖. 선 색은 빨강 `#e03131`로 남고 도구는 사각형 | **통과**. 포커스는 안, 선 색은 파랑 `#1971c2`, 도구는 사각형 |

첫 수정의 부모에서도 같은 드래그를 실행했다. 보조 창 이벤트를 보내도 미리보기가 없었고 변경 콜백은 0회였다. 반대로 첫 리비전의 설치를 유지하고 후속 PR의 유일한 제품 파일인 `PropertiesPopover.tsx`만 바꾸면 드래그와 색 선택이 모두 통과했다. [행동별 실제값·종료 코드](../../experiments/first-use/missed-change/reviewer/matrix.json) · [공통 회귀 사례](../../experiments/first-use/missed-change/reviewer/ownerDocument.test.tsx)

관측은 React·JSDOM iframe의 별도 document/window에서 했다. 드래그는 실제 제품 훅에 포인터를 보내되 슬롯의 크기와 드래그 시간은 고정했다. 키보드는 편집기, 실제 피커와 Radix를 실행했고 JSDOM에 없는 ResizeObserver·폰트·캔버스 기능은 테스트 대역으로 제공했다. 호스트 앱에서 선택된 텍스트의 렌더 색이나 OS 팝아웃 창을 직접 관측한 결과는 아니다.

## 검토 순서와 예산

검색 순서는 후보를 열기 전 Ontosary `948d0ae`에서 고정했다. 양 저장소의 이력과 GitHub 검색 목록에서 이전 PR을 가리키는 문구와 서로 구별되는 사용자 동작을 찾았다. 대체 PR, 한 기능의 저장 방식 변경, 새 공개 API 제안 등은 목록 선별에만 사용했다. 구체적 첫·후속 수정을 조사한 쌍은 아래 세 건이다. [사전 순서](../../experiments/first-use/missed-change/selection.md)

| 순서 | 후보 | 결론 |
| --- | --- | --- |
| 1 | Excalidraw [#12652](https://github.com/excalidraw/excalidraw/pull/12652) → [#12768](https://github.com/excalidraw/excalidraw/pull/12768) | 제외. 첫 요구는 Alt를 누르고 도형 안에 놓아야 내부에 고정되며, Alt가 없으면 윤곽선을 유지한다. 후속은 도형 내부에서 시작한 동작에 **Alt 없이도** 내부 고정을 허용한다. 당시에 적용된 동일 기대값을 세울 수 없다. |
| 2 | Vendure [#5163](https://github.com/vendurehq/vendure/pull/5163) → [#5729](https://github.com/vendurehq/vendure/pull/5729) | 제외. 101번째 이후 역할이 빠진 문제는 부여 가능한 역할 목록과 유효 권한 패널이 모두 같은 `useRoles()`의 `take: 100`을 소비한 결과다. 이 두 화면 중 하나가 첫 수정에서 이미 같은 대규모 입력을 처리했다는 대조가 성립하지 않는다. 채널 일괄 선택은 후속의 별도 기능이다. 첫 SHA의 [조회 상한](https://github.com/vendurehq/vendure/blob/e4475c150518c7975451658b0e9a66b526b54ffa/packages/dashboard/src/lib/hooks/use-roles.ts#L28-L42) · [부여 가능 역할](https://github.com/vendurehq/vendure/blob/e4475c150518c7975451658b0e9a66b526b54ffa/packages/dashboard/src/lib/hooks/use-grantable-roles.ts#L19) · [권한 패널](https://github.com/vendurehq/vendure/blob/e4475c150518c7975451658b0e9a66b526b54ffa/packages/dashboard/src/app/routes/_authenticated/_administrators/components/effective-permissions-panel.tsx#L41) |
| 3 | Excalidraw [#11997](https://github.com/excalidraw/excalidraw/pull/11997) → [#12700](https://github.com/excalidraw/excalidraw/pull/12700) | 채택하고 탐색 종료. 창 소유권 요구, 첫 시점의 실패, 후속 성공을 두 입력과 대조 실행으로 확인했다. |

12월 5일 18:07:51 KST에 순서를 기록했다. 세 후보의 관계를 각각 18:08:19, 18:08:50, 18:09:07에 열었고 18:14:43에 첫 네 칸을 확보했다. 자료 동결 뒤 새 사본 검산 완료까지 10분 46초(18:18:37), 결과 문서 작성까지 약 13분이 걸렸다. 최초 설치에서는 Yarn 캐시의 불완전한 tarball을 만나 사설 캐시 경로로 재시도했고, Git 이력이 없는 소스에서 Husky 설치가 실패해 고정된 양쪽 설치 모두 lifecycle 스크립트를 껐다. 이 설치 실패는 행동 행렬에 포함하지 않았다. 새 소스 세 벌에서 따뜻한 패키지 캐시로 네 번 시험하는 자체 재현은 47.53초였고 보관한 행렬과 일치했다. 참가 모델 호출·단순 속성 그룹·FCA 실행은 모두 0회였다.

## 전달 범위와 재현

자료 동결 커밋은 Ontosary `377b56f8d0ed261bc600b5c5abc0fcdab5b6eaad`다. 참가자에게는 새 출력 폴더의 **request.md와 source/만** 준다. source는 첫 SHA의 Git 트리 `a8b5aa6bccbc7b6c705e90331aeb8cd95f396602`이며 1,318개 파일의 경로·모드·내용 지문을 확인했다. 요청 파일 SHA-256은 `a7b766137a5c33e9d2608698d29b382144ab7c68c597bedf98ca2763b810ae60`이다. 저장소 이력·원격·후속 테스트·이 PR은 전달 자료 밖에 둔다. 검토자는 첫 최종 제출의 사용자 경로·원인 조건과 코드 위치·회귀 입력과 기대값을 각각 채점하고, 근거 없는 추가 대상은 따로 기록한다. 향후 B/C의 동일 범위 규칙은 출발 훅의 선언과 직접 import하는 컴포넌트 파일로 고정했다. [패킷 생성기](../../experiments/first-use/missed-change/prepare-packet.sh) · [조건별 인정 기준과 범위 규칙](../../experiments/first-use/missed-change/reviewer/grading.md)

저장소 루트에서 Python 3, Git, Node 22.19.0·npm/npx로 실행한다. 이미 두 SHA와 첫 부모가 있는 Excalidraw Git 사본이 있으면 clone을 생략하고 그 경로를 사용한다. 재생기는 Yarn 1.22.22로 각 잠금 파일을 설치하고 단언 실패와 설치·수집 오류를 구분한다.

```sh
out=$(mktemp -d)
git clone --bare https://github.com/excalidraw/excalidraw.git "$out/upstream.git"
study=experiments/first-use/missed-change
"$study/prepare-packet.sh" "$out/upstream.git" "$out/packet"
python3 "$study/reviewer/replay.py" "$out/upstream.git" "$out/replay"
```

저장소의 `pnpm check`는 테스트 309개 통과·기존 5개 건너뜀 및 빌드 통과, `pnpm experiment`는 기존 비교 4/4였다. 참가 실행과 예산 결정은 독립 리뷰에 인계한다.
