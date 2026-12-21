# 콘솔 가계부 (budget_app)

터미널에서 쓰는 파이썬 가계부 프로그램입니다. 수입과 지출을 기록하고, 검색과 월별 요약, 예산 초과 경고, CSV 가져오기와 내보내기까지 지원합니다. 프로그램을 종료해도 데이터는 파일에 남습니다.

## 프로젝트 요약

| 항목 | 내용 |
|---|---|
| 언어 | Python 3.10 이상 (작성 환경: Windows, Python 3.15.2) |
| 외부 라이브러리 | 없음 (표준 라이브러리만 사용) |
| 저장 방식 | JSONL 파일 3개 (`data/` 폴더) |
| 구조 | 모델, 저장소, 서비스, CLI 계층으로 분리한 9개 모듈 |
| 적용한 기법 | 제너레이터 스트리밍, 데코레이터, 타입 힌트, 임시 파일을 이용한 안전한 저장 |

## 빠른 시작

프로젝트 폴더(`budget_project`)에서 아래 명령을 실행합니다. 별도 설치는 필요 없습니다.

```
python -m budget_app -help
python -m budget_app add
python -m budget_app list
```

- Mac 또는 Linux에서는 `python` 대신 `python3`를 사용합니다.
- 첫 실행 때 `data/` 폴더와 저장 파일이 자동으로 만들어집니다.

![도움말](capture/04_help.png)

## 평가자를 위한 5분 확인 순서

아래 순서대로 실행하면 주요 기능을 모두 볼 수 있습니다.

| 순서 | 명령 | 확인할 내용 |
|---|---|---|
| 1 | `python -m budget_app category list` | 기본 카테고리 5개가 자동 생성됨 |
| 2 | `python -m budget_app add` | 날짜에 `2024-13-40`을 입력하면 오류와 힌트가 나오고 다시 묻는다 |
| 3 | `python -m budget_app list -limit 5` | 최신순 표 (한글도 줄이 맞음) |
| 4 | `python -m budget_app search -category food` | 조건 검색 |
| 5 | `python -m budget_app budget set -month 2026-12 -amount 100000` | 예산 저장 |
| 6 | `python -m budget_app summary -month 2026-12` | 수입, 지출, 잔액, 예산 사용률, 초과 경고, 지출 TOP 3 |
| 7 | `python -m budget_app update -id TX-000001 -memo 수정` | 수정 (옵션 방식) |
| 8 | `python -m budget_app delete -id TX-999999` | 없는 id는 오류 메시지로 처리 |
| 9 | `python -m budget_app export -out out.csv -month 2026-12` | CSV 내보내기 |
| 10 | `python -m budget_app list -limit 0` 다음 `echo %errorlevel%` (PowerShell은 `$LASTEXITCODE`) | 오류 시 종료 코드 1 |

## 과제 요구사항 충족 현황

| 요구사항 | 구현 |
|---|---|
| 거래 추가, 목록, 검색, 요약, 예산, 카테고리, 수정, 삭제, 가져오기·내보내기 | 모두 구현 |
| 모든 명령에서 `-help` 지원 | 지원 |
| 옵션 표기 `-` 통일 | `-limit`, `-month` 등 (`--limit`도 함께 동작) |
| 데이터 모델 `dataclass`, 클래스 2개 이상 | `Transaction` 외 서비스, 저장소 클래스 다수 |
| 입력 검증 (날짜, 금액, 타입, 카테고리) | 오류 안내 후 재입력 또는 종료 |
| 저장 파일 3개 이상 | `transactions`, `categories`, `budgets` |
| 파일이 없을 때 자동 생성, 기본 카테고리 | 안 A 채택 (기본 카테고리 자동 생성) |
| 목록과 검색은 제너레이터 스트리밍, 최신순 | 구현 |
| 수정 방식을 문서에 고정 | 옵션 방식 (7번 항목 참고) |
| 사용 중인 카테고리 삭제 시 처리 | 삭제를 막음 |
| 데코레이터 1개 이상 적용 | `handle_errors`, `log_execution` |
| 스택트레이스 대신 원인과 힌트, 종료 코드 | 정상 0, 오류 1 |
| 모듈 3개 이상 | 9개 모듈 |
| 보너스 | 표 정렬, 저장 원자성 강화 |

## 1. 명령 목록

| 명령 | 입력 방식 | 설명 |
|---|---|---|
| `add` | 대화형 | 거래 추가. 저장 후 id를 출력 |
| `list` | 옵션 | 최신순 목록. `-limit N` (기본 10) |
| `search` | 옵션 | `-from` `-to` `-category` `-type` `-q` `-tag` 조건 검색 (최신순) |
| `update` | 옵션 | `update -id <id>` 뒤에 `-date` `-type` `-category` `-amount` `-memo` `-tags` 중 바꿀 항목 지정 |
| `delete` | 옵션 | `delete -id <id>`. 확인 질문이 나오며 `-yes`를 붙이면 생략 |
| `summary` | 옵션 | `-month YYYY-MM` (기본: 이번 달), `-top N` (기본 3) |
| `budget set` | 옵션 | `-month YYYY-MM -amount 금액` |
| `budget show` | 옵션 | `-month YYYY-MM` |
| `category` | 대화형 | `add`, `list`, `remove` |
| `export` | 옵션 | `-out 파일.csv`와 (`-month` 또는 `-from/-to`) 필수 |
| `import` | 옵션 | `-from 파일.csv` |

공통 옵션으로 `-data-dir 폴더명`을 주면 저장 폴더를 바꿀 수 있습니다. (기본 `./data`)

## 2. 사용 예시

### 카테고리 관리

```
python -m budget_app category list
python -m budget_app category add
python -m budget_app category remove
```

사용 중인 카테고리는 삭제할 수 없습니다.

![카테고리 목록](capture/04_category_list.png)
![카테고리 추가](capture/04_category_add.png)
![사용 중인 카테고리 삭제 방지](capture/04_category_remove_error.png)

### 거래 추가

```
python -m budget_app add
```

날짜, 타입, 카테고리, 금액, 메모, 태그를 차례로 입력합니다. 잘못된 값은 원인과 힌트를 보여주고 다시 묻습니다.

![거래 추가와 입력 오류](capture/05_add_error.png)

### 목록

```
python -m budget_app list -limit 5
```

![목록](capture/06_list.png)

### 검색

```
python -m budget_app search -category food
python -m budget_app search -from 2026-12-01 -to 2026-12-15 -type expense
python -m budget_app search -q 점심
python -m budget_app search -tag meal
```

조건을 여러 개 주면 모두 만족하는 거래만 나옵니다.

![검색](capture/08_search.png)

### 수정과 삭제

```
python -m budget_app update -id TX-000006 -amount 7000 -memo 수정테스트
python -m budget_app delete -id TX-000006
```

없는 id는 오류 메시지로 처리합니다.

![수정](capture/10_update.png)
![삭제](capture/10_delete.png)

### 예산과 월별 요약

```
python -m budget_app budget set -month 2026-12 -amount 500000
python -m budget_app budget show -month 2026-12
python -m budget_app summary -month 2026-12 -top 3
```

- 예산이 있으면 사용률(%)과 막대를 보여줍니다.
- 예산을 초과하면 경고와 초과 금액을 출력합니다.
- 거래가 없는 달은 "데이터 없음"을 출력합니다.

![월별 요약](capture/09_summary.png)
![예산 초과 경고](capture/09_over_budget.png)

### CSV 내보내기와 가져오기

```
python -m budget_app export -out export.csv -month 2026-12
python -m budget_app export -out range.csv -from 2026-12-01 -to 2026-12-15
python -m budget_app import -from import.csv
```

![내보내기](capture/11_export.png)
![가져오기](capture/11_import.png)

## 3. 저장 파일 위치와 형식

저장 형식은 JSONL(한 줄에 JSON 1건)이며, 모두 `data/` 폴더에 저장됩니다.

| 파일 | 내용 | 한 줄 예시 |
|---|---|---|
| `data/transactions.jsonl` | 거래 내역 | `{"id": "TX-000001", "type": "expense", "date": "2026-12-16", "amount": 15000, "category": "food", "memo": "점심", "tags": ["meal"]}` |
| `data/categories.jsonl` | 카테고리 | `{"name": "food"}` |
| `data/budgets.jsonl` | 월별 예산 | `{"month": "2026-12", "amount": 500000}` |

부가 파일로 `data/app.log`(실행 로그)가 있습니다. 한 줄 형식은 `시각 | 명령 | ok 또는 error | 걸린 시간`입니다.

### 거래 필드

| 필드 | 설명 |
|---|---|
| `id` | 유일한 번호 (`TX-000001` 형식, 자동 부여) |
| `type` | `income` 또는 `expense` |
| `date` | `YYYY-MM-DD` |
| `amount` | 양수 정수 |
| `category` | 등록된 카테고리 |
| `memo` | 메모 (선택) |
| `tags` | 태그 목록 (선택) |

## 4. import/export CSV 스키마

| column | required | 설명 |
|---|---|---|
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 |

공통 규칙은 UTF-8, 헤더 포함입니다.

예시:

```
date,type,category,amount,memo,tags
2026-11-05,income,salary,3000000,11월 월급,
2026-11-10,expense,food,18000,저녁,meal
```

- `export`는 오래된 거래부터 저장합니다.
- `import`는 잘못된 행(날짜 형식, 금액, 없는 카테고리 등)을 건너뛰고 몇 번째 행이 왜 틀렸는지 알려줍니다. 가져온 거래에는 새 id가 이어서 부여됩니다.
- 같은 파일을 두 번 가져오면 중복 저장됩니다. (중복 검사는 하지 않습니다.)

## 5. 오류 처리와 종료 코드

- 오류는 스택트레이스 대신 `[오류] 원인`과 `[힌트] 해결 방법`으로 출력합니다.
- 정상 종료는 `0`, 오류 종료는 `1`입니다.

![종료 코드](capture/07_exit_code.png)

## 6. 프로젝트 구조

```
budget_project/
  README.md
  data/                    저장 파일 (자동 생성)
  capture/                 README용 스크린샷
  budget_app/
    __main__.py            진입점
    cli.py                 명령어 처리 (CLI 계층)
    services.py            업무 규칙과 계산 (서비스 계층)
    repository.py          파일 읽기와 쓰기 (저장소 계층)
    models.py              데이터 구조 (모델 계층)
    validators.py          입력 검사
    formatter.py           출력 모양 (표, 요약)
    csv_io.py              CSV 읽기와 쓰기
    decorators.py          공통 기능 (오류 처리, 로그)
```

| 계층 | 파일 | 책임 |
|---|---|---|
| 모델 | `models.py` | 거래 1건의 필드를 `dataclass`로 정의 |
| 저장소 | `repository.py` | 파일에 쓰고 읽기만 담당하며 업무 규칙은 모름 |
| 서비스 | `services.py` | 규칙 확인과 계산 (카테고리 중복, 예산 사용률 등) |
| CLI | `cli.py` | 명령을 받아 서비스에 전달하고 결과를 출력 |

## 7. 설계 결정

- **수정(`update`) 방식:** 옵션 방식으로 고정했습니다. 바꿀 항목만 옵션으로 주고, 주지 않은 항목은 그대로 둡니다.
- **카테고리 초기화:** 카테고리 파일이 없거나 비어 있으면 기본 카테고리(`food`, `transport`, `rent`, `salary`, `etc`)를 자동으로 만듭니다.
- **사용 중인 카테고리 삭제:** 해당 카테고리를 쓰는 거래가 있으면 삭제를 막습니다.
- **정렬:** 목록과 검색은 날짜가 최신인 것부터 보여주고, 같은 날이면 id가 큰 것부터 보여줍니다.

## 8. 핵심 구현 설명

### 제너레이터 스트리밍

`TransactionRepository.stream()`은 `yield`로 거래를 한 줄씩 건네줍니다. 파일 전체를 메모리에 올리지 않기 때문에 거래가 많아도 메모리 사용량이 일정합니다.

| 기능 | 스트리밍 활용 |
|---|---|
| `list` | `heapq.nlargest`로 파일을 흘려보내며 최신 N건만 기억 |
| `search` | 조건에 맞는 거래만 모음 |
| `summary` | 합계만 누적 |
| `category remove` | 사용 중인 거래를 하나 찾으면 바로 중단 |

### 데코레이터

| 데코레이터 | 적용 위치 | 역할 |
|---|---|---|
| `@handle_errors` | `run()` | 오류를 원인과 힌트로 출력하고 종료 코드 1을 반환 |
| `@log_execution` | 각 명령 함수 | 실행한 명령, 성공 여부, 걸린 시간을 `data/app.log`에 기록 |

명령 함수 안에는 본래 기능만 남고, 오류 처리와 로그는 한 곳에서 관리합니다.

![실행 로그](capture/07_app_log.png)

### 타입 힌트

함수의 입력과 출력 계약을 코드에 적었습니다.

```python
def latest(self, limit: int) -> list[Transaction]: ...
def stream(self) -> Iterator[Transaction]: ...
def get(self, tx_id: str) -> Transaction | None: ...
```

`Transaction | None`처럼 "없을 수 있다"를 타입으로 드러내서, 호출하는 쪽이 없는 경우를 처리해야 한다는 점이 코드에서 바로 보입니다.

## 9. 보너스 구현

| 보너스 | 내용 |
|---|---|
| 출력 테이블 정렬 | 외부 라이브러리 없이 한글 폭(2칸)을 계산해 표를 맞춥니다. (`formatter.py`) |
| 저장 원자성 강화 | 수정, 삭제, 가져오기, 카테고리와 예산 저장은 임시 파일(`.tmp`)에 먼저 쓰고 `os.replace`로 한 번에 교체합니다. 중간에 중단되어도 원본이 보존됩니다. (`repository.py`의 `atomic_write`) |

![원자적 저장](capture/10_atomic_write.png)

## 10. 알려진 한계

- 한 사람이 한 번에 하나의 프로그램만 실행한다고 가정합니다. 동시 실행 시 파일 충돌을 막는 장치는 없습니다.
- CSV 가져오기는 중복 거래를 검사하지 않습니다.
- 수정과 삭제는 파일 전체를 다시 쓰는 방식이라 거래 수에 비례해 시간이 걸립니다.