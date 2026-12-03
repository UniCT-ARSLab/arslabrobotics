#
# lidar.py
#

import numpy as np
import cv2

IMG_SIZE = 1000
ARENA_SIZE = 10.0
TO_PIXEL = IMG_SIZE / ARENA_SIZE
CENTER = 500

def draw_map(points, measured_pose = None, corrected_pose = None):
    img = np.zeros((IMG_SIZE, IMG_SIZE, 3), dtype=np.uint8)
    for (x,y) in points:
        x = int(x * TO_PIXEL + CENTER)
        y = IMG_SIZE - int(y * TO_PIXEL + CENTER)
        cv2.circle(img, (x, y), 2, (0, 255, 255), -1)

    if measured_pose is not None:
        x = int(measured_pose[0,2] * TO_PIXEL + CENTER)
        y = IMG_SIZE - int(measured_pose[0,2] * TO_PIXEL + CENTER)
        cv2.circle(img, (x, y), 5, (0, 0, 255), -1)

    if corrected_pose is not None:
        x = int(corrected_pose[0,2] * TO_PIXEL + CENTER)
        y = IMG_SIZE - int(corrected_pose[0,2] * TO_PIXEL + CENTER)
        cv2.circle(img, (x, y), 5, (0, 255, 0), -1)

    return img


def make_global_points(distances, pose):
    points = np.array(make_local_points(distances))
    points = (pose[:2, :2] @ points.T).T + pose[:2, 2]
    return points

def make_local_points(distances):
    points = []
    size = len(distances)
    step = np.radians(360/size)
    for i in range(size):
        if distances[i] >= 0:
            xp = distances[i] * np.cos(step * i - np.pi)
            yp = distances[i] * np.sin(step * i - np.pi)
            points.append( (xp, yp) )
    return points


