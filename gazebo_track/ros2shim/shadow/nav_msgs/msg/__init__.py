"""ros2shim shadow of nav_msgs.msg"""
from ros2shim.core import Msg, lst

from std_msgs.msg import Header
from geometry_msgs.msg import PoseWithCovariance, TwistWithCovariance, PoseStamped
class Odometry(Msg):
    _type = "nav_msgs/msg/Odometry"
    _fields = (("header", Header, Header), ("child_frame_id", "str", str),
               ("pose", PoseWithCovariance, PoseWithCovariance), ("twist", TwistWithCovariance, TwistWithCovariance))
class Path(Msg):
    _type = "nav_msgs/msg/Path"
    _fields = (("header", Header, Header), ("poses", lst(PoseStamped), list))
