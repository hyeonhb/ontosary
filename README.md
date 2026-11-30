# Ontosary

기존 TypeScript 프로젝트를 **AI agent가 도메인을 이해하고 수정하기 좋은 프로젝트로 점진적으로 전환**하도록 돕는 오픈소스 개발자 도구의 첫 PoC입니다. 코드 근거와 연결한 개념·관계·규칙의 모델을 지향하며, 온톨로지는 지식을 표현하는 수단이고 FCA는 모델 구축을 돕는 후보 발견 수단입니다. 전면 재작성이나 특정 온톨로지 표준을 요구하지 않습니다.

현재는 정적 코드 사실 추출, FCA 형식 개념 후보, 유한 입력에서의 조건 비교를 구현했습니다. 후보는 승인된 업무 지식이 아니며, 조건의 차이는 버그 판정이 아닙니다. 별도 [Vendure 도메인 모델 실험](experiments/domain-model/README.md)은 검토 대기 모델과 근거 검증·FCA 대조를 제공합니다. [V2 탐색·검증 계약](experiments/domain-model/v2/README.md)의 R6/R7 보완은 [독립 재검토](docs/reviews/2026-11-08-domain-model-contract-independent-review.md)를 통과했습니다. agent의 변경 성능 개선은 아직 미검증입니다.

## 프로젝트 이해하기

[사람을 위한 문서](docs/guide/README.md)에서 문제의식과 구조를 도식으로 설명합니다. [핵심 아이디어](docs/guide/idea.md)는 온톨로지와 FCA의 역할을, [아키텍처 안내](docs/guide/architecture.md)는 구현된 코어와 합의된 다음 설계를 구분해 설명합니다. 개발 지시나 세션 이력을 먼저 읽지 않아도 따라갈 수 있는 지속 관리 문서입니다.

## 시작

Node.js 22.12 이상인 22.x, 24.x 또는 26 이상, pnpm 11.19.0을 사용합니다. 검증 환경은 Node 22.19.0입니다.

```sh
pnpm install --frozen-lockfile
pnpm build
pnpm ontosary scan ./examples/react-vite --json
pnpm ontosary concepts ./examples/react-vite --json
pnpm ontosary compare ./examples/react-vite canConsultFromCard canConsultFromDetail --assume-same-input --json
```

`pnpm ontosary`는 저장소의 `ontosary` CLI를 실행합니다. `bin`도 `dist/cli/index.js`에 선언되어 있습니다. npm에는 배포하지 않았고 `private: true`입니다. 분석 결과는 기본적으로 JSON이며 `--json`은 명시용 옵션입니다. 프로젝트 경로 대신 개별 `tsconfig.json` 경로도 지원합니다. `scan.files`는 실제 방문한 TS/TSX/MTS/CTS 구현 파일만 포함합니다. 제외된 JS 등은 `omissions`에 파일 경로·위치·이유를 기록하며, 타입 해석과 컴파일 진단에는 계속 참여할 수 있습니다. 이 파일 수는 전체 프로젝트 coverage 비율을 의미하지 않습니다.

`concepts`의 FCA 범위는 반복 가능한 `--file`과 `--function-id`로 지정합니다. `scan` 결과의 `functions[].evidence.file`(원래 tsconfig 기준) 또는 `functions[].id`를 그대로 사용하세요. 파일은 중첩 함수까지, ID는 그 함수 하나만 포함하고 중복 선택은 한 번만 셉니다. 예를 들어 `pnpm ontosary concepts ./tests/fixtures --file a.ts --file b.ts`는 두 파일의 동명 함수를 구분합니다. 타입 해석과 진단은 전체 프로젝트에서 수행합니다. 범위를 지정하면 `scope`가 함수·선언의 근거와 객체·속성·연결 수를 보고합니다. 입력 상한 초과는 종료 코드 1이며, `--max-concepts`(1–256)로 열거 수를 줄여 일부만 얻으면 종료 코드 0과 `truncated: true`를 반환합니다.

기본 분석 컴파일러는 TypeScript 5.9.3입니다. 대상 프로젝트에서 4.9.4를 확인했다면 `pnpm ontosary scan ./path/to/tsconfig.json --typescript-version 4.9.4`로 선택할 수 있습니다. 같은 옵션을 `concepts`와 `compare`에도 쓸 수 있습니다. 명시적으로 선택하면 JSON의 `compiler.requested`에 요청값, `compiler.used`에 실제 분석 버전이 표시됩니다. 요청한 패키지가 없거나 버전이 일치하지 않으면 종료 코드 1과 오류 JSON의 `compiler.used: null`을 반환합니다. 옵션을 생략했고 기본 패키지가 누락된 경우에도 요청값은 5.9.3으로 표시됩니다. [두 버전의 검증 범위](docs/reviews/2026-11-28-typescript-494-compatibility.md)

대표 결과의 일부:

```json
{
  "status": "Implies",
  "equivalent": false,
  "leftImpliesRight": true,
  "rightImpliesLeft": false,
  "direction": "left-to-right",
  "counterexample": { "arg0.status": "reserved" },
  "evaluatedAssignments": 3
}
```

`arg0.status`는 첫 번째 런타임 인자의 `status`입니다. 명시적 TypeScript `this` 매개변수가 있는 함수/메서드와 그 안의 조건은 현재 Unsupported입니다. `--assume-same-input`은 양쪽의 같은 인자 순서와 속성 경로가 동일 입력을 의미한다고 사용자가 명시하는 전제입니다. 이름·타입 유사성만으로 이 전제를 추론하지 않습니다. 서로 다른 유한 도메인은 `Unknown`입니다. 이 플래그는 동일 업무 정책을 구현해야 한다는 주장이 아닙니다.

`Equivalent`는 양방향 함의, `Implies`는 한 방향만의 함의, `Different`는 양방향 모두 성립하지 않는 경우입니다. 비동치는 `equivalent: false`로 확인합니다. `leftOnly`/`rightOnly`는 각 방향의 반례입니다.

동명 함수는 오류로 보고하며 `scan`의 전체 함수 ID를 지정해야 합니다. 종료 코드는 0=결과, 1=인수·프로젝트·컴파일 오류, 2=Unknown/Unsupported입니다. `scan`은 컴파일 오류가 있더라도 진단과 사실을 출력하고 1로 종료합니다.

## 예제와 검증

```sh
pnpm example:dev       # 터미널에 출력되는 로컬 주소에서 React 예제 확인
pnpm check             # 코어/예제 타입 검사 + Vitest + Vite production build
pnpm experiment        # 고정 사례 검증 후 experiments/results/*.json 갱신
```

Vehicle → Listing → ConsultationRequest를 연결한 예제입니다. 매물 카드와 상세 UI는 의도적으로 다른 조건을 사용합니다. `reserved`에서 카드 버튼만 비활성화되며, `available`에서는 둘 다 활성화, `sold`에서는 둘 다 비활성화됩니다. 상담 요청은 메모리에만 저장됩니다.

테스트는 동명 심볼·import alias, 동치·반례·enum·미지원 문법, 입력 상한, CLI 오류, 실제 예제 함수와 IR 평가의 일치, 512개 3×3 Formal Context의 전수 대조를 포함합니다.

## 구조

| 경로 | 책임 |
| --- | --- |
| `src/core/analyzer.ts` | TS 프로젝트 읽기, 타입·함수·참조·조건·소스 근거 추출 |
| `src/core/logic.ts` | 제한된 논리 IR 및 유한 열거 비교 |
| `src/core/fca.ts` | Formal Context, NextClosure, 후보 필터·일반화 관계 |
| `src/core/model.ts` | JSON 데이터 계약 |
| `src/cli/index.ts` | 인수·출력·종료 코드 |
| `examples/react-vite` | React 실험 대상, 코어와 독립 |
| `tests`, `experiments` | 회귀 테스트·재사용 가능한 사례·결과 |

## 현재 한계

- `strictNullChecks`가 필요합니다. 타입 선언과 런타임 입력이 일치한다는 전제가 있습니다.
- 함수 전체 비교는 동기 함수의 단일 반환식만 지원합니다. 호출·별칭·변이·분기·비동기·기본 매개변수 처리는 미지원입니다.
- `===`, `!==`, `&&`, `||`, `!`, 문자열 리터럴 유니온과 문자열 enum 입력을 유한 비교합니다. 두 컴파일러 모두 일반 `number`를 통해 선언 밖 값을 숫자 enum에 전달할 수 있어, 해당 입력의 비교는 `Unsupported`입니다. 숫자 범위·일반 문자열·SMT는 미지원입니다.
- enum 상수는 `E.A`처럼 enum 선언에 직접 해소되는 식별자 접근만 허용합니다(괄호·named import alias 포함). enum 타입의 변수·객체 별칭, optional chain, 호출·단언·non-null assertion·중첩 receiver·namespace 경로는 미지원입니다.
- 입력은 직접 매개변수 또는 한 단계의 필수 속성입니다. 선택적·계산된·중첩 속성, getter, 객체 유니온은 미지원입니다.
- 필드는 안정적인 plain data이고 독립적이라고 가정합니다. 런타임 proxy, 숨은 상관관계, 업무 제약을 증명하지 않습니다.
- 기본 FCA 한도는 객체 128 / 속성 64 / 개념 256입니다. 후보는 최소 2개 함수와 타입·속성·조건 필드 중 1개 이상을 공유해야 합니다. 개념 상한에 걸리면 `truncated: true`이며 전체 격자가 아닙니다.
- 논리 비교는 최대 4,096개 입력 조합을 열거합니다. 상한 초과는 `Unknown`입니다.
- React 의미·Hook/Server 경계, 재귀 project references, 외부 선언·라이브러리 본문, 승인 워크플로는 구현하지 않았습니다.

상세 지원 범위는 [ARCHITECTURE](docs/ARCHITECTURE.md), 관찰과 미검증 가설은 [RESEARCH](docs/RESEARCH.md), 다음 작업은 [PROGRESS](docs/PROGRESS.md)를 확인하세요.

## 개발 맥락

[AGENTS](AGENTS.md) · [PRODUCT](docs/PRODUCT.md) · [ROADMAP](docs/ROADMAP.md) · [DECISIONS](docs/DECISIONS.md) · [DEPENDENCIES](docs/DEPENDENCIES.md)

Apache-2.0 License. 의존성에는 각자의 라이선스가 적용됩니다.

기여 시 [CONTRIBUTING](CONTRIBUTING.md)의 GitHub Flow와 Conventional Commits 규칙을 따릅니다.


## 실제 corpus 관찰

공개 p-queue/date-fns 원본의 revision·라이선스·hash를 고정한 [실험 자료](experiments/corpus/README.md)와 [2026-11-07 관찰 보고서](docs/reviews/2026-11-07-corpus-observation.md)가 있다. 코드 사실 라벨 24개 중 22개 추출 일치/2개 명시적 미지원이며, 선정된 함수 전체 비교는 지원되지 않았다. 이 수치는 목적 표본의 관찰이며 사람의 업무 의미 승인이나 도구 효과 입증이 아니다.


2026-11-08에는 corpus 평가기의 claim/type 대조와 선언 이름/실제 사용 구분을 [V2](experiments/corpus/v2/README.md)로 보완했다. 당시 기본 corpus 명령은 V2였다. 역사적 V1은 `pnpm experiment:corpus:v1 <새 경로>`로 재현하며, 두 버전의 동일한 판정 개수를 같은 검사 결과로 해석하지 않는다.

현재 기본 `pnpm experiment:corpus <새 경로>`는 타입 선언 문맥의 R5 잔여 오류를 보완한 [V3](experiments/corpus/v3/README.md)를 실행한다. V2 라벨 24개는 그대로이며 과거 V2는 `pnpm experiment:corpus:v2 <새 경로>`로 재현한다.
