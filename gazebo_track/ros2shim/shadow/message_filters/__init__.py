"""ros2shim shadow of message_filters: Subscriber + ApproximateTimeSynchronizer (single-threaded, stamp-based)."""
import collections

def _stamp(msg):
    s = msg.header.stamp
    return s.sec + s.nanosec * 1e-9

class Subscriber:
    def __init__(self, node, msg_cls, topic, qos_profile=None, **kw):
        self.node = node; self.topic = topic; self.msg_cls = msg_cls
        self._syncs = []
        self._sub = node.create_subscription(msg_cls, topic, self._cb, qos_profile if qos_profile is not None else 10)

    def registerCallback(self, cb, *args):
        self._syncs.append(lambda m: cb(m, *args))

    def _cb(self, msg):
        for s in self._syncs:
            s(msg) if not isinstance(s, ApproximateTimeSynchronizer) else s._push(self, msg)

    def _attach(self, sync):
        self._syncs.append(sync)

class ApproximateTimeSynchronizer:
    def __init__(self, fs, queue_size=10, slop=0.1, allow_headerless=False):
        self.fs = list(fs); self.queue_size = queue_size; self.slop = slop
        self.queues = {f: collections.deque(maxlen=queue_size) for f in self.fs}
        self.callbacks = []
        for f in self.fs: f._attach(self)

    def registerCallback(self, cb, *args):
        self.callbacks.append((cb, args))

    def _push(self, f, msg):
        self.queues[f].append(msg)
        t = _stamp(msg)
        picked = []
        for g in self.fs:
            if g is f: picked.append(msg); continue
            best = None
            for m in self.queues[g]:
                if abs(_stamp(m) - t) <= self.slop and (best is None or abs(_stamp(m) - t) < abs(_stamp(best) - t)):
                    best = m
            if best is None: return
            picked.append(best)
        for g, m in zip(self.fs, picked):  # drop used and older messages
            q = self.queues[g]
            while q and _stamp(q[0]) <= _stamp(m): q.popleft()
        for cb, args in self.callbacks:
            cb(*picked, *args)

TimeSynchronizer = ApproximateTimeSynchronizer
