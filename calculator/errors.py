class CalcError(Exception):
    """A user-facing error. `pos` is the character position in the input, if known."""

    def __init__(self, message, pos=None):
        super().__init__(message)
        self.message = message
        self.pos = pos
