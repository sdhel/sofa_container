"""求解层业务异常。"""


class ValidationError(Exception):
    """输入非法。"""
    pass


class NoSolutionError(Exception):
    """单件超限或无可行方案。"""
    pass
