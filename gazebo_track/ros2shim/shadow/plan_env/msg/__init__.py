"""ros2shim shadow of plan_env.msg"""
from ros2shim.core import Msg, lst

from sensor_msgs.msg import PointCloud2
class MultipleMasksWithConfidence(Msg):
    _type = "plan_env/msg/MultipleMasksWithConfidence"
    _fields = (("point_clouds", lst(PointCloud2), list), ("confidence_scores", lst("float"), list), ("label_indices", lst("int"), list))
