"""ros2shim shadow of ROS 2 tf_transformations (subset), built on transforms3d. Quaternions are [x, y, z, w]."""
import numpy as np
import transforms3d.euler as _e
import transforms3d.quaternions as _q

def quaternion_from_euler(ai, aj, ak, axes="sxyz"):
    w, x, y, z = _e.euler2quat(ai, aj, ak, axes=axes)
    return [x, y, z, w]

def euler_from_quaternion(quaternion, axes="sxyz"):
    x, y, z, w = quaternion
    return _e.quat2euler([w, x, y, z], axes=axes)

def quaternion_multiply(q1, q0):
    x1, y1, z1, w1 = q1; x0, y0, z0, w0 = q0
    w, x, y, z = _q.qmult([w1, x1, y1, z1], [w0, x0, y0, z0])
    return [x, y, z, w]

def quaternion_inverse(q):
    x, y, z, w = q; w2, x2, y2, z2 = _q.qinverse([w, x, y, z]); return [x2, y2, z2, w2]

def quaternion_matrix(q):
    x, y, z, w = q; M = np.eye(4); M[:3, :3] = _q.quat2mat([w, x, y, z]); return M

def euler_matrix(ai, aj, ak, axes="sxyz"):
    M = np.eye(4); M[:3, :3] = _e.euler2mat(ai, aj, ak, axes=axes); return M

def euler_from_matrix(matrix, axes="sxyz"):
    return _e.mat2euler(np.asarray(matrix)[:3, :3], axes=axes)

def quaternion_from_matrix(matrix):
    w, x, y, z = _q.mat2quat(np.asarray(matrix)[:3, :3]); return [x, y, z, w]

def translation_matrix(direction):
    M = np.eye(4); M[:3, 3] = direction[:3]; return M
