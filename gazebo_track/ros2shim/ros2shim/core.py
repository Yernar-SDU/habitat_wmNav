import base64, os, threading, time, queue, collections
import roslibpy

_conn = None
_ok = False


class Connection:
    """One shared rosbridge websocket for the whole process."""
    def __init__(self):
        self.host = os.environ.get("ROS2SHIM_HOST", "localhost")
        self.port = int(os.environ.get("ROS2SHIM_PORT", "9090"))
        self.ros = roslibpy.Ros(host=self.host, port=self.port)
        self.ros.run(timeout=30)
        if not self.ros.is_connected:
            raise RuntimeError(f"ros2shim: cannot connect to rosbridge at ws://{self.host}:{self.port}")
        self.inbox = queue.Queue()

    @staticmethod
    def get():
        global _conn
        if _conn is None:
            _conn = Connection()
        return _conn

    def close(self):
        try:
            self.ros.terminate()
        except Exception:
            pass


# ----------------------------------------------------------------------------- messages
class Msg:
    """Base class. Subclasses define _type ('pkg/msg/Name') and _fields: list of (name, spec, default_factory)
    where spec is one of: 'int','float','str','bool','bytes', a Msg subclass, ('list', spec)."""
    _type = None
    _fields = ()

    def __init__(self, **kw):
        for name, spec, default in self._fields:
            setattr(self, name, kw.pop(name) if name in kw else default())
        if kw:
            raise TypeError(f"{self.__class__.__name__}: unknown fields {list(kw)}")

    # --- dict conversion for rosbridge JSON
    @staticmethod
    def _enc(spec, v):
        if isinstance(spec, tuple):  # list
            return [Msg._enc(spec[1], x) for x in (v.tolist() if hasattr(v, "tolist") else v)]
        if isinstance(spec, type) and issubclass(spec, Msg):
            return v.to_dict()
        if spec == "bytes":
            b = bytes(v) if not isinstance(v, (bytes, bytearray)) else v
            return base64.b64encode(b).decode("ascii")
        if spec == "float":
            return float(v)
        if spec == "int":
            return int(v)
        if spec == "bool":
            return bool(v)
        return v

    @staticmethod
    def _dec(spec, v):
        if isinstance(spec, tuple):
            if isinstance(v, str) and spec[1] == "int":   # rosbridge may base64-encode small-int arrays
                return list(base64.b64decode(v))
            return [Msg._dec(spec[1], x) for x in v]
        if isinstance(spec, type) and issubclass(spec, Msg):
            return spec.from_dict(v)
        if spec == "bytes":
            if isinstance(v, str):
                return base64.b64decode(v)
            return bytes(v)
        return v

    def to_dict(self):
        return {name: Msg._enc(spec, getattr(self, name)) for name, spec, _ in self._fields}

    @classmethod
    def from_dict(cls, d):
        m = cls()
        for name, spec, _ in cls._fields:
            if name in d:
                setattr(m, name, Msg._dec(spec, d[name]))
        return m

    def __repr__(self):
        return f"{self.__class__.__name__}({self.to_dict()})"


def lst(spec):
    return ("list", spec)


# ----------------------------------------------------------------------------- QoS
class QoSProfile:
    def __init__(self, depth=10, reliability=None, history=None, durability=None, **kw):
        self.depth = depth; self.reliability = reliability; self.history = history; self.durability = durability


def _qos_depth(qos):
    return qos if isinstance(qos, int) else getattr(qos, "depth", 10)


def _qos_latched(qos):
    d = getattr(qos, "durability", None)
    return d is not None and getattr(d, "name", str(d)).upper().find("TRANSIENT") >= 0


# ----------------------------------------------------------------------------- node
class _Clock:
    class _Now:
        def __init__(self, t):
            self._t = t
        @property
        def nanoseconds(self):
            return int(self._t * 1e9)
        def to_msg(self):
            from builtin_interfaces.msg import Time
            sec = int(self._t); return Time(sec=sec, nanosec=int((self._t - sec) * 1e9))
    def now(self):
        return _Clock._Now(time.time())


class _Logger:
    def __init__(self, name): self.name = name
    def _p(self, lvl, m): print(f"[{lvl}] [{self.name}]: {m}", flush=True)
    def info(self, m, **k): self._p("INFO", m)
    def warn(self, m, **k): self._p("WARN", m)
    warning = warn
    def error(self, m, **k): self._p("ERROR", m)
    def debug(self, m, **k): pass
    def fatal(self, m, **k): self._p("FATAL", m)


class Publisher:
    def __init__(self, conn, msg_cls, topic, qos):
        self.msg_cls = msg_cls; self.topic_name = topic
        self._topic = roslibpy.Topic(conn.ros, topic, msg_cls._type, queue_size=_qos_depth(qos), latch=_qos_latched(qos))
        self._topic.advertise()

    def publish(self, msg):
        self._topic.publish(roslibpy.Message(msg.to_dict()))

    def destroy(self):
        self._topic.unadvertise()


class Subscription:
    def __init__(self, conn, msg_cls, topic, callback, qos):
        self.msg_cls = msg_cls; self.topic_name = topic; self.callback = callback
        self._topic = roslibpy.Topic(conn.ros, topic, msg_cls._type, queue_length=_qos_depth(qos))
        inbox = conn.inbox
        self._topic.subscribe(lambda d: inbox.put((callback, msg_cls, d)))

    def destroy(self):
        self._topic.unsubscribe()


class Timer:
    def __init__(self, period, callback):
        self.period = period; self.callback = callback; self.next = time.time() + period; self.cancelled = False
    def cancel(self):
        self.cancelled = True
    def reset(self):
        self.next = time.time() + self.period; self.cancelled = False
    def is_canceled(self):
        return self.cancelled


class Node:
    def __init__(self, node_name, **kw):
        self._name = node_name
        self._conn = Connection.get()
        self._pubs = []; self._subs = []; self._timers = []
        self._clock = _Clock(); self._logger = _Logger(node_name)
        _register(self)

    def get_name(self): return self._name
    def get_clock(self): return self._clock
    def get_logger(self): return self._logger

    def create_publisher(self, msg_cls, topic, qos=10, **kw):
        p = Publisher(self._conn, msg_cls, topic, qos); self._pubs.append(p); return p

    def create_subscription(self, msg_cls, topic, callback, qos=10, **kw):
        s = Subscription(self._conn, msg_cls, topic, callback, qos); self._subs.append(s); return s

    def create_timer(self, period_sec, callback, **kw):
        t = Timer(period_sec, callback); self._timers.append(t); return t

    def destroy_timer(self, timer):
        timer.cancel()
        if timer in self._timers: self._timers.remove(timer)
        return True

    def destroy_publisher(self, pub):
        pub.destroy(); self._pubs.remove(pub); return True

    def destroy_subscription(self, sub):
        sub.destroy(); self._subs.remove(sub); return True

    def declare_parameter(self, name, value=None, **kw):
        return value

    def destroy_node(self):
        for p in self._pubs: p.destroy()
        for s in self._subs: s.destroy()
        self._timers.clear()

    # --- single-threaded executor semantics: timers and callbacks run inside spin_once
    def _process(self, budget_sec):
        deadline = time.time() + max(budget_sec, 0.0)
        did = False
        while True:
            now = time.time()
            for t in list(self._timers):
                if not t.cancelled and now >= t.next:
                    t.next = now + t.period
                    t.callback(); did = True
            try:
                cb, cls, d = self._conn.inbox.get(timeout=0.005)
                cb(cls.from_dict(d)); did = True
                continue
            except queue.Empty:
                pass
            if time.time() >= deadline:
                return did


_nodes = []


def _register(node):
    _nodes.append(node)


def init(args=None, **kw):
    global _ok
    _ok = True
    Connection.get()


def ok():
    return _ok


def shutdown(**kw):
    global _ok, _conn
    _ok = False
    if _conn is not None:
        _conn.close(); _conn = None


def spin_once(node, timeout_sec=0.0, **kw):
    node._process(timeout_sec)


def spin(node, **kw):
    while _ok:
        node._process(0.05)
