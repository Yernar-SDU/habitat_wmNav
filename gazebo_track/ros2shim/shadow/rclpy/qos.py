from ros2shim.core import QoSProfile  # noqa
import enum
class ReliabilityPolicy(enum.Enum):
    SYSTEM_DEFAULT = 0; RELIABLE = 1; BEST_EFFORT = 2; UNKNOWN = 3
class HistoryPolicy(enum.Enum):
    SYSTEM_DEFAULT = 0; KEEP_LAST = 1; KEEP_ALL = 2; UNKNOWN = 3
class DurabilityPolicy(enum.Enum):
    SYSTEM_DEFAULT = 0; TRANSIENT_LOCAL = 1; VOLATILE = 2; UNKNOWN = 3
QoSReliabilityPolicy = ReliabilityPolicy; QoSHistoryPolicy = HistoryPolicy; QoSDurabilityPolicy = DurabilityPolicy
qos_profile_sensor_data = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST)
qos_profile_system_default = QoSProfile(depth=10)
