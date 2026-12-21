import functools
import json
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any


def handle_errors(func: Callable[..., int]) -> Callable[..., int]:
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> int:
        try:
            return func(*args, **kwargs)
        except json.JSONDecodeError:
            print("[오류] 저장 파일의 내용이 손상되었습니다.")
            print("[힌트] data 폴더의 .jsonl 파일에서 깨진 줄을 확인하세요.")
        except ValueError as e:
            print(f"[오류] {e}")
            print("[힌트] -help로 사용법을 확인하세요.")
        except OSError as e:
            print(f"[오류] 파일을 읽거나 쓸 수 없습니다: {e}")
            print("[힌트] data 폴더 위치와 쓰기 권한을 확인하세요.")
        except (KeyboardInterrupt, EOFError):
            print("\n[취소] 입력을 중단했습니다.")
        except Exception as e:
            print(f"[오류] 예기치 못한 문제가 발생했습니다: {type(e).__name__}")
            print("[힌트] 입력값과 저장 파일을 확인한 뒤 다시 시도하세요.")
        return 1

    return wrapper


def write_log(data_dir: str, message: str) -> None:
    try:
        folder = Path(data_dir)
        folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with (folder / "app.log").open("a", encoding="utf-8") as f:
            f.write(f"{now} | {message}\n")
    except OSError:
        pass


def log_execution(func: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start = time.perf_counter()
        status = "ok"
        try:
            return func(*args, **kwargs)
        except BaseException:
            status = "error"
            raise
        finally:
            elapsed = time.perf_counter() - start
            data_dir = getattr(args[0], "data_dir", "data") if args else "data"
            write_log(data_dir, f"{func.__name__} | {status} | {elapsed:.3f}s")

    return wrapper


def validate_args(**rules: Callable[[Any], Any]) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """명령 함수가 실행되기 전에 옵션 값을 검사하고 알맞은 형태로 바꿔 준다.

    예: @validate_args(month=parse_month) 는 args.month 가 있을 때만 검사한다.
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(args: Any, *rest: Any, **kwargs: Any) -> Any:
            for name, check in rules.items():
                value = getattr(args, name, None)
                if value is not None:
                    setattr(args, name, check(value))
            return func(args, *rest, **kwargs)

        return wrapper

    return decorator