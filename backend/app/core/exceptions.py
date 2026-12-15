class Rejected(Exception):
    def __init__(self, code, status=409):
        self.code = code
        self.status = status
        super().__init__(code)


def require(condition, code, status=409):
    if not condition:
        raise Rejected(code, status)
