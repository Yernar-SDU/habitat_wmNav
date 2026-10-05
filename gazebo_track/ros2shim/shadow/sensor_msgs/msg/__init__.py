"""ros2shim shadow of sensor_msgs.msg"""
from ros2shim.core import Msg, lst

from std_msgs.msg import Header
class Image(Msg):
    _type = "sensor_msgs/msg/Image"
    _fields = (("header", Header, Header), ("height", "int", int), ("width", "int", int), ("encoding", "str", str),
               ("is_bigendian", "int", int), ("step", "int", int), ("data", "bytes", bytes))
class PointField(Msg):
    _type = "sensor_msgs/msg/PointField"
    INT8 = 1; UINT8 = 2; INT16 = 3; UINT16 = 4; INT32 = 5; UINT32 = 6; FLOAT32 = 7; FLOAT64 = 8
    _fields = (("name", "str", str), ("offset", "int", int), ("datatype", "int", int), ("count", "int", int))
class PointCloud2(Msg):
    _type = "sensor_msgs/msg/PointCloud2"
    _fields = (("header", Header, Header), ("height", "int", int), ("width", "int", int), ("fields", lst(PointField), list),
               ("is_bigendian", "bool", bool), ("point_step", "int", int), ("row_step", "int", int),
               ("data", "bytes", bytes), ("is_dense", "bool", bool))
class LaserScan(Msg):
    _type = "sensor_msgs/msg/LaserScan"
    _fields = (("header", Header, Header), ("angle_min", "float", float), ("angle_max", "float", float),
               ("angle_increment", "float", float), ("time_increment", "float", float), ("scan_time", "float", float),
               ("range_min", "float", float), ("range_max", "float", float), ("ranges", lst("float"), list), ("intensities", lst("float"), list))
class RegionOfInterest(Msg):
    _type = "sensor_msgs/msg/RegionOfInterest"
    _fields = (("x_offset", "int", int), ("y_offset", "int", int), ("height", "int", int), ("width", "int", int), ("do_rectify", "bool", bool))
class CameraInfo(Msg):
    _type = "sensor_msgs/msg/CameraInfo"
    _fields = (("header", Header, Header), ("height", "int", int), ("width", "int", int), ("distortion_model", "str", str),
               ("d", lst("float"), list), ("k", lst("float"), lambda: [0.0]*9), ("r", lst("float"), lambda: [0.0]*9),
               ("p", lst("float"), lambda: [0.0]*12), ("binning_x", "int", int), ("binning_y", "int", int), ("roi", RegionOfInterest, RegionOfInterest))
