"""ros2shim shadow of geometry_msgs.msg"""
from ros2shim.core import Msg, lst

from std_msgs.msg import Header
class Vector3(Msg):
    _type = "geometry_msgs/msg/Vector3"
    _fields = (("x", "float", float), ("y", "float", float), ("z", "float", float))
class Point(Msg):
    _type = "geometry_msgs/msg/Point"
    _fields = (("x", "float", float), ("y", "float", float), ("z", "float", float))
class Quaternion(Msg):
    _type = "geometry_msgs/msg/Quaternion"
    _fields = (("x", "float", float), ("y", "float", float), ("z", "float", float), ("w", "float", lambda: 1.0))
class Pose(Msg):
    _type = "geometry_msgs/msg/Pose"
    _fields = (("position", Point, Point), ("orientation", Quaternion, Quaternion))
class PoseStamped(Msg):
    _type = "geometry_msgs/msg/PoseStamped"
    _fields = (("header", Header, Header), ("pose", Pose, Pose))
class PoseWithCovariance(Msg):
    _type = "geometry_msgs/msg/PoseWithCovariance"
    _fields = (("pose", Pose, Pose), ("covariance", lst("float"), lambda: [0.0]*36))
class Twist(Msg):
    _type = "geometry_msgs/msg/Twist"
    _fields = (("linear", Vector3, Vector3), ("angular", Vector3, Vector3))
class TwistStamped(Msg):
    _type = "geometry_msgs/msg/TwistStamped"
    _fields = (("header", Header, Header), ("twist", Twist, Twist))
class TwistWithCovariance(Msg):
    _type = "geometry_msgs/msg/TwistWithCovariance"
    _fields = (("twist", Twist, Twist), ("covariance", lst("float"), lambda: [0.0]*36))
class Transform(Msg):
    _type = "geometry_msgs/msg/Transform"
    _fields = (("translation", Vector3, Vector3), ("rotation", Quaternion, Quaternion))
class TransformStamped(Msg):
    _type = "geometry_msgs/msg/TransformStamped"
    _fields = (("header", Header, Header), ("child_frame_id", "str", str), ("transform", Transform, Transform))
