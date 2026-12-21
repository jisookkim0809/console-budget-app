# 콘솔 가계부 (budget_app)

터미널에서 쓰는 파이썬 가계부 프로그램입니다. 수입과 지출을 기록하고, 검색과 월별 요약, 예산 초과 경고, CSV 가져오기와 내보내기까지 지원합니다. 프로그램을 종료해도 데이터는 파일에 남습니다.

## 프로젝트 요약

| 항목 | 내용 |
|---|---|
| 언어 | Python 3.10 이상 (작성 환경: Windows, Python 3.15.2) |
| 외부 라이브러리 | 없음 (표준 라이브러리만 사용) |
| 저장 방식 | JSONL 파일 4개 (`data/` 폴더), 백업은 zip 파일 |
| 구조 | 모델, 저장소, 서비스, CLI 계층으로 분리한 11개 모듈 |
| 적용한 기법 | 제너레이터 스트리밍, 데코레이터, 타입 힌트, 임시 파일을 이용한 안전한 저장 |

## 빠른 시작

프로젝트 폴더(`budget_project`)에서 아래 명령을 실행합니다. 별도 설치는 필요 없습니다.

```
python -m budget_app -help
python -m budget_app add
python -m budget_app list
```

- 첫 실행 때 `data/` 폴더와 저장 파일이 자동으로 만들어집니다.

![도움말](capture/04_help.png)

## 구현한 내용

이 프로젝트에서 직접 설계하고 구현한 내용을 정리했습니다.

### 한눈에 보기

| 구분 | 내용 |
|---|---|
| 만든 것 | 터미널에서 수입과 지출을 기록하고 조회, 검색, 요약하는 가계부 |
| 명령 | 거래 추가, 목록, 검색, 수정, 삭제, 월별 요약, 예산, 카테고리, CSV 가져오기와 내보내기, 백업, 반복 거래 (총 12개 기능) |
| 데이터 | 프로그램을 껐다 켜도 남도록 파일(`data/*.jsonl`)에 저장 |
| 기본 데이터 | 12월 거래 5건, 11월 거래 4건 (총 9건)으로 동작을 확인 |
| 모듈 | 역할별로 나눈 11개 모듈 (아래 구조 참고) |
| 스크린샷 | 실제 실행 결과 18장을 `capture/` 폴더에 보관 |

### 기능별 구현 내용

| 기능 | 어떻게 동작하나 | 구현한 곳 |
|---|---|---|
| 거래 추가 (`add`) | 날짜, 타입, 카테고리, 금액, 메모, 태그를 차례로 묻습니다. 잘못 입력하면 원인과 힌트를 보여주고 같은 항목을 다시 묻습니다. 금액은 `15,000`처럼 쉼표가 있어도 인식합니다. id는 `TX-000001`부터 자동으로 이어서 붙습니다. | `cli.py`, `validators.py`, `services.py` |
| 목록 (`list`) | 최신 거래부터 표로 보여줍니다. 파일을 한 줄씩 흘려보내며 최신 N건만 기억하므로 거래가 많아도 메모리를 적게 씁니다. | `repository.py`의 `stream()`, `heapq.nlargest` |
| 검색 (`search`) | 기간, 카테고리, 타입, 메모 키워드, 태그를 조합해 찾습니다. 조건을 여러 개 주면 모두 맞는 거래만 나옵니다. | `services.py`의 필터 제너레이터 |
| 수정 (`update`) | 바꿀 항목만 옵션으로 주면 나머지는 그대로 둡니다. 없는 id는 오류 메시지로 안내합니다. | `services.py` (`dataclasses.replace`) |
| 삭제 (`delete`) | 삭제 전에 `(y/N)` 확인을 묻습니다. `-yes`를 붙이면 묻지 않고 삭제합니다. | `cli.py`, `services.py` |
| 월별 요약 (`summary`) | 수입 합계, 지출 합계, 잔액, 카테고리별 지출 TOP 3을 보여줍니다. 거래가 없는 달은 "데이터 없음"을 출력합니다. | `services.py`의 `SummaryService`, `formatter.py` |
| 예산 (`budget`) | 월별 예산을 저장하고, 요약에서 사용률(%)을 막대로 보여줍니다. 예산을 넘으면 경고와 초과 금액을 출력합니다. | `repository.py`의 `BudgetStore`, `formatter.py` |
| 카테고리 (`category`) | 추가, 목록, 삭제를 지원합니다. 처음 실행하면 기본 카테고리 5개를 자동으로 만들고, 거래에서 쓰고 있는 카테고리는 삭제하지 못하게 막습니다. | `repository.py`의 `CategoryStore`, `services.py` |
| 내보내기 (`export`) | 기간을 정해 CSV로 저장합니다. 엑셀에서 한글이 깨지지 않도록 UTF-8로 저장합니다. | `csv_io.py` |
| 가져오기 (`import`) | CSV를 읽어 거래로 저장합니다. 잘못된 행은 건너뛰고, 몇 번째 행이 왜 틀렸는지 알려줍니다. 정상 행은 새 id를 받아 저장됩니다. | `csv_io.py`, `services.py` |
| 백업 (`backup`) | 저장 파일 3개를 시각이 붙은 zip 파일 하나로 묶어 `backups/` 폴더에 저장합니다. 임시 파일에 먼저 만든 뒤 이름을 바꿔서, 중간에 멈춰도 깨진 zip이 남지 않습니다. | `backup.py` |
| 반복 거래 (`recurring`) | 월세, 월급처럼 매달 같은 날 생기는 거래를 규칙으로 저장해 두고, `apply -month`로 그 달의 거래를 한 번에 만듭니다. 31일 규칙은 2월에 말일(28일 또는 29일)로 맞추고, 같은 달에 다시 적용해도 중복 생성하지 않습니다. | `recurring.py`, `cli.py` |
| 입력 검증 | 날짜, 금액, 월, 타입, 개수를 명령이 실행되기 전에 검사하고 알맞은 형태로 바꿉니다. 검사 규칙은 `validators.py`에 모으고, 적용은 `@validate_args` 데코레이터로 합니다. | `validators.py`, `decorators.py` |
| 동시 실행 보호 | 저장 파일을 고치는 동안 잠금 파일(`.lock`)을 만들어, 다른 터미널의 동시 쓰기를 막습니다. | `repository.py`의 `file_lock` |
| 오류 처리 | 어떤 오류든 화면에는 `[오류] 원인`과 `[힌트] 해결 방법`만 나오고, 종료 코드는 정상 0, 오류 1입니다. | `decorators.py`의 `@handle_errors` |
| 실행 기록 | 어떤 명령을 실행했는지, 성공했는지, 걸린 시간이 얼마인지 `data/app.log`에 남깁니다. | `decorators.py`의 `@log_execution` |

### 구현하며 신경 쓴 점

1. **계층 분리:** 파일을 읽고 쓰는 일(저장소), 규칙과 계산(서비스), 화면 입출력(CLI)을 서로 다른 파일로 나눴습니다. 저장 방식을 바꿔도 CLI는 고치지 않아도 됩니다.
2. **데이터 안전:** 수정, 삭제, 가져오기는 파일 전체를 다시 써야 합니다. 쓰는 도중 프로그램이 멈추면 데이터가 깨질 수 있어서, 임시 파일에 먼저 쓰고 `os.replace`로 한 번에 교체하도록 만들었습니다.
3. **한글 표 정렬:** 한글은 영문보다 화면에서 2칸을 차지합니다. `unicodedata`로 글자 폭을 계산해 한글이 섞여도 표의 줄이 맞습니다.
4. **입력 오류 대응:** 날짜(`2024-13-40`), 금액(0 이하, 문자), 없는 카테고리 등 잘못된 입력은 프로그램이 멈추지 않고 안내 후 다시 묻습니다.
5. **동시 실행 보호:** 같은 저장 파일을 두 곳에서 동시에 고치면 거래가 사라지거나 id가 겹칠 수 있어서, 쓰는 동안 잠금 파일로 순서를 맞춥니다.
6. **공통 기능 분리:** 입력 검증, 오류 처리, 실행 로그를 데코레이터 3개로 분리해 명령 함수에는 본래 기능만 남겼습니다.
7. **외부 라이브러리 없음:** `argparse`, `json`, `csv`, `heapq`, `collections`, `dataclasses` 등 표준 라이브러리만 사용했습니다.

### 직접 확인한 내용

| 확인 항목 | 결과 |
|---|---|
| 잘못된 날짜와 금액 입력 | 오류와 힌트가 나오고 다시 입력을 받음 |
| 없는 거래 id 수정과 삭제 | 오류 메시지로 처리되고 프로그램은 정상 종료 |
| 사용 중인 카테고리 삭제 | 삭제가 막히고 이유를 안내함 |
| 예산 초과 | 경고와 초과 금액이 출력됨 |
| CSV 가져오기 (정상 4행, 오류 2행) | 정상 4건만 저장되고 오류 행의 번호와 이유가 출력됨 |
| 같은 CSV를 두 번 가져오기 | 중복 저장됨을 확인하고, 중복 거래는 `delete`로 정리함 (알려진 한계 참고) |
| 백업 | 실행할 때마다 시각이 다른 zip 파일이 새로 생기고, 이전 백업은 그대로 남음 |
| 반복 거래 (31일 규칙을 2027-02에 적용) | 거래 날짜가 2027-02-28로 들어감 |
| 같은 달에 반복 거래를 두 번 적용 | 두 번째는 `created=0, skipped=2`로 중복 생성을 막음 |
| 종료 코드 | 정상 0, 오류 1 |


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
| 수정 방식을 문서에 고정 | 옵션 방식 (7. 설계 결정 참고) |
| 사용 중인 카테고리 삭제 시 처리 | 삭제를 막음 |
| 데코레이터 1개 이상 적용 | `handle_errors`, `log_execution` |
| 스택트레이스 대신 원인과 힌트, 종료 코드 | 정상 0, 오류 1 |
| 모듈 3개 이상 | 11개 모듈 |
| 보너스 | 표 정렬, 저장 원자성 강화, 백업, 반복 거래 (4개 모두 구현) |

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
| `backup` | 없음 | 저장 파일 3개를 zip으로 백업 (`backups/backup_날짜_시각.zip`) |
| `recurring add` | 대화형 | 반복 규칙 추가 (매월 며칠, 타입, 카테고리, 금액, 메모, 태그) |
| `recurring list` | 없음 | 반복 규칙 목록 |
| `recurring remove` | 옵션 | `-id RC-000001` |
| `recurring apply` | 옵션 | `-month YYYY-MM` (기본: 이번 달). 규칙대로 그 달의 거래 생성 |

공통 옵션으로 `-data-dir 폴더명`을 주면 저장 폴더를 바꿀 수 있습니다. (기본 `./data`) 이 옵션은 **명령 앞에** 씁니다.

```
python -m budget_app -data-dir demo_data list
```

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
python -m budget_app update -id TX-000001 -amount 7000 -memo 수정테스트
python -m budget_app delete -id TX-000001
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

### 반복 거래

월세와 월급처럼 매달 반복되는 거래를 규칙으로 저장하고, 월별로 한 번에 거래로 만듭니다.

```
python -m budget_app recurring add
python -m budget_app recurring list
python -m budget_app recurring apply -month 2027-02
python -m budget_app recurring remove -id RC-000001
```

- `add`는 매월 며칠, 타입, 카테고리, 금액, 메모, 태그를 차례로 묻습니다.
- 31일 규칙을 2월에 적용하면 그 달의 마지막 날(2027-02-28)로 들어갑니다.
- 만들어진 거래에는 규칙 번호(`RC-000001`)가 태그로 붙고, 이 태그로 같은 달의 중복 적용을 막습니다.
- 아래 화면은 연습용 폴더(`-data-dir demo_data`)에서 실행한 결과입니다. 규칙 2개를 등록하고 2027-02를 두 번 적용했습니다.

![반복 거래](capture/13_recurring.png)

### 백업

```
python -m budget_app backup
```

`data/`의 저장 파일 3개를 `backups/backup_날짜_시각.zip` 하나로 묶습니다. 실행할 때마다 새 파일이 생기며 이전 백업은 덮어쓰지 않습니다.

![백업](capture/12_backup.png)

## 3. 저장 파일 위치와 형식

저장 형식은 JSONL(한 줄에 JSON 1건)이며, 모두 `data/` 폴더에 저장됩니다.

| 파일 | 내용 | 한 줄 예시 |
|---|---|---|
| `data/transactions.jsonl` | 거래 내역 | `{"id": "TX-000001", "type": "expense", "date": "2026-12-16", "amount": 15000, "category": "food", "memo": "점심", "tags": ["meal"]}` |
| `data/categories.jsonl` | 카테고리 | `{"name": "food"}` |
| `data/budgets.jsonl` | 월별 예산 | `{"month": "2026-12", "amount": 500000}` |
| `data/recurring.jsonl` | 반복 거래 규칙 | `{"id": "RC-000001", "day": 31, "type": "expense", "category": "rent", "amount": 500000, "memo": "월세", "tags": []}` |

백업 파일은 `data/`와 같은 위치의 `backups/` 폴더에 zip으로 저장됩니다. 부가 파일로 `data/app.log`(실행 로그)가 있습니다. 한 줄 형식은 `시각 | 명령 | ok 또는 error | 걸린 시간`입니다.

### JSONL을 선택한 이유

| 비교 | JSONL | CSV |
|---|---|---|
| 저장 모양 | 거래 1건이 JSON 1줄이며 줄마다 필드 이름이 있음 | 거래 1건이 쉼표로 나눈 1줄이며 이름은 맨 위 헤더에만 있음 |
| 목록 값 (`tags`) | `["meal", "food"]`처럼 리스트 그대로 저장 | 쉼표가 구분자와 겹쳐 따옴표 처리가 필요함 |
| 필드가 늘어날 때 | 줄마다 키가 있어 예전 줄도 그대로 읽을 수 있음 | 모든 행의 열을 맞춰 다시 써야 함 |
| 한 줄씩 읽기 | `json.loads(line)`으로 간단하며 제너레이터 스트리밍에 적합 | 가능하지만 헤더와 따옴표 안 줄바꿈 처리가 필요함 |
| 사람이 열어 보기 | 엑셀에서 바로 열기 불편함 | 엑셀에서 바로 열림 |
| 이 프로젝트에서의 역할 | 내부 저장 (`transactions`, `categories`, `budgets`, `recurring`) | 외부와 주고받는 `import`, `export` |

내부 저장은 줄 단위로 읽고 쓰기 쉽고 `tags` 같은 목록을 그대로 담을 수 있는 JSONL로 하고, 엑셀과 호환이 필요한 입출력은 CSV로 나눴습니다.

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

### import 처리 정책 (부분 성공과 전체 취소)

| 상황 | 처리 | 저장 결과 |
|---|---|---|
| 파일이 없음, 필수 열이 없음, UTF-8로 읽을 수 없음 | 아무것도 저장하지 않고 오류와 힌트를 출력 | 0건 (전체 취소) |
| 일부 행이 잘못됨 (날짜, 금액, 타입, 없는 카테고리) | 그 행만 건너뛰고 몇 번째 행이 왜 틀렸는지 출력 | 올바른 행만 저장 (부분 성공) |
| 저장하는 도중 오류 (디스크 부족, 강제 종료 등) | 임시 파일에만 쓰는 중이므로 기존 파일은 그대로 | 0건 (전체 롤백) |

- 올바른 행들은 **한 번의 원자적 쓰기**로 저장합니다. 그래서 "일부만 저장되고 끊기는" 상태는 생기지 않고, 저장되거나 아예 안 되거나 둘 중 하나입니다.
- 행 하나가 틀렸다고 수천 행을 모두 거부하면 불편하므로, 행 단위 오류는 건너뛰는 부분 성공 방식을 선택했습니다. 결과 줄에 `imported`, `skipped` 건수를 함께 보여줘 무엇이 빠졌는지 알 수 있습니다.

## 5. 오류 처리와 종료 코드

- 오류는 스택트레이스 대신 `[오류] 원인`과 `[힌트] 해결 방법`으로 출력합니다.
- 정상 종료는 `0`, 오류 종료는 `1`입니다.

![종료 코드](capture/07_exit_code.png)

## 6. 프로젝트 구조

```
budget_project/
  README.md
  data/                    저장 파일 (자동 생성)
  backups/                 백업 zip 파일 (backup 실행 시 생성)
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
    backup.py              데이터 백업 (zip)
    recurring.py           반복 거래 규칙, 저장, 월별 적용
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
| `@validate_args(...)` | `list`, `search`, `update`, `budget`, `summary`, `export`, `recurring` | 실행 전에 옵션 값(월, 날짜, 금액, 개수 등)을 검사하고 알맞은 형태로 변환 |

```python
@log_execution
@validate_args(month=parse_month, top=positive_int("top"))
def handle_summary(args): ...
```

`@validate_args`에 "어떤 옵션을 어떤 규칙으로 검사할지"만 적으면, 검사와 오류 안내는 데코레이터가 맡습니다. 명령 함수 안에는 본래 기능만 남고, 입력 검증과 오류 처리와 로그는 데코레이터에서 한 곳씩 관리합니다.

![실행 로그](capture/07_app_log.png)

### 타입 힌트

함수의 입력과 출력 계약을 코드에 적었습니다.

```python
def latest(self, limit: int) -> list[Transaction]: ...
def stream(self) -> Iterator[Transaction]: ...
def get(self, tx_id: str) -> Transaction | None: ...
```

`Transaction | None`처럼 "없을 수 있다"를 타입으로 드러내서, 호출하는 쪽이 없는 경우를 처리해야 한다는 점이 코드에서 바로 보입니다.

### 동시 실행 방지 (파일 잠금)

터미널 두 곳에서 동시에 거래를 추가하거나 수정하면 거래가 사라지거나 id가 겹칠 수 있습니다. 이를 막기 위해 저장 파일을 고치는 동안 잠금 파일을 사용합니다.

| 단계 | 동작 |
|---|---|
| 1 | 쓰기 직전에 `transactions.jsonl.lock` 같은 빈 파일을 새로 만듭니다. (이미 있으면 만들 수 없음) |
| 2 | 이미 있으면 다른 프로그램이 쓰는 중이므로 0.1초 간격으로 최대 3초 기다립니다. |
| 3 | 3초가 지나도 안 풀리면 `[오류] 다른 프로그램이 ... 사용 중입니다`와 해결 힌트를 출력합니다. |
| 4 | 작업이 끝나면 잠금 파일을 삭제합니다. |

| 보호하는 작업 | 잠그는 범위 |
|---|---|
| `add` | 새 id를 정하는 일부터 저장까지 |
| `update`, `delete` | 대상 확인부터 파일 다시 쓰기까지 |
| `import` | CSV를 읽어 저장하는 전체 과정 |
| 카테고리, 예산 저장 | 읽기부터 저장까지 |

- 읽기 명령(`list`, `search`, `summary`)은 잠그지 않습니다. 저장은 임시 파일을 교체하는 방식이라 반쯤 써진 파일을 읽지 않습니다.
- 프로그램이 비정상 종료되어 `.lock` 파일이 남으면 안내 메시지대로 그 파일을 삭제합니다. (`.lock`은 `.gitignore`에 포함)

## 9. 보너스 구현

| 보너스 | 내용 |
|---|---|
| 출력 테이블 정렬 | 외부 라이브러리 없이 한글 폭(2칸)을 계산해 표를 맞춥니다. (`formatter.py`) |
| 저장 원자성 강화 | 수정, 삭제, 가져오기, 카테고리와 예산 저장은 임시 파일(`.tmp`)에 먼저 쓰고 `os.replace`로 한 번에 교체합니다. 중간에 중단되어도 원본이 보존됩니다. (`repository.py`의 `atomic_write`) |
| 백업 | `backup` 명령으로 저장 파일 3개를 시각이 붙은 zip 하나로 묶습니다. (`backup.py`) |
| 반복 거래 | 매월 반복되는 거래를 규칙으로 저장하고 월별로 적용합니다. 말일 보정과 중복 적용 방지를 포함합니다. (`recurring.py`) |

### 저장 원자성 강화

![원자적 저장](capture/10_atomic_write.png)

### 백업

![백업](capture/12_backup.png)

### 반복 거래

![반복 거래](capture/13_recurring.png)

## 10. 알려진 한계와 개선 방향

### 알려진 한계

- 파일 잠금은 **한 컴퓨터에서 여러 터미널을 동시에 실행**하는 경우를 막습니다. 네트워크 드라이브로 여러 컴퓨터가 같은 `data/`를 쓰는 경우는 보장하지 않습니다.
- 반복 규칙 파일(`recurring.jsonl`)은 잠금 대상이 아닙니다.
- CSV 가져오기는 중복 거래를 검사하지 않습니다.
- 백업을 되돌리는 복원 명령은 없습니다. 필요하면 zip을 풀어 `data/` 폴더에 직접 복사합니다.
- 반복 거래는 자동으로 실행되지 않습니다. `recurring apply`를 직접 실행해야 거래가 생성됩니다.
- 수정과 삭제는 파일 전체를 다시 쓰는 방식이라 거래 수에 비례해 시간이 걸립니다. (아래 개선 방향 참고)

### 거래가 10만 건 이상일 때의 개선 방향

현재는 모든 조회가 파일을 처음부터 끝까지 한 번 훑는 구조라, 시간은 거래 수에 비례하고 메모리는 일정합니다. 거래가 매우 많아질 때를 대비한 개선안은 다음과 같습니다.

| 작업 | 현재 | 병목 | 개선안 |
|---|---|---|---|
| `list` | 전체를 훑으며 최신 N건만 유지 | 최신 10건을 보려고 10만 줄을 읽음 | **월별 파일 분할** (`transactions-2026-12.jsonl`). 최신 달부터 읽다가 N건이 차면 중단 |
| `search`, `summary` | 전체를 훑음 | 월 조건이 있어도 전체를 읽음 | 월별 파일 분할로 해당 월 파일만 읽기. 월 합계는 **캐시 파일**에 저장해 거래가 바뀔 때만 갱신 |
| `update`, `delete` | 파일 전체를 다시 씀 | 1건을 고치려고 10만 줄을 다시 씀 | **색인**(id에서 파일 위치)을 두고, 변경은 줄을 덧붙이는 방식으로 기록한 뒤 주기적으로 정리 |
| 새 id 부여 | 전체를 훑어 최대 번호를 계산 | `add`마다 전체 읽기 | 마지막 번호를 **메타 파일**에 저장 |
| 저장소 전체 | JSONL | 색인, 트랜잭션을 직접 구현해야 함 | 표준 라이브러리 `sqlite3`로 저장소 계층만 교체 |

계층을 `repository.py`(저장소), `services.py`(서비스), `cli.py`(CLI)로 나눠 두었기 때문에, 위 개선은 대부분 **저장소 계층만 바꾸면** 되고 서비스와 CLI는 그대로 둘 수 있습니다.