import argparse
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from budget_app.backup import create_backup
from budget_app.decorators import handle_errors, log_execution
from budget_app.formatter import format_summary, format_table
from budget_app.recurring import RecurringService, parse_day
from budget_app.services import (
    BudgetService,
    CategoryService,
    SummaryService,
    TransactionService,
)
from budget_app.validators import (
    parse_amount,
    parse_date,
    parse_month,
    parse_tags,
    parse_type,
)


def add_help(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-h", "-help", "--help", action="help", help="사용법 보기")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="budget_app", add_help=False)
    add_help(parser)
    parser.add_argument("-data-dir", "--data-dir", default="data", help="저장 폴더")
    commands = parser.add_subparsers(dest="command", required=True)

    category = commands.add_parser("category", add_help=False, help="카테고리 관리")
    add_help(category)
    category.add_argument("action", choices=["add", "list", "remove"])

    add_cmd = commands.add_parser("add", add_help=False, help="거래 추가")
    add_help(add_cmd)

    list_cmd = commands.add_parser("list", add_help=False, help="거래 목록 (최신순)")
    add_help(list_cmd)
    list_cmd.add_argument(
        "-limit", "--limit", type=int, default=10, help="출력 개수 (기본 10)"
    )

    search = commands.add_parser("search", add_help=False, help="거래 검색 (최신순)")
    add_help(search)
    search.add_argument("-from", "--from", dest="date_from", help="시작일 YYYY-MM-DD")
    search.add_argument("-to", "--to", dest="date_to", help="종료일 YYYY-MM-DD")
    search.add_argument("-category", "--category", help="카테고리")
    search.add_argument("-type", "--type", help="income 또는 expense")
    search.add_argument("-q", "--query", help="메모에 포함된 단어")
    search.add_argument("-tag", "--tag", help="태그")

    update = commands.add_parser("update", add_help=False, help="거래 수정 (옵션 방식)")
    add_help(update)
    update.add_argument("-id", "--id", dest="tx_id", required=True, help="거래 id")
    update.add_argument("-date", "--date", help="날짜 YYYY-MM-DD")
    update.add_argument("-type", "--type", help="income 또는 expense")
    update.add_argument("-category", "--category", help="카테고리")
    update.add_argument("-amount", "--amount", help="금액")
    update.add_argument("-memo", "--memo", help="메모")
    update.add_argument("-tags", "--tags", help="태그 (쉼표로 구분)")

    delete = commands.add_parser("delete", add_help=False, help="거래 삭제")
    add_help(delete)
    delete.add_argument("-id", "--id", dest="tx_id", required=True, help="거래 id")
    delete.add_argument(
        "-yes", "--yes", action="store_true", help="확인 질문 없이 삭제"
    )

    budget = commands.add_parser("budget", add_help=False, help="월 예산 설정/조회")
    add_help(budget)
    budget_actions = budget.add_subparsers(dest="budget_action", required=True)

    budget_set = budget_actions.add_parser("set", add_help=False, help="예산 설정")
    add_help(budget_set)
    budget_set.add_argument("-month", "--month", required=True, help="YYYY-MM")
    budget_set.add_argument("-amount", "--amount", required=True, help="예산 금액")

    budget_show = budget_actions.add_parser("show", add_help=False, help="예산 조회")
    add_help(budget_show)
    budget_show.add_argument("-month", "--month", required=True, help="YYYY-MM")

    summary = commands.add_parser("summary", add_help=False, help="월별 요약")
    add_help(summary)
    summary.add_argument("-month", "--month", help="YYYY-MM (기본: 이번 달)")
    summary.add_argument(
        "-top", "--top", type=int, default=3, help="지출 TOP N (기본 3)"
    )

    export = commands.add_parser("export", add_help=False, help="CSV로 내보내기")
    add_help(export)
    export.add_argument("-out", "--out", required=True, help="저장할 CSV 파일")
    export.add_argument("-month", "--month", help="YYYY-MM")
    export.add_argument("-from", "--from", dest="date_from", help="시작일 YYYY-MM-DD")
    export.add_argument("-to", "--to", dest="date_to", help="종료일 YYYY-MM-DD")

    import_cmd = commands.add_parser("import", add_help=False, help="CSV 가져오기")
    add_help(import_cmd)
    import_cmd.add_argument(
        "-from", "--from", dest="source", required=True, help="가져올 CSV 파일"
    )

    recurring = commands.add_parser("recurring", add_help=False, help="반복 거래 관리")
    add_help(recurring)
    recurring_actions = recurring.add_subparsers(dest="recurring_action", required=True)

    rec_add = recurring_actions.add_parser("add", add_help=False, help="규칙 추가")
    add_help(rec_add)

    rec_list = recurring_actions.add_parser("list", add_help=False, help="규칙 목록")
    add_help(rec_list)

    rec_remove = recurring_actions.add_parser("remove", add_help=False, help="규칙 삭제")
    add_help(rec_remove)
    rec_remove.add_argument("-id", "--id", dest="rule_id", required=True, help="규칙 id")

    rec_apply = recurring_actions.add_parser(
        "apply", add_help=False, help="월별 거래 생성"
    )
    add_help(rec_apply)
    rec_apply.add_argument("-month", "--month", help="YYYY-MM (기본: 이번 달)")

    backup = commands.add_parser("backup", add_help=False, help="데이터 백업 (zip)")
    add_help(backup)
    return parser


def ask(prompt: str, parse: Callable[[str], Any]) -> Any:
    while True:
        try:
            return parse(input(prompt).strip())
        except ValueError as e:
            print(f"[오류] {e}")
            print("[힌트] 다시 입력해 주세요.")


@log_execution
def handle_category(args: argparse.Namespace) -> None:
    service = CategoryService(args.data_dir)
    if args.action == "list":
        for name in service.names():
            print(f"- {name}")
    elif args.action == "add":
        name = input("카테고리명: ").strip()
        service.add(name)
        print(f"[저장 완료] category={name}")
    else:
        name = input("삭제할 카테고리명: ").strip()
        service.remove(name)
        print(f"[삭제 완료] category={name}")


@log_execution
def handle_add(args: argparse.Namespace) -> None:
    service = TransactionService(args.data_dir)
    names = service.categories.load()

    def parse_category(text: str) -> str:
        if text not in names:
            raise ValueError(f"등록되지 않은 카테고리입니다. 사용 가능: {', '.join(names)}")
        return text

    date = ask("날짜(YYYY-MM-DD): ", parse_date)
    type_ = ask("타입(income/expense): ", parse_type)
    category = ask("카테고리: ", parse_category)
    amount = ask("금액(양수): ", parse_amount)
    memo = input("메모(선택): ").strip()
    tags = ask("태그(쉼표로 구분, 없으면 엔터): ", parse_tags)

    t = service.add(type_, date, category, amount, memo, tags)
    print(f"[저장 완료] id={t.id}")


@log_execution
def handle_list(args: argparse.Namespace) -> None:
    if args.limit <= 0:
        raise ValueError("limit은 1 이상의 정수여야 합니다.")
    rows = TransactionService(args.data_dir).latest(args.limit)
    if not rows:
        print("[안내] 저장된 거래가 없습니다. add로 먼저 추가하세요.")
        return
    print(format_table(rows))


@log_execution
def handle_search(args: argparse.Namespace) -> None:
    date_from = parse_date(args.date_from) if args.date_from else None
    date_to = parse_date(args.date_to) if args.date_to else None
    type_ = parse_type(args.type) if args.type else None
    if date_from and date_to and date_from > date_to:
        raise ValueError("-from 날짜는 -to 날짜보다 늦을 수 없습니다.")

    rows = TransactionService(args.data_dir).search(
        date_from, date_to, args.category, type_, args.query, args.tag
    )
    if not rows:
        print("[안내] 조건에 맞는 거래가 없습니다.")
        return
    print(format_table(rows))
    print(f"\n총 {len(rows)}건")


@log_execution
def handle_update(args: argparse.Namespace) -> None:
    changes: dict[str, Any] = {}
    if args.date is not None:
        changes["date"] = parse_date(args.date)
    if args.type is not None:
        changes["type"] = parse_type(args.type)
    if args.category is not None:
        changes["category"] = args.category
    if args.amount is not None:
        changes["amount"] = parse_amount(args.amount)
    if args.memo is not None:
        changes["memo"] = args.memo
    if args.tags is not None:
        changes["tags"] = parse_tags(args.tags)

    t = TransactionService(args.data_dir).update(args.tx_id, changes)
    print(f"[수정 완료] id={t.id}")
    print(format_table([t]))


@log_execution
def handle_delete(args: argparse.Namespace) -> None:
    service = TransactionService(args.data_dir)
    target = service.get(args.tx_id)
    if target is None:
        raise ValueError(f"존재하지 않는 거래 id입니다: {args.tx_id}")

    if not args.yes:
        print(format_table([target]))
        answer = input("정말 삭제하시겠습니까? (y/N): ").strip().lower()
        if answer != "y":
            print("[취소] 삭제하지 않았습니다.")
            return

    service.delete(args.tx_id)
    print(f"[삭제 완료] id={target.id}")


@log_execution
def handle_budget(args: argparse.Namespace) -> None:
    month = parse_month(args.month)
    service = BudgetService(args.data_dir)
    if args.budget_action == "set":
        amount = parse_amount(args.amount)
        service.set(month, amount)
        print(f"[저장 완료] {month} 예산 {amount:,}원")
    else:
        amount = service.get(month)
        if amount is None:
            print(f"[안내] {month} 예산이 설정되지 않았습니다. budget set으로 설정하세요.")
        else:
            print(f"{month} 예산: {amount:,}원")


@log_execution
def handle_summary(args: argparse.Namespace) -> None:
    month = parse_month(args.month) if args.month else datetime.now().strftime("%Y-%m")
    if args.top <= 0:
        raise ValueError("top은 1 이상의 정수여야 합니다.")
    summary = SummaryService(args.data_dir).summarize(month, args.top)
    print(format_summary(summary))


@log_execution
def handle_export(args: argparse.Namespace) -> None:
    month = parse_month(args.month) if args.month else None
    date_from = parse_date(args.date_from) if args.date_from else None
    date_to = parse_date(args.date_to) if args.date_to else None
    path = Path(args.out)
    count = TransactionService(args.data_dir).export_csv(
        path, month, date_from, date_to
    )
    print(f"[완료] {path} ({count} records)")


@log_execution
def handle_import(args: argparse.Namespace) -> None:
    result = TransactionService(args.data_dir).import_csv(Path(args.source))
    print(f"[완료] imported={result.imported}, skipped={result.skipped}")
    for message in result.errors[:10]:
        print(f"  - {message}")
    if len(result.errors) > 10:
        print(f"  ... 외 {len(result.errors) - 10}건")


@log_execution
def handle_recurring(args: argparse.Namespace) -> None:
    service = RecurringService(args.data_dir)
    action = args.recurring_action

    if action == "add":
        names = service.transactions.categories.load()

        def parse_category(text: str) -> str:
            if text not in names:
                raise ValueError(
                    f"등록되지 않은 카테고리입니다. 사용 가능: {', '.join(names)}"
                )
            return text

        day = ask("매월 며칠(1-31): ", parse_day)
        type_ = ask("타입(income/expense): ", parse_type)
        category = ask("카테고리: ", parse_category)
        amount = ask("금액(양수): ", parse_amount)
        memo = input("메모(선택): ").strip()
        tags = ask("태그(쉼표로 구분, 없으면 엔터): ", parse_tags)
        rule = service.add(day, type_, category, amount, memo, tags)
        print(f"[저장 완료] id={rule.id} (매월 {rule.day}일)")
    elif action == "list":
        rules = service.rules()
        if not rules:
            print("[안내] 등록된 반복 규칙이 없습니다. recurring add로 추가하세요.")
            return
        for r in rules:
            print(
                f"{r.id} | 매월 {r.day:>2}일 | {r.type} | {r.category} "
                f"| {r.amount:,}원 | {r.memo}"
            )
    elif action == "remove":
        rule = service.remove(args.rule_id)
        print(f"[삭제 완료] id={rule.id}")
    else:
        month = (
            parse_month(args.month) if args.month else datetime.now().strftime("%Y-%m")
        )
        result = service.apply(month)
        if result.created:
            print(format_table(result.created))
        print(
            f"[완료] {month} 적용: created={len(result.created)}, "
            f"skipped={len(result.skipped)}"
        )
        for message in result.skipped:
            print(f"  - {message}")


@log_execution
def handle_backup(args: argparse.Namespace) -> None:
    path = create_backup(args.data_dir)
    print(f"[백업 완료] {path}")


@handle_errors
def run() -> int:
    args = build_parser().parse_args()
    if args.command == "category":
        handle_category(args)
    elif args.command == "add":
        handle_add(args)
    elif args.command == "list":
        handle_list(args)
    elif args.command == "search":
        handle_search(args)
    elif args.command == "update":
        handle_update(args)
    elif args.command == "delete":
        handle_delete(args)
    elif args.command == "budget":
        handle_budget(args)
    elif args.command == "summary":
        handle_summary(args)
    elif args.command == "export":
        handle_export(args)
    elif args.command == "recurring":
        handle_recurring(args)
    elif args.command == "backup":
        handle_backup(args)
    else:
        handle_import(args)
    return 0