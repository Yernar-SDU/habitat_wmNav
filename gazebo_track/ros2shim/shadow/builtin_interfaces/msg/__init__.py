"""ros2shim shadow of builtin_interfaces.msg"""
from ros2shim.core import Msg, lst

class Time(Msg):
    _type = "builtin_interfaces/msg/Time"
    _fields = (("sec", "int", int), ("nanosec", "int", int))
class Duration(Msg):
    _type = "builtin_interfaces/msg/Duration"
    _fields = (("sec", "int", int), ("nanosec", "int", int))
