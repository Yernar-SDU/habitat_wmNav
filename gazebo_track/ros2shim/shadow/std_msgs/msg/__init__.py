"""ros2shim shadow of std_msgs.msg"""
from ros2shim.core import Msg, lst

from builtin_interfaces.msg import Time
class Header(Msg):
    _type = "std_msgs/msg/Header"
    _fields = (("stamp", Time, Time), ("frame_id", "str", str))
class Empty(Msg):
    _type = "std_msgs/msg/Empty"; _fields = ()
class Bool(Msg):
    _type = "std_msgs/msg/Bool"; _fields = (("data", "bool", bool),)
class Int32(Msg):
    _type = "std_msgs/msg/Int32"; _fields = (("data", "int", int),)
class Int64(Msg):
    _type = "std_msgs/msg/Int64"; _fields = (("data", "int", int),)
class Float32(Msg):
    _type = "std_msgs/msg/Float32"; _fields = (("data", "float", float),)
class Float64(Msg):
    _type = "std_msgs/msg/Float64"; _fields = (("data", "float", float),)
class String(Msg):
    _type = "std_msgs/msg/String"; _fields = (("data", "str", str),)
class MultiArrayDimension(Msg):
    _type = "std_msgs/msg/MultiArrayDimension"
    _fields = (("label", "str", str), ("size", "int", int), ("stride", "int", int))
class MultiArrayLayout(Msg):
    _type = "std_msgs/msg/MultiArrayLayout"
    _fields = (("dim", lst(MultiArrayDimension), list), ("data_offset", "int", int))
class Int32MultiArray(Msg):
    _type = "std_msgs/msg/Int32MultiArray"
    _fields = (("layout", MultiArrayLayout, MultiArrayLayout), ("data", lst("int"), list))
class Float32MultiArray(Msg):
    _type = "std_msgs/msg/Float32MultiArray"
    _fields = (("layout", MultiArrayLayout, MultiArrayLayout), ("data", lst("float"), list))
class Float64MultiArray(Msg):
    _type = "std_msgs/msg/Float64MultiArray"
    _fields = (("layout", MultiArrayLayout, MultiArrayLayout), ("data", lst("float"), list))
