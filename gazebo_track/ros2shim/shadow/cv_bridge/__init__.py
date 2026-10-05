"""ros2shim shadow of cv_bridge (numpy <-> sensor_msgs/Image)."""
import numpy as np
from sensor_msgs.msg import Image

_ENC = {  # encoding -> (dtype, channels)
    "mono8": (np.uint8, 1), "8UC1": (np.uint8, 1), "rgb8": (np.uint8, 3), "bgr8": (np.uint8, 3), "8UC3": (np.uint8, 3),
    "rgba8": (np.uint8, 4), "bgra8": (np.uint8, 4), "mono16": (np.uint16, 1), "16UC1": (np.uint16, 1),
    "32FC1": (np.float32, 1), "32FC3": (np.float32, 3), "64FC1": (np.float64, 1),
}

def _guess(arr):
    c = 1 if arr.ndim == 2 else arr.shape[2]
    if arr.dtype == np.float32: return "32FC1" if c == 1 else "32FC3"
    if arr.dtype == np.float64: return "64FC1"
    if arr.dtype == np.uint16: return "16UC1"
    return {1: "mono8", 3: "8UC3", 4: "8UC4"}[c]

class CvBridgeError(Exception):
    pass

class CvBridge:
    def cv2_to_imgmsg(self, cvim, encoding="passthrough", header=None):
        arr = np.ascontiguousarray(cvim)
        if arr.ndim == 3 and arr.shape[2] == 1: arr = arr[:, :, 0]
        enc = _guess(arr) if encoding == "passthrough" else encoding
        m = Image(height=int(arr.shape[0]), width=int(arr.shape[1]), encoding=enc, is_bigendian=0,
                  step=int(arr.shape[1] * (1 if arr.ndim == 2 else arr.shape[2]) * arr.dtype.itemsize), data=arr.tobytes())
        if header is not None: m.header = header
        return m

    def imgmsg_to_cv2(self, msg, desired_encoding="passthrough"):
        dtype, ch = _ENC.get(msg.encoding, (np.uint8, 1))
        arr = np.frombuffer(msg.data, dtype=dtype)
        arr = arr.reshape((msg.height, msg.width)) if ch == 1 else arr.reshape((msg.height, msg.width, ch))
        if desired_encoding not in ("passthrough", msg.encoding):
            if {desired_encoding, msg.encoding} == {"rgb8", "bgr8"}: arr = arr[:, :, ::-1]
            elif desired_encoding == "mono8" and ch == 3: arr = (arr.astype(np.float32).mean(axis=2)).astype(np.uint8)
        return np.array(arr)  # writable copy
