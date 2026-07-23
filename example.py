from timer_lib import set_timeout, set_interval, clear, pause, resume


def ping() -> None:
    print("ping")


set_timeout(ping, 3.0, auto_pause=True)

heartbeat = set_interval(ping, 1.0, auto_pause=True, identifier="heartbeat")


def with_args(name: str, n: int) -> None:
    print(f"{name} x{n}")


set_timeout(with_args, 2.0, auto_pause=False, args=("bomb", 5))


def toggle() -> None:
    pause("heartbeat")
    resume("heartbeat")
    clear("heartbeat")
