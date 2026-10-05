class Time:
    def __init__(self, seconds=0, nanoseconds=0, **kw): self.nanoseconds = int(seconds*1e9)+int(nanoseconds)
    def to_msg(self):
        from builtin_interfaces.msg import Time as T
        s = self.nanoseconds // 1000000000; return T(sec=int(s), nanosec=int(self.nanoseconds - s*1000000000))
