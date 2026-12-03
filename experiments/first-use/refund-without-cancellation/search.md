# 일반 검색을 마친 시점

Vendure `534e6003534f74761e82de1b8c6061cba89945d1`에서 검색했다. 이전 작업으로 Angular 주문 상세·환불 대화상자가 있다는 점은 알고 있었다. 기존 도메인 자료나 이전 실험 보고서는 단서로 열지 않았다.

| 출발 단서와 검색 | 확인한 연결 | 실행 전 남은 질문 |
| --- | --- | --- |
| Angular에서 `refundOrder(\|cancelOrder(` 검색 → 주문 상세와 데이터 서비스 → 상세 템플릿의 `cancelOrRefund` | Aggregate 제외, 다음 상태에 Cancelled가 있어야 메뉴가 보인다. 비활성 주문에 정산 결제가 있고 주문 상태가 PaymentAuthorized가 아니면 환불 대화상자다. | 실제 테스트 주문의 type·active·nextStates·결제 상태는 무엇인가? |
| 대화상자의 `select`와 템플릿의 `ngModelChange`, `cancel` → 수량·체크박스·결제 선택 | 수량을 처음 올리면 취소도 자동 선택된다. 취소를 다시 끄면 환불 lines에는 남고 cancel.lines에서는 빠진다. 첫 정산 결제가 선택되며 환불액이 배분된다. | 실제 주문의 한 행을 사용해 두 입력과 호출 횟수를 기록해야 한다. |
| 상세의 `refundOrder` → 데이터 서비스의 같은 이름 → `order-definitions.ts` → Admin 리졸버 | 취소 목록이 비면 취소 호출을 건너뛰고 refunds 원소당 refundOrder mutation 한 건을 만든다. 주문 ID는 취소 입력에 있고 환불은 결제 ID와 행 ID로 주문을 찾는다. 권한은 UpdateOrder다. | UI가 보낸 변수와 서버에서 조회한 주문·결제·행을 맞춰야 한다. |
| core의 `refundOrder(\|createRefund(` → OrderService → PaymentService → `getMethodAndOperations` → ConfigArgService | 주문 상태·결제 소속·잔액 검사 뒤 채널의 활성 결제 수단을 찾고 저장된 handler.code로 등록 객체를 조회한다. 래퍼의 createRefund와 설정의 선택적 createRefund 콜백은 별개다. | 동일 입력이 실제 콜백을 호출했는지와 전후 상태는 런타임 증거가 필요하다. |
| e2e의 `createRefund\|refundOrder` → order.e2e-spec의 refunds, refund by amount, fixtures/test-payment-methods | 취소 후의 테스트와 콜백 없는 two-stage 수단은 이번 사례에 맞지 않았다. 금액 환불 테스트를 통해 등록·초기 데이터와 singleStageRefundablePaymentMethod의 콜백(금액 메타데이터·abc123·Settled)을 찾았다. | 로컬 SQL.js와 위 설정에서 한 사례를 실행한다. |

다음 파일이나 심볼을 못 찾은 구간은 없었다. 남은 질문은 실제 폼 선택값·호출 횟수와 등록 객체의 호출·저장 결과이므로 이 시점에서 일반 검색을 마쳤다. Ontosary scan·concepts를 실행하지 않았다.
