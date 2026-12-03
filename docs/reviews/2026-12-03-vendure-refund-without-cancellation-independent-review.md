# 주문 취소 없는 환불 독립 리뷰

Vendure v3.5.0의 정산된 단일 결제에서 운영자가 주문 행 수량 2개 중 1개 금액만 환불하는 경로를 재현했다. 검토한 head는 `ef0fcc6`이다. 새 디렉터리에서 고정 리비전을 받아 공개 재현 명령을 실행했고 관측 JSON 전체가 보관본과 바이트 단위로 일치했다. [결과 PR #153](https://github.com/hyeonhb/ontosary/pull/153) · [사례와 재현 명령](2026-12-03-vendure-refund-without-cancellation.md)

## 같은 주문에서 체크 하나만 바꾸면

고정 템플릿에서 수량 입력과 ‘Return to stock’ 체크박스의 바인딩을 확인했다. 재현한 주문으로 다이얼로그를 두 번 초기화해 각각 환불 수량을 0에서 1로 올렸다. 아래 대조의 관측 지점은 다이얼로그가 제출하는 입력이다.

| 자동 선택된 체크의 최종 상태 | 환불 입력 | 취소 입력 |
| --- | --- | --- |
| 유지 | 같은 결제, 같은 행 1개, 155,880센트 | 주문 행 1개 × 수량 1 |
| 해제 | 같은 결제, 같은 행 1개, 155,880센트 | 빈 행 목록 |

체크 해제 사례는 상세 화면 메서드에서 로컬 HTTP Admin API까지 이어 실행했다. 관측된 mutation은 `RefundOrder` 한 건이었고 서버의 `OrderService` 호출은 환불 1회·취소 0회였다. 등록된 테스트 핸들러의 원래 콜백은 155,880센트를 받아 `Settled`와 환불 거래 ID `abc123`을 반환했다. 서버를 다시 조회했을 때 환불 행 수량은 1, 주문 행 수량은 2, 주문 상태는 `PaymentSettled`였다. UI는 템플릿 확인과 추출한 메서드 실행까지이며 외부 결제망은 사용하지 않았다. [사례 테스트](../../experiments/first-use/refund-without-cancellation/refund-case.e2e-spec.ts) · [전후 관측값](../../experiments/first-use/refund-without-cancellation/observation.json)

## Ontosary에 대한 판단

일반 검색 기록은 실행 결과보다 앞선 커밋에 있었다. 조사자는 주문 상세와 환불 대화상자가 있다는 점을 미리 알고 있었다. 기존 테스트의 결제 수단 설정과 핸들러 등록 배열을 따라 콜백 구현까지 찾았고, 실행으로 그 구현이 이 주문에서 받은 금액과 저장 결과를 확인했다. 일반 검색으로 놓친 코드 연결은 이 사례에서 확인되지 않았다. 검색에 든 197초에는 환경 준비가 겹쳐 있고 도구 조건 비용은 측정하지 않았다. [실행 전 검색 기록](https://github.com/hyeonhb/ontosary/blob/e65c42a/experiments/first-use/refund-without-cancellation/search.md)

이 사례는 여기서 마감한다. 단일 사례가 답한 업무 질문과 도구의 효과는 별개다. FCA 투자 여부를 다시 판단할 만한 근거는 일반 조사에서 실제로 빠진 수정 대상이 있고, 함수들이 공유하는 속성으로 그 대상을 찾을 수 있는 경우다. 이번 회차의 참가 모델 호출은 0회였다. 독립 검증에서 `pnpm check`는 309개 통과·5개 건너뜀, `pnpm experiment`는 4/4였다.
