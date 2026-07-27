"""ToolChoice live runner 的共享异常类型。"""


class RunnerError(RuntimeError):
    """可定位、可归档的 runner 协议错误。"""


class UnknownOutcome(RunnerError):
    """传输结果未知，必须停止新调度。"""


class GlobalHardStop(RunnerError):
    """跨请求不变量漂移，必须全局停止。"""
