#
# icp_slam.py
#


import numpy as np
from scipy.spatial import cKDTree

class ICP:

    def __init__(self):
        pass

    def _best_fit_transform_2d(self, A, B):
        """
        Compute the rotation R (2x2) and the translation t (2,) to align A on B (B ≈ R @ A + t).
        It uses the singular values decomposition method.
        A and B are the two arrays (N, 2) to align.
        """
        centroid_A = np.mean(A, axis=0)
        centroid_B = np.mean(B, axis=0)

        AA = A - centroid_A
        BB = B - centroid_B

        H = AA.T @ BB
        U, S, Vt = np.linalg.svd(H)
        R = Vt.T @ U.T

        # Avoid reflections (the determinant must be > 0)
        if np.linalg.det(R) < 0:
            Vt[1, :] *= -1
            R = Vt.T @ U.T

        t = centroid_B - R @ centroid_A
        return R, t

    def icp_2d(self, source, target, init_pose=None, max_iterations=40, tolerance=1e-5, max_dist=0.15):
        """
        Align 'source' pointcloud (current scan) to 'target' (previous scan).
        - init_pose: 3x3 matri omogeneous
        - max_dist: threshold to remove outliers and dynamic obstacles dinamici.
        """
        src = np.copy(source)
        pose = np.eye(3) if init_pose is None else np.copy(init_pose)

        # make 'src' global
        src = (pose[:2, :2] @ src.T).T + pose[:2, 2]

        tree = cKDTree(target)
        prev_error = float('inf')

        converged = False

        for _ in range(max_iterations):
            # Data Association (KD-Tree)
            distances, indices = tree.query(src, k=1)

            # Outlier fitering
            valid = distances < max_dist
            if np.sum(valid) < 5:
                return False, None, None, None

            #fitness = np.sum(valid) / len(src)
            #print( f"matches={np.sum(valid)} , fitness={fitness:.2f}")

            src_valid = src[valid]
            tgt_valid = target[indices[valid]]

            # (R,t) estimate
            R, t = self._best_fit_transform_2d(src_valid, tgt_valid)

            # Point update
            src = (R @ src.T).T + t

            step_T = np.eye(3)
            step_T[:2, :2] = R
            step_T[:2, 2] = t

            # pose update
            pose = step_T @ pose

            # evaluate the error
            new_distances, _ = tree.query(src, k=1)
            mean_error = np.mean(new_distances[new_distances < max_dist])
            if abs(prev_error - mean_error) < tolerance:
                converged = True
                break
            prev_error = mean_error

        return converged, pose, src, mean_error


if __name__ == "__main__":

    import cv2

    from lidar_utils import *
    from cart_model import *

    m = CartModel()
    icp = ICP()
    m.set_pos_target(2.0,2.0)
    prev_map = None
    new_pose = None
    global_map = None
    while True:
        dist = m.get_lidar()
        pose = m.get_pose_rt()
        if (dist is None)or(pose is None)or(len(dist) == 0):
            time.sleep(0.01)
            continue

        # add measurement noise to (X,Y)
        pose[0,2] += np.random.normal(scale = 0.01)
        pose[1,2] += np.random.normal(scale = 0.01)

        if prev_map is None:
            prev_map = make_global_points(dist, pose)
            global_map = copy.deepcopy(prev_map)
            continue

        current_map = np.array(make_local_points(dist))

        success, new_pose, new_map, err = icp.icp_2d(current_map, prev_map,
                                                     pose, max_dist = 0.01)

        if success:
            # merge maps
            prev_map = new_map
            global_map = np.vstack( (global_map, new_map) )


        img = draw_map(current_map)
        cv2.imshow("LiDAR Local", img)

        #img = draw_map(global_map, pose, new_pose)
        #cv2.imshow("ICP Map", img)

        if cv2.waitKey(16) & 0xFF == ord('q'):
            break

